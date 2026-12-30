"""The send page and the complaint file: plain local HTML, nothing loaded from the network."""
from __future__ import annotations

import html
import json
from pathlib import Path
from urllib.parse import quote

from . import APP, clock, companies, dashboard, storage, tracker

DASHBOARD = Path(__file__).parent / 'data' / 'dashboard.html'

STYLE = '''body{font:16px/1.5 system-ui,sans-serif;max-width:46rem;margin:2rem auto;padding:0 1rem;color:#1b1f23;background:#fff}
article{border:1px solid #c9d1d9;border-radius:8px;padding:1rem;margin:1rem 0}h2{margin:0 0 .3rem;font-size:1.1rem}
pre{white-space:pre-wrap;background:#f6f8fa;padding:.8rem;border-radius:6px;font:14px/1.5 ui-monospace,monospace}
a.go,button{display:inline-block;font:inherit;padding:.4rem .8rem;margin:.2rem .3rem .2rem 0;border:1px solid #1b4d8f;border-radius:6px;background:#fff;color:#1b4d8f;cursor:pointer;text-decoration:none}
a.go{background:#1b4d8f;color:#fff}code{background:#f6f8fa;padding:.1rem .3rem}
@media(prefers-color-scheme:dark){body{background:#0d1117;color:#e6edf3}article{border-color:#30363d}pre,code{background:#161b22}button{background:#0d1117;color:#79b8ff;border-color:#79b8ff}}'''
SCRIPT = '''document.addEventListener('click',function(e){var b=e.target.closest('button[data-copy]');if(!b)return;
navigator.clipboard.writeText(document.getElementById(b.dataset.copy).textContent).then(function(){b.textContent='Copied'})})'''
e = html.escape


def page(title: str, body: str) -> str:
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta name="referrer" content="no-referrer"><title>'
            + e(title) + '</title><style>' + STYLE + '</style><h1>' + e(title) + '</h1>' + body + '<script>' + SCRIPT + '</script></html>')


def copy(ident: str, label: str) -> str:
    return '<button data-copy="' + ident + '">Copy ' + label + '</button>'


def send_page(state: dict) -> tuple[Path, int]:
    cards = []
    for request in state['requests'].values():
        for letter in tracker.waiting(request):
            ident, to = request['ref'], request['to']
            if request['via'] == 'form':
                go = '<a class="go" target="_blank" rel="noopener noreferrer" href="' + e(to) + '">Open their form</a>' if companies.web(to) else ''
                how = 'They take requests through a form. Paste the letter there and submit it yourself.'
            else:
                go = ('<a class="go" href="mailto:' + quote(to, safe='@') + '?subject=' + quote(letter['subject']) + '&amp;body=' + quote(letter['body'].replace('\n', '\r\n')) + '">Open in my email</a>')
                how = 'To: <span id="' + ident + '-to">' + e(to) + '</span> ' + copy(ident + '-to', 'address')
            cards.append('<article><h2>' + e(request['company_name']) + ': ' + e(letter['title'].lower()) + '</h2><p>' + how + '</p>' + go + copy(ident + '-s', 'subject') + copy(ident + '-b', 'letter')
                         + '<p>Subject: <span id="' + ident + '-s">' + e(letter['subject']) + '</span></p><pre id="' + ident + '-b">' + e(letter['body']) + '</pre>'
                         + '<p>When it has gone, run <code>sent ' + ident + '</code> so the deadline starts.</p></article>')
    body = '<p>Read each letter before you send it. Nothing on this page goes anywhere until you send it.</p>' + ''.join(cards) if cards else '<p>Nothing is waiting to go.</p>'
    return storage.write_private(storage.outbox() / 'send.html', page(APP + ': letters to send', body)), len(cards)


def dashboard_page(state: dict) -> Path:
    """The dashboard as one local file, with its data inside. "<" is escaped so that no text in the data can end the script element."""
    found = dashboard.snapshot(state, clock.today())
    data = json.dumps(dict(found, last_run=found['updated']), ensure_ascii=False).replace('<', '\\u003c')
    return storage.write_private(dashboard_file(), DASHBOARD.read_text(encoding='utf-8').replace('id="data">null<', 'id="data">' + data + '<', 1))


def dashboard_file() -> Path:
    return storage.outbox() / 'dashboard.html'


def complaint_page(request: dict, text: str, authority: dict) -> Path:
    link = authority.get('complaint') or authority['web']
    body = ('<p>For <strong>' + e(authority['name']) + '</strong>. Check every line, add the company\'s replies, then file it yourself.</p><a class="go" target="_blank" rel="noopener noreferrer" href="'
            + e(link) + '">Open the authority\'s page</a>' + copy('c', 'complaint') + '<pre id="c">' + e(text) + '</pre><p>When it is filed, run <code>filed ' + request['ref'] + '</code>.</p>')
    storage.write_private(storage.outbox() / ('complaint-' + request['ref'] + '.txt'), text)
    return storage.write_private(storage.outbox() / ('complaint-' + request['ref'] + '.html'), page('Complaint against ' + request['company_name'], body))
