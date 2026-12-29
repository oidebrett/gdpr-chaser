"""Each request from draft to closed: the deadline, what comes next, and the step up when a company does not answer.

The ladder: request, reminder when the legal deadline has passed, last letter, complaint to the authority. It moves only
when the company has missed a deadline or refused, and every letter waits for the person to send it."""
from __future__ import annotations

import datetime as dt
import re
import secrets
from typing import Any

from . import authorities, clock, companies, person, templates
from .errors import Oops

REMINDER_DAYS = 7
FINAL_DAYS = {'eu': 14, 'uk': 30}  # UK: the statutory time to acknowledge a complaint (section 164A DPA 2018)
ANSWER_DAYS = 7
AGAIN_DAYS = 180
FILED_DAYS = 92  # Article 78(2): the authority has three months to tell you about progress or the outcome
REPLIES = {
    'acknowledged': 'they confirmed receipt, nothing more', 'extension': 'they want more time', 'wants_id': 'they ask for proof of identity',
    'wants_details': 'they ask you to be more specific', 'use_form': 'they send you to a form or portal', 'fee': 'they want to charge you',
    'refused': 'they decline', 'no_data': 'they say they hold nothing about you', 'answered': 'they sent an answer, complete or not',
    'bounced': 'the email could not be delivered',
}
SAID = {
    'acknowledged': 'The company confirmed receipt.', 'extension': 'The company asked for more time.', 'wants_id': 'The company asked for proof of identity.',
    'wants_details': 'The company asked me to be more specific.', 'use_form': 'The company told me to use its form or portal.', 'fee': 'The company asked for a fee.',
    'refused': 'The company declined the request.', 'no_data': 'The company said it holds no data about me.', 'answered': 'The company sent a reply.',
    'bounced': 'The email could not be delivered.',
}


def log(request: dict, day: dt.date, text: str, public: bool = True) -> None:
    request['events'].append({'date': day.isoformat(), 'text': text, 'public': public})
    request['events'].sort(key=lambda e: e['date'])


def get(state: dict, ref: str) -> dict[str, Any]:
    if ref in state['requests']:
        return state['requests'][ref]
    raise Oops('No request with the reference ' + ref + '. "list" shows them all.')


def waiting(request: dict) -> list[dict[str, Any]]:
    return [] if request['state'] in ('done', 'dropped') else [l for l in request['letters'] if not l.get('sent')]


def queue(request: dict, label: str, title: str, body: str, day: dt.date, **more: Any) -> dict[str, Any]:
    """At most one letter waits per request: a newer one takes the place of one that never went."""
    request['letters'] = [l for l in request['letters'] if l.get('sent')]
    letter = dict(label=label, title=title, body=body, created=day.isoformat(), sent=None,
                  subject=('' if label == 'request' else 'Re: ') + templates.subject(request), **more)
    request['letters'].append(letter)
    return letter


LISTED = re.compile(r'^(?:(?:\(?\d{1,2}[.)]|[-*•–])(?:\s+|$))+')  # "1. ", "2) ", "- ": the letter numbers the questions itself
FACTS = ('notice_date', 'notice', 'notified', 'identifier', 'told', 'questions', 'notice_lost')  # what a person said about a request


