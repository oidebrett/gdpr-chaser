"""A first guess at what a reply means. It is only ever a suggestion: the person confirms it before anything changes."""
from __future__ import annotations

import re

RULES = [
    ('bounced', r'delivery (?:status notification|has failed|failed)|undeliverable|could not be delivered|address not found|user unknown|mailbox (?:is )?(?:full|unavailable)|unzustellbar'),
    ('extension', r'(?:extend|extension|additional (?:time|two months)|further two months|two further months|need more time|frist.{0,40}verl[aä]nger)'),
    ('fee', r'(?:administrat\w+|processing|reasonable) (?:fee|charge)|\bpay(?:ment)? of\b.{0,30}(?:€|£|eur|gbp)'),
    ('wants_id', r'(?:copy|photo|scan|picture) of (?:your |a |an )?(?:valid |photo |government[- ]issued )*(?:id\b|identity|identification|passport|driv)|proof of (?:your )?identity|(?:verify|confirm) your identity|personalausweis|ausweiskopie'),
    ('no_data', r"(?:do not|don['’]t|did not|not|no longer) (?:hold|have|store|process|find|locate|possess)(?: \w+){0,3} (?:data|information|records?|account)|no (?:personal )?(?:data|records?|information|account)(?: \w+){0,4} (?:found|held|stored)|keine (?:personenbezogenen )?daten"),
    ('refused', r"(?:unable|not able|cannot|can['’]t|will not|won['’]t|not obliged|not required) (?:to )?(?:comply|provide|fulfil|process|disclose|act)|(?:refuse|declin|reject)\w* (?:your|the|to)|manifestly unfounded|\bexcessive\b"),
    ('use_form', r'(?:use|complete|submit|fill (?:in|out)|via|through|visit)(?: \w+){0,6} (?:form|portal|webform|privacy cent(?:er|re))|log ?in to your account'),
    ('wants_details', r'(?:more|further|additional) (?:details?|information)|please (?:clarify|specify)|be more specific'),
    ('answered', r'(?:attached|enclosed|please find|download)(?: \w+){0,8} (?:data|copy|report|information|response|file)|your (?:data|account) (?:has|have) been (?:deleted|erased|removed)'),
    ('acknowledged', r'(?:have|has been|we) received(?: \w+){0,3}|thank you for (?:contacting|your (?:email|message|request))|ticket|eingegangen'),
]


def own_words(text: str) -> str:
    """The reply without the letter it quotes, which mentions refusals, fees and forms itself."""
    kept = []
    for line in text.splitlines():
        if re.match(r'\s*(?:-{2,} ?Original Message|On .{5,120} wrote:|Am .{5,120} schrieb|_{10,}|From: )', line):
            break
        if not line.lstrip().startswith('>'):
            kept.append(line)
    return ' '.join(' '.join(kept).split())


def guess(text: str) -> str:
    words = own_words(text).lower()
    return next((kind for kind, rule in RULES if re.search(rule, words)), '')
