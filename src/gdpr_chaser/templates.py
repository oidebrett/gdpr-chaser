"""The letters. Firm, correct and specific: every demand names the provision it rests on, and what the law does not
strictly guarantee is asked for, not claimed. docs/sources.md lists where each rule was checked."""
from __future__ import annotations

import datetime as dt
from typing import Any

from . import authorities, person

LAW = {'eu': 'GDPR', 'uk': 'UK GDPR'}
KINDS = {
    'breach': 'you were told (or read) that they were hacked: what do they hold, and what was taken?',
    'access': 'what do they hold on you, where did they get it, and who did they give it to?',
    'erase': 'delete what they hold on you',
    'object': 'stop using your data for marketing and profiling',
    'port': 'give you your data in a machine-readable file',
}
TITLE = {'breach': 'Data breach: access request under Article 15 and information under Article 34', 'access': 'Access request under Article 15',
         'erase': 'Erasure request under Article 17', 'object': 'Objection to direct marketing under Article 21(2)',
         'port': 'Data portability request under Article 20'}

# What a full answer contains. `gaps` turns the ones left out into a follow-up letter.
ACCESS = {
    'copy': ('a copy of my personal data', 'Article 15(3)'),
    'purposes': ('the purposes of the processing', 'Article 15(1)(a)'),
    'categories': ('the categories of personal data concerned', 'Article 15(1)(b)'),
    'recipients': ('the recipients to whom my data were or will be disclosed, by name', 'Article 15(1)(c)'),
    'retention': ('how long the data will be kept, or the criteria that decide it', 'Article 15(1)(d)'),
    'rights': ('the rights I have, including the right to complain to a supervisory authority', 'Article 15(1)(e) and (f)'),
    'source': ('where you got any data you did not collect from me', 'Article 15(1)(g)'),
    'profiling': ('whether there is automated decision-making, including profiling, and meaningful information about the logic involved and its consequences for me', 'Article 15(1)(h)'),
    'transfers': ('the safeguards for any transfer outside the {area}', 'Article 15(2)'),
}
BREACH = {
    'affected': ('whether my personal data were affected by the breach, yes or no', 'Articles 5(1)(a) and 15'),
    'breach-data': ('exactly which of my data were affected (for example password hashes, payment data, identity documents, messages or location)', 'Articles 5(1)(a) and 15(1)(b)'),
    'breach-nature': ('what happened, when it happened and when you discovered it', 'Article 34(2)'),
    'consequences': ('the likely consequences of the breach for me', 'Articles 34(2) and 33(3)(c)'),
    'measures': ('what you have done about it, and what I should do to protect myself', 'Articles 34(2) and 33(3)(d)'),
}
ITEMS: dict[str, dict[str, tuple[str, str]]] = {
    'access': ACCESS, 'breach': {**BREACH, **ACCESS},
    'erase': {'deleted': ('confirmation that my data were erased, and when', 'Articles 17(1) and 12(3)'),
              'kept': ('what you keep, for how long and under which exception', 'Articles 17(3) and 12(4)'),
              'recipients': ('confirmation that you told each recipient, and who they are', 'Article 19')},
    'object': {'stopped': ('confirmation that my data are no longer processed for direct marketing, including profiling', 'Article 21(3)'),
               'source': ('where you got my data', 'Article 15(1)(g)'),
               'recipients': ('the recipients to whom my data were disclosed, by name', 'Article 15(1)(c)')},
    'port': {'copy': ('my data in a structured, commonly used and machine-readable format', 'Article 20(1)')},
}


def nice(day: str | dt.date) -> str:
    day = dt.date.fromisoformat(day) if isinstance(day, str) else day
    return str(day.day) + ' ' + day.strftime('%B %Y')


def item(key: str, kind: str, law: str) -> str:
    text, article = ITEMS[kind][key]
    return text.format(area='UK' if law == 'uk' else 'European Economic Area') + ' (' + article + ')'


