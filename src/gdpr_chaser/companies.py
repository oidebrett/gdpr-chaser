"""Who to write to: the bundled list, the major companies on it, and the entries you add or correct."""
from __future__ import annotations

import io
import json
import re
import tarfile
import unicodedata
import urllib.request
from pathlib import Path
from typing import Any, Iterable

from . import person, storage
from .errors import Oops
from urllib.parse import urlparse

DATA = Path(__file__).parent / 'data'
SOURCE = 'https://codeload.github.com/datenanfragen/data/tar.gz/refs/heads/master'
MAX_DOWNLOAD = 60_000_000
SKIP_CATEGORIES = {'church', 'school'}
cache: dict[str, dict] = {}


def compact(records: Iterable[dict[str, Any]], checked: str) -> dict[str, dict[str, Any]]:
    """Datenanfragen.de records, cut down to what a request needs."""
    out = {}
    for r in records:
        slug, name = r.get('slug'), r.get('name')
        if not isinstance(slug, str) or not isinstance(name, str) or SKIP_CATEGORIES & set(r.get('categories', [])):
            continue
        email = r.get('email') or ''
        form = r.get('webform') or ''
        entry = {'name': name, 'email': email if person.EMAIL.fullmatch(email) else '', 'form': form if web(form) else '',
                 'web': r.get('web') or '', 'also': r.get('runs', [])[:90], 'countries': r.get('relevant-countries', []),
                 'types': r.get('categories', []), 'quality': r.get('quality', ''), 'checked': checked, 'source': 'datenanfragen.de'}
        if r.get('suggested-transport-medium') == 'webform' and entry['form']:
            entry['prefer'] = 'form'
        out[slug] = {k: v for k, v in entry.items() if v}
    return out


def web(url: str) -> bool:
    return bool(re.match(r'https?://[^\s"<>]+$', url or ''))


def everything(state: dict) -> dict[str, dict[str, Any]]:
    """Later layers win: the snapshot, the EU data brokers, the reviewed majors, then your own entries."""
    if not cache:
        newer = storage.home() / 'companies.json'
        for file in (newer if newer.exists() else DATA / 'companies.json', DATA / 'brokers.json'):
            cache.update(json.loads(file.read_text(encoding='utf-8'))['companies'])
        for key, entry in json.loads((DATA / 'majors.json').read_text(encoding='utf-8'))['companies'].items():
            base = {} if entry.get('replace') else cache.get(key, {})
            cache[key] = dict(base, **dict({'major': True, **entry}, also=base.get('also', []) + entry.get('also', [])))
    merged = dict(cache)
    for key, mine in state['companies'].items():
        merged[key] = dict(merged.get(key, {}), **mine)
    return merged


def plain(text: str) -> str:
    text = unicodedata.normalize('NFKD', text.lower())
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', ''.join(c for c in text if not unicodedata.combining(c))).split())


def fits(entry: dict, country: str) -> bool:
    countries = entry.get('countries') or ['all']
    return 'all' in countries or country in countries or ('eu' in countries and country != 'gb')


def find(state: dict, text: str, country: str = '') -> list[tuple[str, dict[str, Any]]]:
    """Best match first: an exact name, then a name it trades under, then a name that contains the words."""
    wanted, ranked = plain(text), []
    if not wanted:
        return []
    for key, entry in everything(state).items():
        name, also = plain(entry['name']), [plain(a) for a in entry.get('also', [])]
        if wanted in (plain(key), name):
            rank = 0
        elif wanted in also:
            rank = 1
        elif (' ' + name).find(' ' + wanted) >= 0 or plain(key).startswith(wanted):
            rank = 2
        elif any((' ' + a).find(' ' + wanted) >= 0 for a in also) or (len(wanted) > 3 and wanted in plain(entry.get('web', ''))):
            rank = 3
        else:
            continue
        mine = key in state['companies']
        ranked.append(((not mine, bool(country) and not fits(entry, country), rank, not entry.get('major'), len(name)), key, entry))
    return [(key, entry) for _, key, entry in sorted(ranked, key=lambda item: (item[0], item[1]))]