def ask(state: dict, name: str, kind: str, day: dt.date, *, notice_date: str = '', notice: str = '', notified: bool = True,
        identifier: str = '', again: bool = False, told: Any = (), questions: Any = (), notice_lost: bool = False) -> dict[str, Any]:
    profile = person.need(state)
    key, company = companies.pick(state, name, profile['country'])
    to = companies.route(company)
    if not to:
        raise Oops('There is no contact on file for ' + company['name'] + '. Look in its privacy policy, then: add "' + company['name'] + '" --email ...')
    earlier = [r for r in state['requests'].values() if r['company'] == key and r['kind'] == kind and r['state'] != 'dropped']
    if any(r['state'] != 'done' for r in earlier):
        raise Oops('You already have an open request of this kind with ' + company['name'] + '. "list" shows it.')
    recent = [r for r in earlier if r.get('sent') and clock.parse(r['sent']) > clock.after(day, -AGAIN_DAYS)]
    if recent and not again:
        raise Oops('You asked ' + company['name'] + ' the same thing on ' + recent[-1]['sent'] + '. A company may refuse or charge for repeated requests (Article 12(5)). '
                   'If something new has happened, add --again.')
    if notice_date and clock.parse(notice_date) > day:
        raise Oops('The date of the notice is in the future.')
    notified = notified and not notice_lost
    if told and (kind != 'breach' or not notified):
        raise Oops('"told" is for a breach they notified you about.')
    if [t for t in told if t not in templates.BREACH]:
        raise Oops('What a notice can already cover: ' + ', '.join(templates.BREACH))
    if questions and kind != 'breach':
        raise Oops('Extra questions go with a breach request.')
    ref = 'gdpr-' + secrets.token_hex(4)
    request: dict[str, Any] = {
        'ref': ref, 'company': key, 'company_name': company['name'], 'to': to, 'via': 'email' if '@' in to and '/' not in to else 'form', 'web': company.get('web', ''),
        'kind': kind, 'law': person.law(profile), 'state': 'draft', 'created': day.isoformat(), 'sent': None, 'due': None, 'quiet_until': None,
        'refusals': 0, 'missing': [], 'events': [], 'letters': [], 'repeat': bool(recent), 'notified': notified, 'notice_lost': notice_lost,
        'told': [k for k in templates.BREACH if k in told], 'questions': [q for q in (LISTED.sub('', person.clean(q))[:500] for q in questions) if q],
        'notice_date': notice_date, 'notice': person.clean(notice)[:600], 'identifier': person.clean(identifier),
    }
    if kind == 'breach' and notified and notice_date:
        log(request, clock.parse(notice_date), 'The company told me about a security incident.')
    queue(request, 'request', 'Request', templates.first(profile, request), day)
    state['requests'][ref] = request
    return request


def reset(state: dict, day: dt.date) -> tuple[int, list[dict[str, Any]]]:
    """Forget every request and draft the open drafts again from the same facts. Never once a letter has gone: that would lose a legal deadline."""
    old = list(state['requests'].values())
    gone = [r['ref'] for r in old if r.get('sent')]
    if gone:
        raise Oops('Already sent: ' + ', '.join(gone) + '. A reset would lose their deadlines, so nothing was changed. Use "drop REF" for single drafts.')
    fresh = dict(state, requests={})
    made = [ask(fresh, r['company'], r['kind'], day, **{k: r[k] for k in FACTS if k in r}) for r in old if r['state'] == 'draft']
    state['requests'] = fresh['requests']  # only now, so a draft that cannot be made again leaves the records alone
    return len(old), made


def sent(request: dict, day: dt.date) -> None:
    """The waiting letter went out. Only now does a clock start."""
    pending = waiting(request)
    if not pending:
        raise Oops('Nothing is waiting to go for ' + request['ref'] + '.')
    letter = pending[0]
    letter['sent'] = day.isoformat()
    if letter['label'] == 'request':
        request.update(state='open', sent=day.isoformat(), due=clock.due(day).isoformat())
    else:
        wait = {'reminder': REMINDER_DAYS, 'final': FINAL_DAYS[request['law']]}.get(letter['label'], ANSWER_DAYS)
        request['quiet_until'] = clock.after(day, wait).isoformat()
    log(request, day, {'request': 'I sent the request.', 'reminder': 'I sent a reminder.', 'final': 'I sent a last letter before complaining.'}
        .get(letter['label'], 'I answered: ' + letter['title'].lower() + '.'))


def has_sent(request: dict, label: str) -> bool:
    return any(l['label'] == label and l.get('sent') for l in request['letters'])