def bullets(keys: Any, kind: str, law: str) -> str:
    return '\n'.join('- ' + item(k, kind, law) + ';' for k in keys)[:-1] + '.'


def identify(profile: dict, extra: str = '') -> str:
    lines = ['To find my records, please search for:', '- Name: ' + profile['name'], '- Email: ' + profile['email']]
    lines += ['- Email I may also have used: ' + e for e in profile['other_emails']]
    lines += ['- ' + person.clean(extra)] if extra else []
    return '\n'.join(lines + ['Please use these details only to deal with this request.'])


def wrap(profile: dict, company: str, ref: str, *parts: str) -> str:
    return '\n\n'.join(['To the data protection officer or privacy team, ' + company, *[p for p in parts if p],
                        'Yours faithfully,\n' + profile['name'], 'Reference: ' + ref + ' (please quote it in your reply)']) + '\n'


def subject(request: dict) -> str:
    return TITLE[request['kind']] + ' ' + LAW[request['law']] + ' [' + request['ref'] + ']'


def first(profile: dict, request: dict) -> str:
    law, kind, gdpr = request['law'], request['kind'], LAW[request['law']]
    told = request.get('told', [])
    ask = bullets([k for k in ITEMS[kind] if k not in told], kind, law)
    middle = []
    if kind == 'breach':
        when = ' on ' + nice(request['notice_date']) if request.get('notice_date') else ''
        opener = ('You told me' + when + ' about a security incident at your company.' if request.get('notified', True)
                else 'I have learned' + when + ' of a security incident at your company. I cannot find a notice from you. If you sent me one, please tell me when and to which address, '
                'and send me a copy.' if request.get('notice_lost')
                else 'I have learned' + when + ' of a security incident at your company, but not from you.')
        quoted = 'Your notice said: "' + request['notice'] + '"' if request.get('notice') and request.get('notified', True) else ''
        middle = [opener + ' I am writing to find out what you hold about me and how the incident affects me.', quoted,
                  'Under Article 15 of the ' + gdpr + ' I request access to my personal data. Together with your duties of transparency and, where the breach '
                  'is likely to result in a high risk to me, of communication under Article 34, please give me:\n' + ask,
                  'Your notice already covered these points, so there is no need to repeat them unless something has changed:\n'
                  + '\n'.join('- ' + ITEMS[kind][k][0] + ';' for k in told)[:-1] + '.' if told else '',
                  'About my own case I would also like to know:\n' + '\n'.join(str(n) + '. ' + q for n, q in enumerate(request['questions'], 1)) if request.get('questions') else '',
                  'Please also tell me whether you notified the supervisory authority under Article 33, and when.' + ('' if request.get('notified', True) else
                  (' If you did not inform me' if request.get('notice_lost') else ' If you consider that you did not have to inform me individually') + ', please say which condition of Article 34(3) you rely on, or why you concluded that the risk to me is not high.')]
    elif kind == 'access':
        middle = ['Under Article 15 of the ' + gdpr + ' please confirm whether you process personal data concerning me. If you do, please give me:\n' + ask]
    elif kind == 'erase':
        middle = ['Under Article 17(1) of the ' + gdpr + ' I request that you erase the personal data you hold about me. Where you rely on consent, I withdraw it. '
                  'Where you rely on legitimate interests, I object under Article 21(1), and under Article 21(2) I object to any direct marketing.',
                  'Please give me:\n' + ask]
    elif kind == 'object':
        middle = ['Under Article 21(2) of the ' + gdpr + ' I object to the processing of my personal data for direct marketing, including profiling related to it. '
                  'Under Article 21(3) the data may no longer be processed for that purpose. You may keep the minimum needed to respect this objection.',
                  'Please give me:\n' + ask]
    else:
        middle = ['Under Article 20 of the ' + gdpr + ' please send me the personal data I provided to you, including data observed from my use of your service, '
                  'in a structured, commonly used and machine-readable format such as JSON or CSV.']
    if kind in ('access', 'breach'):
        middle.append('Please name the actual recipients. The Court of Justice held in case C-154/21 (Österreichische Post) that categories are enough only where the '
                      'recipients cannot be identified or the request is manifestly unfounded or excessive.' if law == 'eu' else
                      'Please name the actual recipients and not only categories of recipient.')
    return wrap(profile, request['company_name'], request['ref'], *middle, identify(profile, request.get('identifier', '')),
                'Article 12(3) requires an answer without undue delay and in any event within one month of receipt. If you decline any part, Article 12(4) requires you '
                'to tell me why within the same period, and to tell me about my right to complain. Please reply by email to this address.')


