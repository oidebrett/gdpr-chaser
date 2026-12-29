#!/usr/bin/env python3
"""(maintainers) Rebuild the bundled lists.

    python3 tools/build_data.py path/to/datenanfragen-data path/to/f-ck_data_brokers YYYY-MM-DD

companies.json comes from https://github.com/datenanfragen/data (CC0 1.0).
brokers.json comes from https://github.com/gary23w/f-ck_data_brokers (MIT): the EU and UK entries of more_brokers.json."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'src'))
from gdpr_chaser import companies  # noqa: E402

DATA = ROOT / 'src' / 'gdpr_chaser' / 'data'
PLACES = {'eu': 'eu', 'uk': 'gb', 'spain': 'es', 'austria': 'at', 'netherlands': 'nl'}


def write(name, checked, found):
    text = json.dumps({'checked': checked, 'companies': found}, ensure_ascii=False, separators=(',', ':'))
    (DATA / name).write_text(text.replace('},"', '},\n"') + '\n', encoding='utf-8')
    print(name, len(found))


def main(open_list, brokers, checked):
    records = [json.loads(f.read_text(encoding='utf-8')) for f in sorted(Path(open_list, 'companies').glob('*.json'))]
    write('companies.json', checked, companies.compact(records, checked))
    raw = json.loads(Path(brokers, 'src/fuck_data_brokers/data/more_brokers.json').read_text(encoding='utf-8'))
    rows = next(v for v in raw.values() if isinstance(v, list) and v and isinstance(v[0], dict))
    found = {}
    for r in rows:
        where = [PLACES[p] for p in r.get('only', []) if p in PLACES]
        if not where or not (r.get('email') or r.get('rights_url')):
            continue
        entry = {'name': r['name'], 'email': r.get('email', ''), 'form': r.get('rights_url', ''), 'web': r.get('website', ''),
                 'countries': where, 'types': ['data broker'], 'checked': r.get('checked', ''), 'source': r.get('evidence', '')}
        found['broker-' + '-'.join(companies.plain(r['name']).split())] = {k: v for k, v in entry.items() if v}
    write('brokers.json', checked, found)


if __name__ == '__main__':
    main(*sys.argv[1:4])