def step(request: dict, day: dt.date) -> tuple[str, str]:
    """What this request needs now: a code, and the words for it."""
    if request['state'] == 'dropped':
        return 'closed', 'dropped'
    if request['state'] == 'done':
        return 'closed', 'closed'
    if waiting(request):
        return 'send', waiting(request)[0]['title'].lower() + ' ready to ' + ('submit' if request['via'] == 'form' else 'send')
    if request['state'] == 'filed':
        until = clock.after(clock.parse(request['filed']), FILED_DAYS)
        return ('ask-authority', 'complaint filed over three months ago: ask the authority for news') if day > until else ('wait', 'complaint with the authority since ' + request['filed'])
    if request.get('bounced'):
        return 'contact', 'address does not work: find another, then "readdress"'
    if request.get('check'):
        return 'check', 'they answered: "gaps" if parts are missing, "done" if not'
    due, quiet = clock.parse(request['due']), request.get('quiet_until')
    if has_sent(request, 'final'):
        if day > clock.parse(quiet):
            return 'complain', 'last letter ran out on ' + quiet + ': file a complaint'
        return 'wait', 'last letter sent, waiting until ' + quiet
    if quiet and day <= clock.parse(quiet):
        return 'wait', 'waiting for an answer until ' + max(quiet, request['due'])
    if request['refusals'] >= 2:
        return 'final', 'refused twice: last letter due'
    late = (day - due).days
    if has_sent(request, 'reminder') and late > clock.GRACE_DAYS:
        return 'final', str(late) + ' days late: last letter due'
    if late > clock.GRACE_DAYS:
        return 'reminder', str(late) + ' days late: reminder due'
    if late > 0:
        return 'wait', 'deadline passed on ' + request['due'] + ', reminder in a few days'
    return 'wait', 'answer due by ' + request['due'] + (' (extended)' if request.get('extended') else '')


def draft_step(profile: dict, request: dict, code: str, day: dt.date) -> None:
    if code == 'reminder':
        queue(request, code, 'Reminder', templates.reminder(profile, request, clock.after(day, REMINDER_DAYS)), day)
    else:
        queue(request, code, 'Last letter before a complaint', templates.final(profile, request, clock.after(day, FINAL_DAYS[request['law']]), day), day)


def chase(state: dict, day: dt.date) -> list[tuple[dict, str, str]]:
    """Write every letter that has become due. Returns what needs the person, with the reason."""
    profile, found = person.need(state), []
    for request in state['requests'].values():
        code, words = step(request, day)
        if code in ('reminder', 'final'):
            draft_step(profile, request, code, day)
            found.append((request, code, words))
        elif code in ('send', 'check', 'complain', 'ask-authority', 'contact'):
            found.append((request, code, words))
    return found


def refresh(state: dict, day: dt.date) -> None:
    """A reminder or last letter names a date. One written on an earlier day is dated again before it goes."""
    for request in state['requests'].values():
        for letter in waiting(request):
            if letter['label'] in ('reminder', 'final') and letter['created'] != day.isoformat() and not letter.get('edited'):
                draft_step(person.need(state), request, letter['label'], day)