def deadline_note(request: dict) -> str:
    return 'The time limit in ' + ('Articles 12(3) and 12A' if request['law'] == 'uk' else 'Article 12(3)') + ' ended on ' + nice(request['due']) + '.'


def opening(request: dict) -> str:
    return 'On ' + nice(request['sent']) + ' I sent you a request under the ' + LAW[request['law']] + ' (reference ' + request['ref'] + ').'


def reminder(profile: dict, request: dict, until: dt.date) -> str:
    return wrap(profile, request['company_name'], request['ref'],
                opening(request) + ' ' + deadline_note(request) + ' I have not received a complete answer.',
                'Please send it by ' + nice(until) + '. If you believe you had good reason not to act, Article 12(4) required you to tell me so, with reasons, within that same time limit.')


def final(profile: dict, request: dict, until: dt.date, today: dt.date) -> str:
    authority = authorities.of(profile)['name']
    late = deadline_note(request) if request['due'] < today.isoformat() else 'You have declined to act on it.'
    if request['law'] == 'uk':
        # Section 164A DPA 2018, in force since 19 June 2026: the company must acknowledge within 30 days.
        extra = ('Please treat this letter as a complaint to you as controller under section 164A of the Data Protection Act 2018. You must acknowledge it within 30 days, '
                 'take appropriate steps to respond without undue delay and tell me the outcome. If it is not resolved by ' + nice(until) + ', I will complain to the ' + authority + ' under section 165 of that Act.')
    else:
        extra = ('This is my last letter before a complaint. If I do not have a complete answer by ' + nice(until) + ', I will lodge a complaint under Article 77 with ' + authority
                 + ', and enclose this correspondence. The authority can order you to comply (Article 58(2)(c)), and infringements of data subjects\' rights fall under Article 83(5)(b).')
    return wrap(profile, request['company_name'], request['ref'], opening(request) + ' ' + late, history(request), extra)


def history(request: dict) -> str:
    return 'What has happened so far:\n' + '\n'.join('- ' + nice(e['date']) + ': ' + e['text'] for e in request['events'] if e.get('public'))


def gaps(profile: dict, request: dict) -> str:
    return wrap(profile, request['company_name'], request['ref'],
                opening(request) + ' Thank you for your reply. It does not answer everything I asked for. The following is missing:\n' + bullets(request['missing'], request['kind'], request['law']),
                'Please send the missing parts, or give the specific reason and legal basis for leaving out each one (Article 12(4)). The time limit for the original request, '
                + nice(request['due']) + ', has not changed.')


