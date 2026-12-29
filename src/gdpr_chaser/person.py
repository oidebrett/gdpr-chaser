"""Who is asking."""
from __future__ import annotations

import re
from typing import Any

from . import authorities
from .errors import Oops

EMAIL = re.compile(r'[^@\s<>,;:"]+@[^@\s<>,;:"]+\.[^@\s<>,;:"]+')


def clean(text: str) -> str:
    """One line, no control characters: these values go into email headers."""
    return ' '.join(''.join(c if c.isprintable() else ' ' for c in text).split())


def email(text: str) -> str:
    text = clean(text)
    if not EMAIL.fullmatch(text):
        raise Oops('That does not look like an email address: ' + text)
    return text


def build(name: str, address: str, country: str, others: str = '', land: str = '') -> dict[str, Any]:
    name = clean(name)
    if not name:
        raise Oops('Your name is needed: a company has to know whose data to look for.')
    code = authorities.code(country)
    if land:
        land = authorities.land(land)
    return {'name': name, 'email': email(address), 'country': code, 'land': land if code == 'de' else '',
            'other_emails': [email(e) for e in re.split(r'[,\s]+', others) if e]}


def need(state: dict) -> dict[str, Any]:
    if not state['profile']:
        raise Oops('Tell the tool who you are first: run "setup".')
    return state['profile']


def law(profile: dict) -> str:
    return 'uk' if profile['country'] == 'gb' else 'eu'
