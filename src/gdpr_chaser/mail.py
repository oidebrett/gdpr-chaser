"""Your own mailbox: sending over SMTP, and looking for replies over IMAP. The password is never written to disk."""
from __future__ import annotations

import base64
import email
import email.policy
import getpass
import imaplib
import json
import os
import re
import smtplib
import ssl
import subprocess
import sys
from email.message import EmailMessage
from email.utils import formataddr, make_msgid, parseaddr
from pathlib import Path
from typing import Any, Iterator

from . import ENV, person
from .errors import Oops

SERVERS = {  # domain: (smtp host, port, imap host)
    'gmail.com': ('smtp.gmail.com', 465, 'imap.gmail.com'), 'googlemail.com': ('smtp.gmail.com', 465, 'imap.gmail.com'),
    'yahoo.com': ('smtp.mail.yahoo.com', 465, 'imap.mail.yahoo.com'),
    'icloud.com': ('smtp.mail.me.com', 587, 'imap.mail.me.com'), 'me.com': ('smtp.mail.me.com', 587, 'imap.mail.me.com'),
    'fastmail.com': ('smtp.fastmail.com', 465, 'imap.fastmail.com'), 'gmx.net': ('mail.gmx.net', 587, 'imap.gmx.net'), 'gmx.de': ('mail.gmx.net', 587, 'imap.gmx.net'),
}


def setting(name: str, default: str = '') -> str:
    return os.environ.get(ENV + name, default)


def server(profile: dict, which: str) -> tuple[str, int]:
    smtp, port, imap = SERVERS.get(profile['email'].rsplit('@', 1)[1].lower(), ('', 465, ''))
    host = setting(which + '_HOST', smtp if which == 'SMTP' else imap)
    if not host:
        raise Oops('The ' + which + ' server for ' + profile['email'] + ' is not known. Set ' + ENV + which + '_HOST (and _PORT), or send from the page: "page".')
    return host, int(setting(which + '_PORT', str(port if which == 'SMTP' else 993)))


def password() -> str:
    found = setting('MAIL_PASSWORD')
    if not found and sys.stdin.isatty():
        found = getpass.getpass('App password for your mailbox (not stored): ')
    if not found:
        raise Oops('No mailbox password. Set ' + ENV + 'MAIL_PASSWORD for this run, or send from the page: "page".')
    return found


def message(profile: dict, request: dict, letter: dict) -> EmailMessage:
    note = EmailMessage()
    note['From'] = formataddr((profile['name'], profile['email']))
    note['To'] = request['to']
    note['Subject'] = letter['subject']
    note['Message-ID'] = make_msgid(domain=profile['email'].rsplit('@', 1)[1])
    if request.get('message_id') and letter['label'] != 'request':
        note['In-Reply-To'] = note['References'] = request['message_id']
    note.set_content(letter['body'])
    return note


def send(profile: dict, letters: list[tuple[dict, dict]]) -> Iterator[tuple[dict, str]]:
    """Send one at a time and report each, so the caller records it before the next one goes. '' means it went."""
    host, port = server(profile, 'SMTP')
    user, secret, context = setting('MAIL_USER', profile['email']), password(), ssl.create_default_context()
    try:
        link = smtplib.SMTP_SSL(host, port, context=context, timeout=60) if port == 465 else smtplib.SMTP(host, port, timeout=60)
        if port != 465:
            link.starttls(context=context)
        link.login(user, secret)
    except (OSError, smtplib.SMTPException) as problem:
        raise Oops('Could not sign in to ' + host + ': ' + str(problem) + '\nNothing was sent. Most providers need an app password here.') from None
    with link:
        for request, letter in letters:
            note = message(profile, request, letter)
            try:
                link.send_message(note)
            except smtplib.SMTPServerDisconnected as problem:
                yield request, 'the connection dropped (' + str(problem) + '). Look in your Sent folder before you try again'
                return
            except smtplib.SMTPException as problem:
                yield request, str(problem)
                continue
            if letter['label'] == 'request':
                request['message_id'] = note['Message-ID']
            yield request, ''