def answer(profile: dict, request: dict, reply: str) -> str:
    """The answer to each way of not answering."""
    uk = request['law'] == 'uk'
    texts = {
        'wants_id': ['You have asked me to prove my identity. Article 12(6) allows that only where you have reasonable doubts about it. Please tell me what those doubts are.',
                     'I am ready to confirm the request in a proportionate way, for example through a link sent to the email address you hold for me, '
                     'by signing in to my account, or by answering a question about it.'
                     + ('' if uk else ' The European Data Protection Board considers a copy of an identity document generally not an appropriate way to verify a request (Guidelines 01/2022, paragraphs 73 to 75).'),
                     'If you still need a document, please explain why nothing less will do, which parts I may black out, and when you will delete it.'],
        'wants_details': ['You have asked me to be more specific. My request covers all personal data you process about me. The details in it are enough to start a reasonable search.',
                          'Please deal with everything you can find with them now, and tell me precisely what else you need and which part of the request it is for.'],
        'use_form': ['You have asked me to use a form or portal. Please process the request as I sent it. The ' + LAW[request['law']] + ' prescribes no particular form for a request, and I sent it to a contact you make available.'
                     + ('' if uk else ' See European Data Protection Board Guidelines 01/2022, paragraphs 52 to 53.'), 'The time limit runs from the day you received my request.'],
        'fee': ['You have asked for a fee. Article 12(5) makes the answer free of charge, unless you can demonstrate that the request is manifestly unfounded or excessive. The burden of proof is yours. '
                'This is my first request to you of this kind' + ('.' if not request.get('repeat') else ' in several months.') + ' Please process it without charge, or give me that demonstration in writing.'],
        'refused': ['You have declined my request. Article 12(4) requires you to give me the reasons, and to tell me that I can complain to a supervisory authority and go to court.',
                    'Please name the specific provision you rely on and explain how it applies to each part of my request. If you say the request is manifestly unfounded or excessive, '
                    'Article 12(5) puts the burden of proving it on you. Any part you have no ground to refuse must still be answered.'],
        'no_data': ['You say you hold no data about me. Yet you wrote to me about a security incident, so you had at least my contact details at that time.',
                    'Please search again, including backups, archives, processors and the data set affected by the incident, and tell me where you got the address you wrote to, or when and why the data were deleted.'],
        'late_extension': ['You have told me that you need more time. An extension under ' + ('Article 12A' if uk else 'Article 12(3)') + ' is valid only if you tell me about it, with reasons, within one month of receiving the request. '
                           'That period ended on ' + nice(request['due']) + ', before you wrote.', 'My request is overdue. Please answer it now.'],
    }
    return wrap(profile, request['company_name'], request['ref'], opening(request), *texts[reply])


def complaint(profile: dict, request: dict, points: list[str]) -> str:
    authority, uk = authorities.of(profile), request['law'] == 'uk'
    letters = [l for l in request['letters'] if l.get('sent')]
    basis = 'section 165 of the Data Protection Act 2018' if uk else 'Article 77 of the GDPR'
    return '\n\n'.join([
        'To: ' + authority['name'], 'Complaint under ' + basis + ' against ' + request['company_name'],
        'COMPLAINANT\n' + profile['name'] + '\n' + profile['email'] + '\n' + authorities.COUNTRIES[profile['country']]['country'],
        'COMPANY\n' + request['company_name'] + '\nContacted at: ' + request['to'] + ('\nWebsite: ' + request['web'] if request.get('web') else ''),
        'WHAT I ASKED FOR\n' + TITLE[request['kind']] + ' ' + LAW[request['law']] + ', sent on ' + nice(request['sent']) + ', reference ' + request['ref'] + '.',
        'WHAT WENT WRONG\n' + '\n'.join('- ' + p for p in points),
        'WHAT HAPPENED\n' + '\n'.join('- ' + nice(e['date']) + ': ' + e['text'] for e in request['events'] if e.get('public')),
        'WHAT I ASK OF YOU\nPlease investigate, order the company to answer my request in full, and use your corrective powers as you see fit. Please keep me informed of progress and the outcome.',
        'ENCLOSED\n' + '\n'.join(str(n) + '. ' + l['title'] + ' of ' + nice(l['sent']) for n, l in enumerate(letters, 1)) + '\n(Add the company\'s replies and, for a breach, its notice to you.)',
        *['ENCLOSURE ' + str(n) + ': ' + l['title'] + ', ' + nice(l['sent']) + '\n' + 'Subject: ' + l['subject'] + '\n\n' + l['body'].strip() for n, l in enumerate(letters, 1)],
    ]) + '\n'
