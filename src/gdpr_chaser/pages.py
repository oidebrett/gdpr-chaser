"""The send page and the complaint file: plain local HTML, nothing loaded from the network."""
from __future__ import annotations

import html
from pathlib import Path
from urllib.parse import quote

from . import APP, companies, clock, storage, tracker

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


def dashboard_page(state: dict) -> tuple[Path, int]:
    """A single-page dashboard over state.json: counts, what needs you, all requests, activity."""
    day = clock.today()
    requests = list(state['requests'].values())
    open_r = [r for r in requests if r['state'] in ('open', 'filed')]
    waiting = [r for r in open_r if tracker.waiting(r)]
    overdue = [r for r in open_r if r.get('due') and clock.parse(r['due']) < day]
    closed = [r for r in requests if r['state'] in ('done', 'dropped')]
    filed = [r for r in open_r if r['state'] == 'filed']
    complaints = [r for r in requests if r.get('filed')]

    def card(title, rows, sub=None):
        return ('<section style="border:1px solid var(--stroke);border-radius:8px;padding:12px 16px;margin:12px 0">'
                + ('<h2 style="margin:0 0 6px;font-size:1.1rem">' + e(title) + '</h2>' + (e(sub) if sub else ''))
                + rows + '</section>')

    def row(label, value, detail=''):
        return ('<div style="display:flex;justify-content:space-between;padding:4px 0;border-bottom:1px solid var(--stroke-light)">'
                + '<span style="color:#666;font-size:0.9rem">' + e(label) + '</span>'
                + '<span style="font-weight:600;font-variant-numeric:tabular-nums">' + str(value) + '</span>'
                + ('<span style="color:#666;font-size:0.9rem;margin-left:8px">' + e(detail) + '</span>' if detail else '')
                + '</div>')

    summary = ('<div style="display:flex;flex-wrap:wrap;gap:12px;margin-bottom:12px">'
               + ''.join(row(l, v, d) for l, v, d in [
                   ('Total requests', len(requests), ''),
                   ('Open', len(open_r), '' + ('· ' + str(len(waiting)) + ' waiting to send' if waiting else '')),
                   ('Overdue', len(overdue), 'deadline passed'),
                   ('Closed', len(closed), 'done or dropped'),
                   ('Complaints filed', len(complaints), 'with your authority'),
               ]) + '</div>')

    def esc_table(text):
        return e(text).replace('\n', '<br>')

    def need_table():
        rows = []
        for r in sorted(open_r, key=lambda x: x.get('due') or '9999'):
            code, words = tracker.step(r, day)
            pending = tracker.waiting(r)
            action = (pending[0]['title'].lower() + ' ready to ' + ('submit' if r['via'] == 'form' else 'send')
                      if pending else humanize(code))
            due_txt = r.get('due') or '—'
            if r.get('due') and clock.parse(r['due']) < day:
                due_txt = '<span style="color:#b00020">' + due_txt + ' (overdue)</span>'
            rows.append('<tr>'
                        + '<td style="padding:6px 8px;border-bottom:1px solid #eee;white-space:nowrap">' + esc_table(r['ref']) + '</td>'
                        + '<td style="padding:6px 8px;border-bottom:1px solid #eee">' + esc_table(r['company_name']) + '</td>'
                        + '<td style="padding:6px 8px;border-bottom:1px solid #eee;font-size:0.9rem;color:#555">' + esc_table(r['kind']) + '</td>'
                        + '<td style="padding:6px 8px;border-bottom:1px solid #eee;font-size:0.9rem;white-space:nowrap">' + due_txt + '</td>'
                        + '<td style="padding:6px 8px;border-bottom:1px solid #eee">' + esc_table(action) + '</td>'
                        + '</tr>')
        if not rows:
            return '<p style="color:#666">Nothing needs you right now.</p>'
        return ('<table style="width:100%;border-collapse:collapse;font-size:0.9rem">'
                + '<thead><tr>'
                + ''.join('<th style="text-align:left;padding:6px 8px;border-bottom:2px solid #ddd;font-size:0.8rem;color:#555">'
                          + h + '</th>' for h in ('Ref', 'Company', 'Kind', 'Due', 'What it needs'))
                + '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table>')

    def all_table():
        rows = []
        for r in sorted(requests, key=lambda x: (x.get('created') or ''), reverse=True):
            state_lbl = r['state']
            if state_lbl == 'done':
                state_lbl = 'closed'
            rows.append('<tr>'
                        + '<td style="padding:6px 8px;border-bottom:1px solid #eee;white-space:nowrap">' + esc_table(r['ref']) + '</td>'
                        + '<td style="padding:6px 8px;border-bottom:1px solid #eee">' + esc_table(r['company_name']) + '</td>'
                        + '<td style="padding:6px 8px;border-bottom:1px solid #eee;font-size:0.9rem;color:#555">' + esc_table(r['kind']) + '</td>'
                        + '<td style="padding:6px 8px;border-bottom:1px solid #eee;font-size:0.9rem">' + esc_table(humanize(state_lbl)) + '</td>'
                        + '<td style="padding:6px 8px;border-bottom:1px solid #eee;white-space:nowrap">' + esc_table(r.get('due') or '—') + '</td>'
                        + '<td style="padding:6px 8px;border-bottom:1px solid #eee;white-space:nowrap">' + esc_table(r.get('sent') or '—') + '</td>'
                        + '</tr>')
        if not rows:
            return '<p style="color:#666">No requests yet.</p>'
        return ('<table style="width:100%;border-collapse:collapse;font-size:0.9rem">'
                + '<thead><tr>'
                + ''.join('<th style="text-align:left;padding:6px 8px;border-bottom:2px solid #ddd;font-size:0.8rem;color:#555">'
                          + h + '</th>' for h in ('Ref', 'Company', 'Kind', 'State', 'Due', 'Sent'))
                + '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table>')

    def activity_table():
        events = []
        for r in requests:
            for ev in (r.get('events') or []):
                events.append((ev.get('date') or '', r['ref'], r['company_name'], ev.get('text') or ''))
        events.sort(reverse=True)
        rows = []
        for at, ref, company, text in events[:15]:
            rows.append('<tr>'
                        + '<td style="padding:6px 8px;border-bottom:1px solid #eee;white-space:nowrap;color:#555;font-size:0.9rem">' + esc_table(at) + '</td>'
                        + '<td style="padding:6px 8px;border-bottom:1px solid #eee;white-space:nowrap">' + esc_table(ref) + '</td>'
                        + '<td style="padding:6px 8px;border-bottom:1px solid #eee">' + esc_table(company) + '</td>'
                        + '<td style="padding:6px 8px;border-bottom:1px solid #eee">' + esc_table(text) + '</td>'
                        + '</tr>')
        if not rows:
            return '<p style="color:#666">No activity yet.</p>'
        return ('<table style="width:100%;border-collapse:collapse;font-size:0.9rem">'
                + '<thead><tr>'
                + ''.join('<th style="text-align:left;padding:6px 8px;border-bottom:2px solid #ddd;font-size:0.8rem;color:#555">'
                          + h + '</th>' for h in ('When', 'Ref', 'Company', 'What happened'))
                + '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table>')

    def humanize(word):
        return str(word or '').replace('_', ' ')

    score_rows = tracker.score(state, day)
    score_html = ''
    if score_rows:
        score_html = ('<section style="border:1px solid var(--stroke);border-radius:8px;padding:12px 16px;margin:12px 0">'
                      + '<h2 style="margin:0 0 6px;font-size:1.1rem">How each company did</h2>'
                      + '<table style="width:100%;border-collapse:collapse;font-size:0.9rem">'
                      + '<thead><tr>'
                      + ''.join('<th style="text-align:left;padding:6px 8px;border-bottom:2px solid #ddd;font-size:0.8rem;color:#555">'
                                + h + '</th>' for h in ('Company', 'Asked', 'Days', 'Late', 'Outcome'))
                      + '</tr></thead><tbody>'
                      + ''.join('<tr>'
                                + '<td style="padding:6px 8px;border-bottom:1px solid #eee">' + esc_table(r['company']) + '</td>'
                                + '<td style="padding:6px 8px;border-bottom:1px solid #eee;font-size:0.9rem;color:#555">' + esc_table(r['kind']) + '</td>'
                                + '<td style="padding:6px 8px;border-bottom:1px solid #eee;white-space:nowrap">' + str(r['days']) + '</td>'
                                + '<td style="padding:6px 8px;border-bottom:1px solid #eee;white-space:nowrap">' + str(r['late']) + '</td>'
                                + '<td style="padding:6px 8px;border-bottom:1px solid #eee;font-size:0.9rem">' + esc_table(('still waiting' if r['open'] else 'closed')
                                                                                   + (', refused' if r['refusals'] else '')
                                                                                   + (', complaint filed' if r['complaint'] else '')) + '</td>'
                                + '</tr>' for r in score_rows)
                      + '</tbody></table></section>')

    body = ('<style>'
            + ':root{--stroke:#c9d1d9;--stroke-light:#eaeaea}'
            + 'body{font:16px/1.5 system-ui,sans-serif;max-width:900px;margin:2rem auto;padding:0 1rem;color:#1b1f23;background:#fff}'
            + 'h1{margin:0 0 8px;font-size:1.5rem}'
            + 'p{margin:8px 0;color:#444}'
            + '</style>'
            + '<h1>GDPR Chaser · Requests</h1>'
            + '<p style="color:#555">Where each request stands, what needs you, and what is late. Nothing on this page goes anywhere.</p>'
            + summary
            + card('What needs you', need_table())
            + card('All requests', all_table())
            + card('Recent activity', activity_table())
            + score_html
            + '<p style="color:#666;font-size:0.9rem">Generated ' + day.isoformat() + '. Open with: python3 gdpr_chaser.py dashboard</p>')
    return storage.write_private(storage.outbox() / 'dashboard.html', page(APP + ': requests dashboard', body)), len(requests)


def complaint_page(request: dict, text: str, authority: dict) -> Path:
    link = authority.get('complaint') or authority['web']
    body = ('<p>For <strong>' + e(authority['name']) + '</strong>. Check every line, add the company\'s replies, then file it yourself.</p><a class="go" target="_blank" rel="noopener noreferrer" href="'
            + e(link) + '">Open the authority\'s page</a>' + copy('c', 'complaint') + '<pre id="c">' + e(text) + '</pre><p>When it is filed, run <code>filed ' + request['ref'] + '</code>.</p>')
    storage.write_private(storage.outbox() / ('complaint-' + request['ref'] + '.txt'), text)
    return storage.write_private(storage.outbox() / ('complaint-' + request['ref'] + '.html'), page('Complaint against ' + request['company_name'], body))
