"""The dashboard's data: where each request stands, and an estimate of the human work the answers take.

Every surface (the local page, the Hermes page, the view inside Claude or OpenClaw) draws this one snapshot, so they
always agree. It leaves out the person's name, their email addresses and the letters.

The jobs figure is an estimate, not a count of people hired. Published figures for the time one request takes are few
and high, so the hours below are this project's own cautious assumptions. Change them here and every surface follows.
Drafts, dropped drafts, bounced letters and automatic receipts count for nothing.
"""
from __future__ import annotations

import datetime as dt
import math
import statistics
from typing import Any

from . import clock, storage, templates, tracker

SCHEMA = 1
HOURS_PER_JOB = 1720    # one full-time year, the European Commission's fixed figure for Horizon 2020 staff costs
SURVEY_HOURS = 66       # per access request: Guardum survey of 100 UK data protection officers, 2020
RECEIVED = 1.0          # log it, check who is asking, find the team
REPLY = 1.0             # a person writes back about ID, details, a form, a fee, more time or a refusal
SEARCHED = 2.0          # "we hold nothing": someone had to look
MORE = 3.0              # a second answer, after the first left parts out
COMPLAINT = 8.0         # the company has to explain itself to the authority
ANSWER = {'breach': 8.0, 'access': 8.0, 'erase': 4.0, 'port': 4.0, 'object': 2.0}
HUMAN = ('extension', 'wants_id', 'wants_details', 'use_form', 'fee', 'refused')

LABELS = {'received': 'Requests received and routed', 'reply': 'Replies written by a person', 'search': 'Searches that found nothing',
          'answer': 'Answers put together', 'more': 'Missing parts supplied', 'complaint': 'Complaints to answer'}
NOTE = ('An estimate of work, not a count of people hired. The hours per step are cautious assumptions made by this project. '
        'Drafts, bounced letters and automatic receipts count for nothing.')
KIND_OF = {text: kind for kind, text in tracker.SAID.items()}
STAGES = {'to_send': 'To send', 'asked': 'Sent, no reply yet', 'receipt': 'Receipt confirmed', 'talking': 'Replied, not answered', 'chased': 'Chased', 'answered': 'Answer received',
          'complaint': 'Complaint filed', 'closed': 'Closed'}
MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()  # not strftime: that follows the computer's language
TOP = 5                 # laggards and quickest answers shown


def work(request: dict) -> list[tuple[str, str, float]]:
    """Each piece of work this request gave the company: the date, what it was, and the hours assumed for it."""
    if not request.get('sent') or request.get('bounced'):
        return []
    rows, answers = [(request['sent'], 'received', RECEIVED)], 0
    for event in request['events']:
        kind = KIND_OF.get(event['text'])
        if event['date'] < request['sent']:
            continue
        if kind in HUMAN:
            rows.append((event['date'], 'reply', REPLY))
        elif kind == 'no_data':
            rows.append((event['date'], 'search', SEARCHED))
        elif kind == 'answered':
            rows.append((event['date'], 'more', MORE) if answers else (event['date'], 'answer', ANSWER[request['kind']]))
            answers += 1
    if request.get('filed'):
        rows.append((request['filed'], 'complaint', COMPLAINT))
    return rows


def owed(request: dict) -> float:
    """Work the law still requires: an open request that nobody has answered yet."""
    if request['state'] not in ('open', 'filed') or request.get('bounced') or any(w in ('answer', 'search') for _, w, _ in work(request)):
        return 0.0
    return ANSWER[request['kind']]


def show(value: float) -> str:
    """Small shares of a job stay visible, and large numbers stay short."""
    if value <= 0:
        return '0'
    if value < 0.001:
        return 'under 0.001'
    return format(value, ',.0f' if value >= 10 else '.1f' if value >= 1 else '.2f' if value >= 0.1 else '.3f')


def jobs(requests: list[dict], day: dt.date) -> dict[str, Any]:
    """Hours in the last 12 months as a share of one full-time year: the jobs that much work keeps filled."""
    since = clock.add_months(day, -12).isoformat()
    rows = [row for r in requests for row in work(r) if row[0] > since]
    hours, coming = sum(h for _, _, h in rows), sum(owed(r) for r in requests)
    answered = sum(1 for r in requests if r['kind'] in ('breach', 'access') for date, what, _ in work(r) if what == 'answer' and date > since)
    share = hours / HOURS_PER_JOB
    lines = [{'label': label, 'count': len(own), 'hours': sum(own)} for what, label in LABELS.items() for own in [[h for _, w, h in rows if w == what]] if own]
    return {
        'value': round(share, 5), 'display': show(share), 'hours': hours, 'hours_coming': coming, 'hours_per_job': HOURS_PER_JOB,
        'share_of_next': round(share % 1, 5), 'share_coming': round(min(1 - share % 1, coming / HOURS_PER_JOB), 5),
        'people_for_one': math.ceil(HOURS_PER_JOB / hours) if 0 < share < 1 else None,
        'lines': lines, 'note': NOTE,
        'survey': {'answers': answered, 'hours': answered * SURVEY_HOURS, 'display': show(answered * SURVEY_HOURS / HOURS_PER_JOB), 'hours_each': SURVEY_HOURS,
                   'source': 'Guardum survey of 100 UK data protection officers, 2020'},
    }