def pick(state: dict, text: str, country: str = '') -> tuple[str, dict[str, Any]]:
    """The one company meant. An exact list key always wins; anything unclear is asked back, never guessed."""
    known = everything(state)
    if text in known:
        return text, known[text]
    found = find(state, text, country)
    if not found:
        raise Oops('No company matches "' + text + '". Look in its privacy policy for the contact, then run:\n'
                   '  add "' + text + '" --email privacy@example.com     (or --form https://...)')
    wanted = plain(text)
    exact = [(k, e) for k, e in found if wanted in [plain(k), plain(e['name'])] + [plain(a) for a in e.get('also', [])]
             and (not country or fits(e, country))]
    local = [(k, e) for k, e in exact if country in e.get('countries', [])]
    mine = [(k, e) for k, e in exact if k in state['companies']]
    for choice in (exact, mine, local):
        if len(choice) == 1:
            return choice[0]
    # A partial match can be a different company, and the letter carries the person's name: show it, never pick it.
    raise Oops('Not sure which company "' + text + '" is. Use the name on the left, or "add" the right one:\n'
               + '\n'.join(line(k, e) for k, e in found[:15]))


def line(key: str, entry: dict) -> str:
    return '  ' + key.ljust(28) + entry['name'] + '  [' + (route(entry) or 'no contact on file') + ']' + (
        '' if 'all' in entry.get('countries', ['all']) else ' (' + ', '.join(entry['countries']) + ')')


def route(entry: dict) -> str:
    if entry.get('email') and entry.get('prefer') != 'form':
        return entry['email']
    return entry.get('form') or entry.get('email', '')


def domain_of(url: str) -> str:
    """The registrable domain of a website, e.g. webwave.me for https://webwave.me/privacy."""
    try:
        host = urlparse(url).netloc or urlparse('//' + url).netloc
    except Exception:
        return ''
    parts = host.lower().split('.')
    return '.'.join(parts[-2:]) if len(parts) >= 2 else host


def scam_check(sender_domain: str, entry: dict) -> str:
    """Return a warning if the sender domain does not match the company's own website.

    Fake breach notices are common: a notice that claims to be from WebWave but arrives
    from mail.com is a red flag. Returns '' when everything matches or nothing is known.
    """
    if not sender_domain:
        return ''
    web = entry.get('web', '')
    if not web:
        return ''
    company_domain = domain_of(web)
    if not company_domain:
        return ''
    sender = sender_domain.lower()
    if sender == company_domain or sender.endswith('.' + company_domain):
        return ''
    return ('WARNING: the sender domain "' + sender_domain + '" does not match the company\'s own website '
            + company_domain + '. This may be a fake breach notice. Go to ' + web + ' yourself '
            'and check there before you write to them.')


def add(state: dict, name: str, email: str = '', form: str = '') -> str:
    name = person.clean(name)
    if not name or not (email or form):
        raise Oops('Give the company name and a privacy email address or form.')
    if form and not web(form):
        raise Oops('The form must be a link that starts with https://')
    key = '-'.join(plain(name).split()) or 'company'
    same = [k for k, e in everything(state).items() if plain(e['name']) == plain(name)]
    if len(same) == 1:
        key = same[0]  # a correction of that entry, not a second one beside it
    entry = {'name': name, 'source': 'you', 'also': []}
    if email:
        entry.update(email=person.email(email), prefer='email')
    if form:
        entry.update(form=form)
        if not email:
            entry.update(prefer='form')
    known = everything(state).get(key)
    if known:
        entry['name'], entry['also'] = known['name'], known.get('also', [])
    state['companies'][key] = entry
    return key


def update(checked: str) -> int:
    """Fetch the current open list. It asks for the whole list, so the download says nothing about who you deal with."""
    with urllib.request.urlopen(urllib.request.Request(SOURCE, headers={'User-Agent': 'python'}), timeout=60) as answer:
        raw = answer.read(MAX_DOWNLOAD + 1)
    if len(raw) > MAX_DOWNLOAD:
        raise Oops('The list is larger than expected. Nothing was changed.')
    records = []
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz') as archive:
        for member in archive:  # read in memory only; nothing is unpacked to disk
            if member.isfile() and re.fullmatch(r'[^/]+/companies/[^/]+\.json', member.name) and member.size < 200_000:
                records.append(json.loads(archive.extractfile(member).read().decode('utf-8')))
    found = compact(records, checked)
    if len(found) < 1000:
        raise Oops('The downloaded list looks incomplete. The list you have was kept.')
    storage.write_private(storage.home() / 'companies.json', json.dumps({'checked': checked, 'companies': found}, ensure_ascii=False))
    cache.clear()
    return len(found)