def text_of(note: Any) -> str:
    part = note.get_body(preferencelist=('plain', 'html'))
    if part is None:
        return ''
    try:
        content = part.get_content()
    except (LookupError, UnicodeError):
        return ''
    if part.get_content_type() == 'text/html':
        content = re.sub(r'(?s)<(style|script).*?</\1>|<[^>]+>', ' ', content)
    return content


def site(address: str) -> str:
    return '.'.join(address.lower().rsplit('@', 1)[-1].split('.')[-2:])


def inbox(profile: dict, requests: list[dict]) -> list[dict[str, Any]]:
    """Mail that quotes one of your references. The mailbox is opened read-only, and no message is marked as read."""
    host, port = server(profile, 'IMAP')
    found = []
    try:
        with imaplib.IMAP4_SSL(host, port, ssl_context=ssl.create_default_context(), timeout=60) as box:
            box.login(setting('MAIL_USER', profile['email']), password())
            for folder in setting('IMAP_FOLDERS', 'INBOX').split(','):
                if box.select('"' + folder.strip().replace('"', '') + '"', readonly=True)[0] != 'OK':
                    continue
                for request in requests:
                    _, hits = box.search(None, 'TEXT', '"' + request['ref'] + '"')
                    for number in (hits[0] or b'').split():
                        _, data = box.fetch(number.decode(), '(BODY.PEEK[])')
                        raw = next((d[1] for d in data if isinstance(d, tuple)), None)
                        if not raw:
                            continue
                        note = email.message_from_bytes(raw, policy=email.policy.default)
                        sender = parseaddr(str(note.get('From', '')))[1]
                        if sender.lower() == profile['email'].lower():
                            continue
                        found.append({'ref': request['ref'], 'id': str(note.get('Message-ID', '')), 'from': sender, 'subject': str(note.get('Subject', '')),
                                      'date': note['Date'].datetime.date().isoformat() if note['Date'] and note['Date'].datetime else '',
                                      'known': site(sender) in (site(request['to']) if request['via'] == 'email' else '', site((request.get('web') or '').split('//')[-1].split('/')[0])),
                                      'text': text_of(note)[:20000]})
    except (OSError, imaplib.IMAP4.error) as problem:
        raise Oops('Could not read the mailbox at ' + host + ': ' + str(problem)) from None
    return found


def draft_gmail(state: dict, ref: str) -> str:
    """Create a Gmail draft for one waiting letter via the Gmail API. Returns the draft id."""
    import base64, json, subprocess
    from . import storage, tracker
    from urllib.request import Request, urlopen
    from urllib.error import URLError, HTTPError

    request = tracker.get(state, ref)
    pending = tracker.waiting(request)
    if not pending or request['via'] != 'email':
        raise Oops('No email is waiting for ' + ref + '.')
    letter = pending[0]
    profile = person.need(state)

    token_path = Path.home() / '.hermes' / 'google-tokens.json'
    if not token_path.exists():
        raise Oops('No Gmail tokens at ' + str(token_path) + '. Run daily_gmail.py first to authorise.')
    tokens = json.loads(token_path.read_text(encoding='utf-8'))
    access_token = tokens.get('access_token') or ''

    raw = base64.urlsafe_b64encode(message(profile, request, letter).as_bytes()).decode()
    body = json.dumps({'message': {'raw': raw}}).encode()
    req = Request('https://gmail.googleapis.com/gmail/v1/users/me/drafts', data=body,
                  headers={'Authorization': 'Bearer ' + access_token, 'Content-Type': 'application/json'})
    try:
        with urlopen(req, timeout=60) as answer:
            d = json.loads(answer.read().decode())
    except HTTPError as e:
        if e.code == 401:
            raise Oops('Gmail token expired. Run: python3 daily_gmail.py --exchange-code <CODE>')
        raise Oops('Gmail draft failed (HTTP ' + str(e.code) + '): ' + e.read().decode()[:500])
    except URLError as e:
        raise Oops('Gmail draft failed: ' + str(e))

    return d.get('id', '')