def reply(state: dict, ref: str, kind: str, day: dt.date) -> str:
    """Record what the company wrote, and draft the answer if there is one. Returns what the person should do now."""
    if kind not in REPLIES:
        raise Oops('Say what the reply is: ' + ', '.join(REPLIES))
    profile, request = person.need(state), get(state, ref)
    if request['state'] not in ('open', 'filed'):
        raise Oops(ref + ' is not waiting for a reply. Was it sent? Record that with "sent ' + ref + '".')
    if day < clock.parse(request['sent']):
        raise Oops('That reply is dated before the request went out.')
    log(request, day, SAID[kind])
    due = clock.parse(request['due'])
    draft = lambda title: queue(request, kind, title, templates.answer(profile, request, kind), day)
    if request['state'] == 'filed':
        return 'Recorded. Send the reply on to the authority: it belongs with your complaint.'
    if kind == 'acknowledged':
        return 'Recorded. The deadline stays ' + request['due'] + '.'
    request['check'] = kind in ('answered', 'no_data')
    if kind == 'answered':
        return 'Check that nothing is missing: "gaps ' + ref + '" shows what a full answer contains. If it is complete, run "done ' + ref + '".'
    if kind == 'bounced':
        request['bounced'] = True
        return 'This request did not arrive, so no deadline is running. Find another address, then: readdress ' + ref + ' ADDRESS'
    if kind == 'extension':
        if day > due or request.get('extended'):
            kind = 'late_extension'
            if day > due:
                draft('Objection to a late extension')
                return 'That came after the deadline of ' + request['due'] + ', so it is not a valid extension. A letter saying so is ready.'
            return 'They already extended once, up to the legal maximum of three months. The deadline stays ' + request['due'] + '.'
        request.update(extended=True, due=clock.due(clock.parse(request['received'] if request.get('received') else request['sent']), 3).isoformat())
        return ('Recorded. The law allows up to two more months if they gave reasons (complex or many requests). New deadline: ' + request['due']
                + '. If they gave no reasons, record it as "refused" instead.')
    if kind == 'no_data' and not (request['kind'] == 'breach' and request.get('notified', True)):
        return 'They hold nothing, they say. If you believe that, run "done ' + ref + '". If you had an account there, "gaps ' + ref + '" asks again.'
    request['check'] = False
    if kind == 'refused':
        request['refusals'] += 1
        if request['refusals'] >= 2:
            request['quiet_until'] = None
            draft_step(profile, request, 'final', day)
            return 'That is the second refusal. The last letter before a complaint is ready.'
    draft({'wants_id': 'Answer about identity', 'wants_details': 'Answer about details', 'use_form': 'Answer about their form', 'fee': 'Answer about a fee',
           'refused': 'Answer to a refusal', 'no_data': 'Answer to "we hold nothing"'}[kind])
    said = 'A reply is ready to send.'
    if kind in ('wants_id', 'wants_details'):
        said += (' If what they ask for is reasonable, the law can pause the deadline until they have it. If you do give it to them, run "resume ' + ref + '" so the deadline is counted from that day.')
    if kind == 'use_form':
        said += ' Using their form is often quicker. If you do, run "drop-letter ' + ref + '" and keep the original deadline.'
    return said


def resume(request: dict, day: dt.date) -> None:
    """The person gave the company what it asked for: count the month from that day, the reading that favours the company."""
    if request['state'] != 'open':
        raise Oops(request['ref'] + ' is not open.')
    if day < clock.parse(request['sent']):
        raise Oops('That is before the request went out.')
    request.update(received=day.isoformat(), due=clock.due(day, 3 if request.get('extended') else 1).isoformat(), quiet_until=None, check=False)
    request['letters'] = [l for l in request['letters'] if l.get('sent')]
    log(request, day, 'I gave the company the information it asked for.')


def gaps(state: dict, ref: str, missing: list[str], day: dt.date) -> None:
    profile, request = person.need(state), get(state, ref)
    known = templates.ITEMS[request['kind']]
    unknown = [m for m in missing if m not in known]
    if unknown:
        raise Oops('Not on the list: ' + ', '.join(unknown) + '. Choose from: ' + ', '.join(known))
    if request['state'] != 'open':
        raise Oops(ref + ' is not open.')
    request.update(missing=[k for k in known if k in missing], check=False)
    queue(request, 'gaps', 'Request for the missing parts', templates.gaps(profile, request), day)


def close(request: dict, day: dt.date, how: str = 'done') -> None:
    if how == 'done' and not request['sent']:
        raise Oops('It was never sent. Use "drop ' + request['ref'] + '" to throw the draft away.')
    log(request, day, 'I closed the request.' if how == 'done' else 'I dropped the request.', public=False)
    request.update(state=how, closed=day.isoformat())


def readdress(request: dict, to: str, day: dt.date) -> None:
    to = to if companies.web(to) else person.email(to)
    if request['state'] not in ('draft', 'open') or not (request.get('bounced') or request['state'] == 'draft'):
        raise Oops('Only a draft, or a request that bounced, can go to another address.')
    first = next(l for l in request['letters'] if l['label'] == 'request')
    request.update(to=to, via='form' if companies.web(to) else 'email', bounced=False, state='draft', sent=None, due=None, quiet_until=None)
    request['letters'] = [dict(first, sent=None, created=day.isoformat())]