def replies(request: dict) -> list[tuple[str, str]]:
    """What the company wrote since the request went out, without automatic receipts and bounces: the date and the kind."""
    found = [(e['date'], KIND_OF.get(e['text'])) for e in request['events'] if request.get('sent') and e['date'] >= request['sent']]
    return [(date, kind) for date, kind in found if kind in HUMAN or kind in ('answered', 'no_data')]


def stage(request: dict) -> str:
    """How far the request has come. It is in one stage at a time."""
    kinds = {kind for _, kind in replies(request)}
    if request['state'] in ('done', 'dropped'):
        return 'closed'
    if request['state'] == 'filed':
        return 'complaint'
    if not request.get('sent') or request.get('bounced'):
        return 'to_send'
    if kinds & {'answered', 'no_data'}:
        return 'answered'
    if tracker.has_sent(request, 'reminder') or tracker.has_sent(request, 'final'):
        return 'chased'
    if kinds:
        return 'talking'
    got_it = any(e['text'] == tracker.SAID['acknowledged'] and e['date'] >= request['sent'] for e in request['events'])
    return 'receipt' if got_it else 'asked'  # shown as progress, but the deadline keeps running


def speed(requests: list[dict], day: dt.date) -> dict[str, Any]:
    """Days from sending each request to the first answer, or to today while there is none."""
    rows, closing = [], []
    for r in requests:
        if not r.get('sent') or r.get('bounced') or r['state'] == 'dropped':
            continue
        sent, said = clock.parse(r['sent']), replies(r)
        if r['state'] == 'done':
            closing.append((clock.parse(r['closed']) - sent).days)
        answer = next((date for date, kind in said if kind in ('answered', 'no_data')), None)
        end = clock.parse(answer or r.get('closed') or day.isoformat())
        late = max(0, (end - clock.parse(r['due'])).days)
        kinds = {kind for _, kind in said}
        note = ('answered' if answer else 'closed without an answer' if r['state'] == 'done' else 'declined' if 'refused' in kinds
                else 'asked you for more, so the deadline may be paused' if kinds & {'wants_id', 'wants_details'} and not r.get('received') else 'no answer yet')
        rows.append({'ref': r['ref'], 'company': r['company_name'], 'kind': r['kind'], 'days': (end - sent).days, 'late': late, 'answered': bool(answer), 'note': note})
    laggards = sorted((r for r in rows if r['late']), key=lambda r: (-r['late'], r['company']))
    quickest = sorted((r for r in rows if r['answered'] and not r['late']), key=lambda r: (r['days'], r['company']))
    answers, middle = [r['days'] for r in rows if r['answered']], lambda days: round(statistics.median(days)) if days else None
    return {'laggards': laggards[:TOP], 'laggards_total': len(laggards), 'quickest': quickest[:TOP], 'quickest_total': len(quickest),
            'answers': len(answers), 'answer_days': middle(answers), 'closes': len(closing), 'close_days': middle(closing)}


def row(request: dict, day: dt.date) -> dict[str, Any]:
    code, words = tracker.step(request, day)
    active = request['state'] in ('open', 'filed') and bool(request.get('due')) and not request.get('bounced')
    left = (clock.parse(request['due']) - day).days if active else None
    late = active and left < 0 and not any(w in ('answer', 'search') for _, w, _ in work(request))
    status = 'closed' if code == 'closed' else 'late' if late else 'you' if code != 'wait' else 'waiting'
    return {'ref': request['ref'], 'company': request['company_name'], 'kind': request['kind'], 'about': templates.TITLE[request['kind']],
            'state': request['state'], 'stage': stage(request), 'status': status, 'needs_you': code not in ('wait', 'closed'), 'next': words,
            'sent': request.get('sent'), 'due': request.get('due'), 'days_left': left, 'hours': sum(h for _, _, h in work(request))}


