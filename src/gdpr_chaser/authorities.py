"""The data protection authority for where you live, and for Germany the one for your Land."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .errors import Oops

FILE = json.loads((Path(__file__).parent / 'data' / 'authorities.json').read_text(encoding='utf-8'))
COUNTRIES: dict[str, dict[str, Any]] = FILE['countries']
LAENDER: dict[str, dict[str, Any]] = FILE['germany']
ALIASES = {'uk': 'gb', 'united kingdom': 'gb', 'great britain': 'gb', 'england': 'gb', 'scotland': 'gb', 'wales': 'gb',
           'northern ireland': 'gb', 'republic of ireland': 'ie', 'eire': 'ie', 'el': 'gr', 'czech republic': 'cz',
           'holland': 'nl', 'the netherlands': 'nl'}


def code(country: str) -> str:
    wanted = ' '.join(country.lower().split())
    wanted = ALIASES.get(wanted, wanted)
    for key, entry in COUNTRIES.items():
        if wanted in (key, entry['country'].lower()):
            return key
    raise Oops('No GDPR authority on file for "' + country + '". The tool covers the EU, Norway, Iceland, Liechtenstein '
               'and the UK. Use the country name or its two-letter code.')


def land(name: str) -> str:
    wanted = name.lower().strip()
    for key, entry in LAENDER.items():
        if wanted in (key, entry['land'].lower()) or wanted in entry.get('also', []):
            return key
    raise Oops('Unknown Land "' + name + '". One of: ' + ', '.join(e['land'] for e in LAENDER.values()))


def for_country(country: str, land_key: str = '') -> dict[str, Any]:
    entry = COUNTRIES[country]
    if country == 'de' and land_key:
        return dict(entry, **LAENDER[land_key])
    return entry


def of(profile: dict) -> dict[str, Any]:
    return for_country(profile['country'], profile.get('land', ''))


def describe(entry: dict[str, Any]) -> str:
    lines = [entry['name'] + ' (' + entry.get('land', entry['country']) + ')', '  Website:   ' + entry['web']]
    if entry.get('complaint'):
        lines.append('  Complain:  ' + entry['complaint'])
    if entry.get('email'):
        lines.append('  Email:     ' + entry['email'])
    if entry.get('phone'):
        lines.append('  Phone:     ' + entry['phone'])
    if entry.get('note'):
        lines.append('  Note:      ' + entry['note'])
    lines.append('  Checked:   ' + entry['checked'] + ', ' + entry['source'])
    return '\n'.join(lines)