def points(request: dict, day: dt.date) -> list[str]:
    """What the record itself shows the company did wrong. Nothing here is guessed."""
    out, due = [], clock.parse(request['due'])
    replied = any(e['text'] in (SAID['answered'], SAID['no_data']) for e in request['events'])
    end = clock.parse(request['closed']) if request.get('closed') else day
    if end > due and not replied:
        out.append('No answer within the time limit in Article 12(3), which ended on ' + templates.nice(request['due']) + '. It is now ' + str((end - due).days) + ' days late.')
    if request['refusals']:
        out.append('The company declined the request. I do not accept that it had a ground to do so (Article 12(4) and 12(5)).')
    if request['missing']:
        out.append('The answer is incomplete. Still missing: ' + '; '.join(templates.item(k, request['kind'], request['law']) for k in request['missing']) + '.')
    if any(l['label'] == 'late_extension' or l['title'] == 'Objection to a late extension' for l in request['letters']):
        out.append('The company announced an extension only after the time limit had passed.')
    if any(e['text'] == SAID['fee'] for e in request['events']):
        out.append('The company asked for a fee for a request that is free of charge (Article 12(5)).')
    if any(e['text'] == SAID['wants_id'] for e in request['events']):
        out.append('The company asked for proof of identity (Article 12(6)); see the correspondence.')
    return out


def complaint(state: dict, ref: str, day: dt.date, force: bool = False) -> tuple[str, list[str]]:
    """The complaint to the authority, and what the person should check before filing it."""
    profile, request = person.need(state), get(state, ref)
    if not request.get('sent') or request['state'] not in ('open', 'filed'):
        raise Oops('There is nothing to complain about yet: the request is not open.')
    found, checks = points(request, day), []
    if not found:
        raise Oops('The record shows no infringement: the deadline is ' + request['due'] + ' and the company has not refused.')
    if not has_sent(request, 'final'):
        checks.append('You have not sent a last letter. Authorities expect you to raise it with the company first.')
    elif step(request, day)[0] == 'wait' and request['state'] == 'open':
        checks.append('The date in your last letter, ' + request['quiet_until'] + ', has not passed yet.')
    if any(e['text'] in (SAID['wants_id'], SAID['wants_details']) for e in request['events']) and not request.get('received'):
        checks.append('The company asked you for something. If that was reasonable, its deadline may have been paused.')
    if checks and not force:
        raise Oops('Not ready to file:\n- ' + '\n- '.join(checks) + '\nAdd --force to write the complaint anyway.')
    if profile['country'] == 'de' and not profile.get('land'):
        checks.append('Set your Land first (setup --land), or the complaint goes to the federal authority, which does not cover most private companies.')
    return templates.complaint(profile, request, found), checks


def filed(request: dict, day: dt.date, number: str = '') -> None:
    if request['state'] != 'open':
        raise Oops(request['ref'] + ' is not open.')
    request['letters'] = [l for l in request['letters'] if l.get('sent')]
    request.update(state='filed', filed=day.isoformat(), case=person.clean(number))
    log(request, day, 'I filed a complaint with the authority' + (', case ' + request['case'] if request['case'] else '') + '.')


def score(state: dict, day: dt.date) -> list[dict[str, Any]]:
    """How each company did, from your own records: days late, refusals, complaints."""
    rows = []
    for r in state['requests'].values():
        if not r.get('sent') or r['state'] == 'dropped':
            continue
        end, due = clock.parse(r['closed']) if r.get('closed') else day, clock.parse(r['due'])
        rows.append({'company': r['company_name'], 'kind': r['kind'], 'days': (end - clock.parse(r['sent'])).days, 'late': max(0, (end - due).days),
                     'refusals': r['refusals'], 'complaint': bool(r.get('filed')), 'open': r['state'] != 'done'})
    return sorted(rows, key=lambda x: (-x['late'], -x['refusals'], x['company']))