def agent(requests: list[dict], rows: list[dict]) -> list[dict[str, Any]]:
    """The agent's tasks, in the order of one round. Each count comes from the letters and events on record, so none of it is a guess."""
    went = [(l['sent'], r, l) for r in requests for l in r['letters'] if l.get('sent')]
    ready = sum(len(tracker.waiting(r)) for r in requests)
    said = [(date, r) for r in requests if r.get('sent') for date, kind in ((e['date'], KIND_OF.get(e['text'])) for e in r['events'])
            if kind and kind != 'bounced' and date >= r['sent']]
    chased = [(date, r) for date, r, l in went if l['label'] in ('reminder', 'final')]
    filed = [(r['filed'], r) for r in requests if r.get('filed')]
    clocks = sorted((r for r in rows if r['state'] == 'open' and r['days_left'] is not None and r['days_left'] >= 0), key=lambda r: r['days_left'])

    def last(found: list[tuple]) -> str:
        if not found:
            return 'None yet'
        date, r = max(found, key=lambda f: f[0])[:2]
        day = clock.parse(date)
        return 'Last: ' + r['company_name'].split(' (')[0] + ', ' + str(day.day) + ' ' + MONTHS[day.month - 1]
    left = lambda n: 'today' if n == 0 else str(n) + (' day' if n == 1 else ' days')
    return [{'id': name, 'label': label, 'count': count, 'note': note} for name, label, count, note in (
        ('write', 'Letters written', len(went) + ready, str(ready) + (' waits' if ready == 1 else ' wait') + ' for your yes' if ready else 'None waiting for you'),
        ('send', 'Letters sent', len(went), last(went)),
        ('watch', 'Deadlines running', len(clocks), 'Next: ' + clocks[0]['company'].split(' (')[0] + ', ' + left(clocks[0]['days_left']) if clocks else 'None running'),
        ('reply', 'Replies logged', len(said), last(said)),
        ('chase', 'Reminders sent', len(chased), last(chased)),
        ('complain', 'Complaints filed', len(filed), last(filed)))]


def snapshot(state: dict, day: dt.date) -> dict[str, Any]:
    requests = list(state['requests'].values())
    order = {'late': 0, 'you': 1, 'waiting': 2, 'closed': 3}
    rows = sorted((row(r, day) for r in requests), key=lambda r: (order[r['status']], r['due'] or '9999', r['company']))
    live = [r for r in rows if r['state'] != 'dropped']
    stages = [{'id': name, 'label': label, 'total': len(own), **{s: sum(r['status'] == s for r in own) for s in order}}
              for name, label in STAGES.items() for own in [[r for r in live if r['stage'] == name]]]
    events = [{'date': e['date'], 'company': r['company_name'], 'ref': r['ref'], 'text': e['text']} for r in requests for e in r['events']]
    return {
        'schema': SCHEMA, 'date': day.isoformat(), 'updated': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), 'last_run': storage.last_run(),
        'jobs': jobs(requests, day), 'agent': agent(requests, rows),
        'counts': {'total': len(rows), 'needs_you': sum(r['needs_you'] for r in rows), 'waiting': sum(r['status'] == 'waiting' for r in rows),
                   'late': sum(r['status'] == 'late' for r in rows), 'closed': sum(r['state'] == 'done' for r in rows),
                   'complaints': sum(bool(r.get('filed')) for r in requests)},
        'stages': stages, 'speed': speed(requests, day),
        'requests': rows, 'activity': sorted(events, key=lambda e: e['date'], reverse=True)[:20],
    }


def text(data: dict[str, Any]) -> str:
    """The same in words, for a chat or a terminal."""
    j, c = data['jobs'], data['counts']
    out = ['Human jobs: ' + j['display'] + ' full-time (estimate: ' + format(j['hours'], 'g') + ' hours of work for companies in the last 12 months, '
           + format(j['hours_coming'], 'g') + ' more still owed)',
           str(c['total']) + ' requests: ' + str(c['needs_you']) + ' need you, ' + str(c['late']) + ' late, ' + str(c['waiting']) + ' waiting, ' + str(c['closed']) + ' closed']
    out += ['The agent so far: ' + ', '.join(t['label'].lower() + ': ' + str(t['count']) for t in data['agent'])] if c['total'] else []
    out += ['Stages: ' + ', '.join(s['label'].lower() + ': ' + str(s['total']) for s in data['stages'] if s['total'])] if c['total'] else []
    named = lambda rows, days: ', '.join(r['company'] + ' (' + r['kind'] + ', ' + str(r[days]) + ' days)' for r in rows)
    out += ['Furthest past the deadline: ' + named(data['speed']['laggards'], 'late')] if data['speed']['laggards'] else []
    out += ['Quickest answers: ' + named(data['speed']['quickest'], 'days')] if data['speed']['quickest'] else []
    return '\n'.join(out + ['  ' + r['ref'] + '  ' + r['company'] + ' (' + r['kind'] + '): ' + r['next'] for r in data['requests'] if r['status'] != 'closed'])
