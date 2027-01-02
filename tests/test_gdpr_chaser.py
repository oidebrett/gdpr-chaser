import contextlib
import datetime as dt
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'src'))
from gdpr_chaser import agents, authorities, cli, clock, companies, dashboard, mail, mcp_server, pages, replies, storage, templates, tracker  # noqa: E402
from gdpr_chaser.errors import Oops  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        patch = mock.patch.dict(os.environ, {'GDPR_CHASER_HOME': folder.name, 'GDPR_CHASER_TODAY': '2027-01-04'})
        patch.start()
        self.addCleanup(patch.stop)
        companies.cache.clear()

    def on(self, day):
        os.environ['GDPR_CHASER_TODAY'] = day

    def run_cli(self, *words, code=0):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out), mock.patch('sys.stdin', io.StringIO('')):
            self.assertEqual(cli.main(list(words)), code, out.getvalue())
        return out.getvalue()

    def start(self, country='Ireland', company='spotify', kind='breach', *more):
        self.run_cli('setup', '--name', 'Alex Example', '--email', 'alex@example.com', '--country', country, '--other', '')
        ref = re.search(r'gdpr-[0-9a-f]{8}', self.run_cli('ask', company, '--kind', kind, *more)).group()
        return ref

    def request(self, ref):
        return storage.load()['requests'][ref]


class Deadlines(unittest.TestCase):
    def test_calendar_month(self):
        d = dt.date
        self.assertEqual(clock.due(d(2026, 3, 5)), d(2026, 4, 6))       # 5 April 2026 is a Sunday
        self.assertEqual(clock.due(d(2026, 8, 31)), d(2026, 9, 30))     # there is no 31 September
        self.assertEqual(clock.due(d(2027, 1, 31)), d(2027, 3, 1))      # 28 February 2027 is a Sunday
        self.assertEqual(clock.due(d(2026, 12, 29)), d(2027, 1, 29))
        self.assertEqual(clock.due(d(2026, 12, 29), 3), d(2027, 3, 29))


class Data(Base):
    def test_every_country_has_an_authority(self):
        self.assertEqual(len(authorities.COUNTRIES), 31)
        self.assertEqual(len(authorities.LAENDER), 16)
        for entry in [*authorities.COUNTRIES.values(), *authorities.LAENDER.values()]:
            self.assertTrue(companies.web(entry['web']) and entry['checked'] and entry['source'])

    def test_every_contact_is_usable(self):
        for key, entry in companies.everything({'companies': {}}).items():
            if entry.get('email'):
                self.assertRegex(entry['email'], r'^[^@\s]+@[^@\s]+$', key)
            if entry.get('form'):
                self.assertTrue(companies.web(entry['form']), key)
        for key in json.loads((companies.DATA / 'majors.json').read_text(encoding='utf-8'))['companies']:
            self.assertTrue(companies.route(companies.everything({'companies': {}})[key]), key)

    def test_never_picks_a_partial_or_foreign_match(self):
        state = {'companies': {}}
        self.assertEqual(companies.pick(state, 'YouTube', 'ie')[0], 'google')
        self.assertEqual(companies.pick(state, 'amazon', 'gb')[0], 'amazon-gb')
        self.assertEqual(companies.pick(state, 'amazon', 'ie')[0], 'amazon-eu')
        for name in ('vodafone', 'spoti'):
            with self.assertRaises(Oops):
                companies.pick(state, name, 'ie')

    def test_own_entry_wins(self):
        self.start()
        self.run_cli('add', 'Spotify AB', '--email', 'dpo@spotify.example')
        state = storage.load()
        self.assertEqual(companies.route(companies.pick(state, 'Spotify AB', 'ie')[1]), 'dpo@spotify.example')


class Letters(Base):
    def test_breach_letter(self):
        body = self.request(self.start('Ireland', 'spotify', 'breach', '--notice-date', '2026-12-20', '--notice', 'Emails\nleaked'))['letters'][0]['body']
        for part in ('Article 15(1)(g)', '20 December 2026', '"Emails leaked"', 'C-154/21', 'Alex Example', 'European Economic Area'):
            self.assertIn(part, body)

    def test_uk_letters_use_uk_law(self):
        ref = self.start('UK')
        body = self.request(ref)['letters'][0]['body']
        self.assertIn('UK GDPR', body)
        self.assertNotIn('C-154/21', body)
        self.run_cli('sent', ref)
        for day in ('2027-02-10', '2027-02-20'):
            self.on(day)
            self.run_cli('chase')
            self.run_cli('sent', ref)
        self.assertIn('section 164A', self.request(ref)['letters'][-1]['body'])
        self.assertEqual(self.request(ref)['quiet_until'], '2027-03-22')

    def test_every_kind_and_answer_renders(self):
        for country in ('Ireland', 'UK'):
            for kind in templates.KINDS:
                ref = self.start(country, 'spotify', kind)
                self.run_cli('sent', ref)
                state = storage.load()
                for label in ('wants_id', 'wants_details', 'use_form', 'fee', 'refused', 'no_data', 'late_extension'):
                    self.assertNotIn('{', templates.answer(state['profile'], state['requests'][ref], label))
                self.run_cli('gaps', ref, next(iter(templates.ITEMS[kind])))
                self.run_cli('drop', ref)


class Ladder(Base):
    def test_silence_ends_in_a_complaint(self):
        ref = self.start()
        self.run_cli('sent', ref)
        self.assertEqual(self.request(ref)['due'], '2027-02-04')
        self.on('2027-02-05')
        self.assertIn('Nothing is overdue', self.run_cli('chase'))
        self.run_cli('complaint', ref, code=1)
        self.on('2027-02-08')
        self.assertIn('reminder due', self.run_cli('chase'))
        self.run_cli('chase')  # again: still one reminder
        self.assertEqual([l['label'] for l in self.request(ref)['letters']], ['request', 'reminder'])
        self.run_cli('sent', ref)
        self.on('2027-02-15')
        self.assertIn('Nothing is overdue', self.run_cli('chase'))
        self.on('2027-02-16')
        self.run_cli('chase')
        self.on('2027-02-18')  # sent later than written: it is dated again
        self.run_cli('page')
        self.assertIn('4 March 2027', self.request(ref)['letters'][-1]['body'])
        self.run_cli('sent', ref)
        self.run_cli('complaint', ref, code=1)
        self.on('2027-03-05')
        self.assertIn('complaint ' + ref, self.run_cli('chase'))
        self.run_cli('complaint', ref)
        text = (storage.outbox() / ('complaint-' + ref + '.txt')).read_text(encoding='utf-8')
        for part in ('Data Protection Commission', 'Article 77', '29 days late', 'ENCLOSURE 3'):
            self.assertIn(part, text)
        self.run_cli('filed', ref, '--case', 'C-1')
        self.on('2027-06-20')
        self.assertIn('ask the authority', self.run_cli('chase'))

    def test_extension_counts_only_in_time(self):
        ref = self.start()
        self.run_cli('sent', ref)
        self.on('2027-01-20')
        self.run_cli('reply', ref, '--kind', 'extension')
        self.assertEqual(self.request(ref)['due'], '2027-04-05')  # 4 April 2027 is a Sunday
        self.run_cli('reply', ref, '--kind', 'extension')
        self.assertEqual(self.request(ref)['due'], '2027-04-05')
        other = self.start('Ireland', 'criteo')
        self.run_cli('sent', other, '--date', '2027-01-04')
        self.on('2027-02-05')
        self.run_cli('reply', other, '--kind', 'extension')
        self.assertEqual(self.request(other)['due'], '2027-02-04')
        self.assertIn('valid only if', self.request(other)['letters'][-1]['body'])

    def test_second_refusal_goes_to_the_last_letter(self):
        ref = self.start()
        self.run_cli('sent', ref)
        self.run_cli('reply', ref, '--kind', 'refused')
        self.run_cli('sent', ref)
        self.run_cli('reply', ref, '--kind', 'refused')
        self.assertEqual(self.request(ref)['letters'][-1]['label'], 'final')
        self.assertIn('declined to act', self.request(ref)['letters'][-1]['body'])

    def test_partial_answer(self):
        ref = self.start()
        self.run_cli('sent', ref)
        self.run_cli('reply', ref, '--kind', 'answered')
        self.on('2027-03-01')
        self.assertIn('"gaps"', self.run_cli('chase'))  # an answered request is not chased as silent
        self.run_cli('gaps', ref, 'nonsense', code=1)
        self.run_cli('gaps', ref, 'source')
        self.assertIn('Article 15(1)(g)', self.request(ref)['letters'][-1]['body'])
        self.run_cli('done', ref)
        self.assertIn('No open requests', self.run_cli('list'))

    def test_resume_bounce_and_repeat(self):
        ref = self.start()
        self.run_cli('sent', ref)
        self.run_cli('reply', ref, '--kind', 'wants_id')
        self.on('2027-01-11')
        self.run_cli('resume', ref)
        self.assertEqual(self.request(ref)['due'], '2027-02-11')
        self.run_cli('reply', ref, '--kind', 'bounced')
        self.run_cli('readdress', ref, 'dpo@spotify.example')
        self.assertIsNone(self.request(ref)['due'])
        self.run_cli('ask', 'spotify', code=1)
        self.run_cli('sent', ref)
        self.run_cli('done', ref)
        self.run_cli('ask', 'spotify', code=1)
        self.run_cli('ask', 'spotify', '--again')

    def test_future_dates_are_refused(self):
        ref = self.start()
        self.run_cli('sent', ref, '--date', '2027-01-05', code=1)
        self.assertIsNone(self.request(ref)['sent'])

    def test_damaged_records_are_not_a_fresh_start(self):
        self.start()
        (storage.home() / 'state.json').write_text('{"prof', encoding='utf-8')
        self.assertIn('cannot be read', self.run_cli('list', code=1))
        self.assertEqual((storage.home() / 'state.json').read_text(encoding='utf-8'), '{"prof')


class Mail(Base):
    def test_send_records_each_email_and_keeps_failures(self):
        good = self.start()
        self.run_cli('ask', 'criteo')
        bad = next(r for r in storage.load()['requests'] if r != good)
        import smtplib

        class Fake:
            notes = []
            def __init__(self, *a, **k): pass
            def __enter__(self): return self
            def __exit__(self, *a): pass
            def login(self, *a): pass
            def send_message(self, note):
                if 'criteo' in note['To']:
                    raise smtplib.SMTPRecipientsRefused({})
                self.notes.append(note)
        env = {'GDPR_CHASER_SMTP_HOST': 'mail.example.com', 'GDPR_CHASER_MAIL_PASSWORD': 'x'}
        with mock.patch.dict(os.environ, env), mock.patch('smtplib.SMTP_SSL', Fake):
            self.assertIn('Nothing was sent', self.run_cli('send'))  # not confirmed
            self.assertEqual(Fake.notes, [])
            self.run_cli('send', '--yes')
        self.assertEqual(len(Fake.notes), 1)
        self.assertEqual(self.request(good)['state'], 'open')
        self.assertEqual(self.request(bad)['state'], 'draft')
        self.assertNotIn('"x"', (storage.home() / 'state.json').read_text(encoding='utf-8'))

    def test_inbox_is_read_only_and_changes_nothing(self):
        ref = self.start()
        self.run_cli('sent', ref)
        raw = ('From: Privacy <privacy@spotify.com>\r\nTo: alex@example.com\r\nSubject: Re\r\nMessage-ID: <1@x>\r\nDate: Tue, 05 Jan 2027 10:00:00 +0000\r\n\r\n'
               'Please send a copy of your passport. ' + ref).encode()

        class Box:
            readonly = None
            def __init__(self, *a, **k): pass
            def __enter__(self): return self
            def __exit__(self, *a): pass
            def login(self, *a): pass
            def select(self, folder, readonly=False): Box.readonly = readonly; return 'OK', []
            def search(self, *a): return 'OK', [b'1']
            def fetch(self, n, what): assert 'PEEK' in what; return 'OK', [(b'', raw), b')']
        with mock.patch.dict(os.environ, {'GDPR_CHASER_IMAP_HOST': 'h', 'GDPR_CHASER_MAIL_PASSWORD': 'x'}), mock.patch('imaplib.IMAP4_SSL', Box):
            out = self.run_cli('inbox')
            self.assertIn('--kind wants_id --date 2027-01-05', out)
            self.assertNotIn('NOT the address', out)
            self.assertIn('0 new', self.run_cli('inbox'))
        self.assertTrue(Box.readonly)
        self.assertEqual(len(self.request(ref)['letters']), 1)

    def test_page_escapes(self):
        self.start('Ireland', 'spotify', 'breach', '--notice', '<script>alert(1)</script>')
        page = (storage.outbox() / 'send.html').read_text(encoding='utf-8')
        self.assertNotIn('<script>alert', page)
        self.assertIn('mailto:privacy@spotify.com?subject=', page)


class FromAnEmail(Base):
    """The path in AGENTS.md: a notice, a draft for another mail program, the clock, a reply."""
    def test_shell(self):
        ref = self.start('Ireland', 'Spotify', 'breach', '--notice-date', '2026-12-20', '--question', 'First?', '--question', 'Second?',
                         '--told', 'affected', 'measures')
        out = json.loads(self.run_cli('show', ref, '--json'))
        self.assertEqual((out['next'], out['waiting']['to']), ('send', 'privacy@spotify.com'))
        self.assertIn(ref, out['waiting']['subject'])
        body = out['waiting']['body']
        self.assertIn('1. First?\n2. Second?', body)
        self.assertIn('no need to repeat', body)
        self.assertNotIn('yes or no (Articles', body)
        self.assertNotIn('Article 34(3)', body)
        self.assertIn('already have an open request', self.run_cli('ask', 'spotify', code=1))
        self.run_cli('sent', ref)
        self.assertIsNone(json.loads(self.run_cli('show', ref, '--json'))['waiting'])
        self.assertEqual(json.loads(self.run_cli('list', '--json'))[0]['due'], '2027-02-04')

    def test_mcp(self):
        self.run_cli('setup', '--name', 'A B', '--email', 'a@example.com', '--country', 'Ireland', '--other', '')
        text, failed = mcp_server.call('gdpr_ask', {'company': 'discord', 'kind': 'breach', 'told': ['affected'], 'questions': ['Which?']})
        self.assertFalse(failed, text)
        ref = re.search(r'gdpr-[0-9a-f]{8}', text).group()
        self.assertEqual(json.loads(mcp_server.call('gdpr_draft', {'ref': ref})[0])['waiting']['to'], 'privacy@discord.com')
        for name, given in (('gdpr_record_sent', {}), ('gdpr_record_reply', {'kind': 'wants_id'}), ('gdpr_resume', {}), ('gdpr_done', {})):
            text, failed = mcp_server.call(name, dict(given, ref=ref))
            self.assertFalse(failed, name + text)

    def test_gmail_raw_and_questions_file(self):
        import base64
        file = storage.home() / 'q.txt'
        file.write_text('Was $(id) `x` taken?\n\nWhen?\n', encoding='utf-8')
        ref = self.start('Ireland', 'strava', 'breach', '--questions-file', str(file))
        note = base64.urlsafe_b64decode(self.run_cli('show', ref, '--raw')).decode()
        self.assertIn('To: dpo@strava.com', note)
        self.assertIn(ref, note)
        self.assertIn('1. Was $(id) `x` taken?', self.request(ref)['letters'][0]['body'])
        self.run_cli('sent', ref)
        self.run_cli('show', ref, '--raw', code=1)

    def test_reader_that_stops_early_keeps_the_record(self):
        self.start('Ireland', 'strava')
        script = Path(__file__).resolve().parent.parent / 'gdpr_chaser.py'
        ours, theirs = os.pipe()
        os.close(ours)
        done = subprocess.run([sys.executable, str(script), 'ask', 'spotify', '--kind', 'access'], stdout=theirs, stderr=subprocess.PIPE)
        os.close(theirs)
        self.assertEqual((done.returncode, done.stderr), (0, b''))
        self.assertEqual(len(storage.load()['requests']), 2)

    def test_not_notified_asks_why(self):
        body = self.request(self.start('Ireland', 'spotify', 'breach', '--not-notified'))['letters'][0]['body']
        self.assertIn('Article 34(3)', body)
        self.run_cli('ask', 'criteo', '--not-notified', '--told', 'affected', code=1)


class LostNotice(Base):
    def test_claims_nothing(self):
        body = self.request(self.start('Ireland', 'strava', 'breach', '--notice-lost'))['letters'][0]['body']
        self.assertIn('I cannot find a notice from you', body)
        self.assertNotIn('You told me', body)
        self.assertNotIn('but not from you', body)
        self.run_cli('ask', 'criteo', '--notice-lost', '--told', 'affected', code=1)


class Replies(unittest.TestCase):
    def test_guesses(self):
        for text, kind in {
            'We have received your request and will respond within one month.': 'acknowledged',
            'Due to complexity we are extending the deadline by two further months.': 'extension',
            'Please provide a copy of your passport so we can proceed.': 'wants_id',
            'We do not hold any personal data about you.': 'no_data',
            'Please submit your request via our privacy portal.': 'use_form',
            'We are unable to comply with your request.': 'refused',
            'An administrative fee of EUR 20 applies.': 'fee',
            'Please find attached a copy of your data.': 'answered',
            'Hello there.': '',
        }.items():
            self.assertEqual(replies.guess(text), kind, text)

    def test_the_quoted_letter_is_not_read(self):
        self.assertEqual(replies.guess('We have received your email.\n\nOn 4 Jan 2027, Alex Example wrote:\nmanifestly unfounded'), 'acknowledged')


class Assistant(Base):
    def test_mcp(self):
        listed = mcp_server.handle({'id': 1, 'method': 'tools/list'})['result']['tools']
        self.assertFalse([t for t in listed if 'send' in t['name'].split('_')])
        text, failed = mcp_server.call('gdpr_setup', {'name': 'Alex Example', 'email': 'alex@example.com', 'country': 'France'})
        self.assertFalse(failed, text)
        self.assertIn('CNIL', text)
        self.assertTrue(mcp_server.call('gdpr_ask', {'company': '--again', 'kind': 'access'})[1])
        self.assertFalse(mcp_server.call('gdpr_ask', {'company': 'spotify', 'kind': 'access'})[1])
        self.assertIsNone(mcp_server.handle({'method': 'notifications/initialized'}))

    def test_brokers_only_draft_when_told(self):
        self.run_cli('setup', '--name', 'A B', '--email', 'a@example.com', '--country', 'UK', '--other', '')
        self.run_cli('brokers')
        self.assertEqual(storage.load()['requests'], {})
        self.run_cli('brokers', '--write')
        self.assertEqual(len(storage.load()['requests']), 10)


class Dashboard(Base):
    def data(self):
        return dashboard.snapshot(storage.load(), clock.today())

    def test_only_work_that_happened_counts(self):
        ref = self.start()
        self.assertEqual((self.data()['jobs']['hours'], self.data()['jobs']['hours_coming'], self.data()['jobs']['display']), (0, 0, '0'))  # a draft
        self.run_cli('sent', ref)
        self.assertEqual((self.data()['jobs']['hours'], self.data()['jobs']['hours_coming']), (1, 8))
        self.run_cli('reply', ref, '--kind', 'acknowledged')  # often automatic
        self.assertEqual(self.data()['jobs']['hours'], 1)
        self.run_cli('reply', ref, '--kind', 'answered')
        jobs = self.data()['jobs']
        self.assertEqual((jobs['hours'], jobs['hours_coming'], jobs['people_for_one'], jobs['survey']['hours']), (9, 0, 192, 66))
        self.on('2028-02-01')
        self.assertEqual(self.data()['jobs']['hours'], 0)  # only the last 12 months keep a job filled

    def test_a_bounced_letter_is_no_work(self):
        ref = self.start()
        self.run_cli('sent', ref)
        self.run_cli('reply', ref, '--kind', 'bounced')
        self.assertEqual((self.data()['jobs']['hours'], self.data()['jobs']['hours_coming']), (0, 0))

    def test_status(self):
        ref = self.start()
        self.assertEqual(self.data()['requests'][0]['status'], 'you')
        self.run_cli('sent', ref)
        self.assertEqual((self.data()['requests'][0]['status'], self.data()['requests'][0]['days_left']), ('waiting', 31))
        self.on('2027-02-10')
        self.assertEqual((self.data()['requests'][0]['status'], self.data()['counts']['late'], self.data()['counts']['needs_you']), ('late', 1, 1))

    def at(self):
        data = self.data()
        self.assertEqual(sum(s['total'] for s in data['stages']), len([r for r in data['requests'] if r['state'] != 'dropped']))
        for s in data['stages']:
            self.assertEqual(s['total'], s['waiting'] + s['you'] + s['late'] + s['closed'])
        return data['requests'][0]['stage'], data['requests'][0]['status']

    def test_stages(self):
        ref = self.start()
        self.assertEqual(self.at(), ('to_send', 'you'))
        self.run_cli('sent', ref)
        self.assertEqual(self.at(), ('asked', 'waiting'))
        due = self.data()['requests'][0]['due']
        self.run_cli('reply', ref, '--kind', 'acknowledged')  # progress to show, but not an answer
        self.assertEqual(self.at(), ('receipt', 'waiting'))
        self.assertEqual(self.data()['requests'][0]['due'], due)
        self.run_cli('reply', ref, '--kind', 'wants_id')
        self.assertEqual(self.at(), ('talking', 'you'))
        self.run_cli('drop-letter', ref)
        self.on('2027-02-10')
        self.run_cli('chase')
        self.run_cli('sent', ref)
        self.assertEqual(self.at(), ('chased', 'late'))
        self.run_cli('reply', ref, '--kind', 'answered')
        self.assertEqual(self.at(), ('answered', 'you'))
        self.run_cli('done', ref)
        self.assertEqual(self.at(), ('closed', 'closed'))

    def test_the_agent_scene_counts_only_what_is_on_record(self):
        ref = self.start()
        tasks = lambda: {t['id']: (t['count'], t['note']) for t in self.data()['agent']}
        self.assertEqual(tasks(), {'write': (1, '1 waits for your yes'), 'send': (0, 'None yet'), 'watch': (0, 'None running'), 'reply': (0, 'None yet'),
                                   'chase': (0, 'None yet'), 'complain': (0, 'None yet')})
        self.run_cli('sent', ref)
        self.run_cli('reply', ref, '--kind', 'acknowledged')
        now = tasks()
        self.assertEqual([now[k][0] for k in now], [1, 1, 1, 1, 0, 0])
        self.assertRegex(now['watch'][1], r'^Next: .+, 31 days$')
        self.on('2027-02-10')
        self.run_cli('chase')
        self.assertEqual((tasks()['write'], tasks()['watch']), ((2, '1 waits for your yes'), (0, 'None running')))
        self.run_cli('sent', ref)
        self.assertRegex(tasks()['chase'][1], r'^Last: .+, 10 Feb$')
        self.run_cli('filed', ref)
        self.assertEqual([tasks()[k][0] for k in now], [2, 2, 0, 1, 1, 1])
        self.assertNotIn('alex', json.dumps(self.data()['agent']).lower())

    def test_a_bounced_or_dropped_request_is_not_the_company_being_slow(self):
        ref = self.start()
        self.run_cli('sent', ref)
        self.run_cli('reply', ref, '--kind', 'bounced')
        self.on('2027-06-01')
        self.assertEqual((self.at(), self.data()['speed']['laggards']), (('to_send', 'you'), []))
        self.run_cli('drop', ref)
        self.assertEqual(sum(s['total'] for s in self.data()['stages']), 0)

    def test_the_page_says_when_the_tool_last_ran(self):
        self.assertIsNone(dashboard.snapshot(storage.load(), clock.today())['last_run'])
        self.start()
        os.utime(storage.home() / 'state.json', (1000000000, 1000000000))
        self.assertEqual(dashboard.snapshot(storage.load(), clock.today())['last_run'], '2001-09-09T01:46:40+00:00')

    def test_both_pages_draw_the_same_scene_and_route(self):
        root = Path(__file__).resolve().parent.parent
        pages_ = [(root / f).read_text(encoding='utf-8') for f in ('desktop/plugin.js', 'src/gdpr_chaser/data/dashboard.html')]
        for start, end in (('/* route */', '/* end route */'), ('// The scene:', "// end of the route's logic")):
            one, two = [t[t.index(start):t.index(end)] for t in pages_]
            self.assertEqual(one, two)

    def test_questions_are_numbered_once(self):
        typed = ['1. 1. What was taken?', '2) When?', '- Who was told?', '(4) Any misuse?', '3.5 million users were hit. Was I?', '23 December: when was it found?', '5.']
        ref = self.start('Ireland', 'spotify', 'breach', *[w for q in typed for w in ('--question', q)])
        body = storage.load()['requests'][ref]['letters'][0]['body']
        self.assertIn('know:\n1. What was taken?\n2. When?\n3. Who was told?\n4. Any misuse?\n5. 3.5 million users were hit. Was I?\n6. 23 December: when was it found?\n\n', body)
        # a draft saved before this was fixed comes out right after a reset
        state = storage.load()
        state['requests'][ref]['questions'] = ['1. What was taken?']
        storage.save(state)
        said = self.run_cli('reset', '--yes')
        self.addCleanup(shutil.rmtree, Path(re.search(r'Backup: (.+)', said).group(1)).parent)
        self.assertIn('know:\n1. What was taken?\n\n', next(iter(storage.load()['requests'].values()))['letters'][0]['body'])

    def test_reset_drafts_again_and_never_loses_a_deadline(self):
        ref = self.start('Ireland', 'spotify', 'breach', '--notice-date', '2027-01-02', '--told', 'affected', '--question', 'Was my key taken?')
        self.run_cli('drop', re.search(r'gdpr-[0-9a-f]{8}', self.run_cli('ask', 'google', '--kind', 'access')).group())
        self.run_cli('reset', code=1)
        self.assertIn(ref, storage.load()['requests'])
        said = self.run_cli('reset', '--yes')
        saved = Path(re.search(r'Backup: (.+)', said).group(1))
        self.addCleanup(shutil.rmtree, saved.parent)
        self.assertEqual(len(json.loads((saved / 'state.json').read_text(encoding='utf-8'))['requests']), 2)
        state = storage.load()
        (new, made), = state['requests'].items()
        self.assertNotEqual(new, ref)
        self.assertEqual((made['company'], made['notice_date'], made['told'], made['questions'], made['sent']), ('spotify', '2027-01-02', ['affected'], ['Was my key taken?'], None))
        self.assertEqual(state['profile']['name'], 'Alex Example')
        self.run_cli('sent', new)
        self.assertIn(new, self.run_cli('reset', '--yes', code=1))
        self.assertIn(new, storage.load()['requests'])

    def test_slow_and_quick(self):
        slow, quick = self.start(), re.search(r'gdpr-[0-9a-f]{8}', self.run_cli('ask', 'google', '--kind', 'access')).group()
        self.run_cli('sent', slow)
        self.run_cli('sent', quick)
        self.assertEqual((self.data()['speed']['laggards'], self.data()['speed']['quickest']), ([], []))  # still in time: neither slow nor quick
        self.run_cli('reply', quick, '--kind', 'answered', '--date', '2027-01-04')
        self.on('2027-02-10')
        self.run_cli('done', quick)
        s = self.data()['speed']
        self.assertEqual([(r['ref'], r['days'], r['late'], r['answered']) for r in s['laggards']], [(slow, 37, 6, False)])
        self.assertEqual([(r['ref'], r['days'], r['late']) for r in s['quickest']], [(quick, 0, 0)])
        self.assertEqual((s['answers'], s['answer_days'], s['closes'], s['close_days']), (1, 0, 1, 37))
        self.run_cli('reply', slow, '--kind', 'answered')  # a late answer stays with the slow ones, and its clock stops
        self.on('2027-03-10')
        self.assertEqual([(r['days'], r['late'], r['note']) for r in self.data()['speed']['laggards']], [(37, 6, 'answered')])
        self.assertIn('Furthest past the deadline', dashboard.text(self.data()))

    def test_page_is_safe_private_and_current(self):
        self.run_cli('add', '</script><b>Bad', '--email', 'x@example.org')
        ref = self.start('Ireland', '</script><b>Bad')
        self.run_cli('dashboard')
        text = pages.dashboard_file().read_text(encoding='utf-8')
        self.assertNotIn('</script><b>', text)
        self.assertNotIn('Alex Example', text)
        self.assertNotIn('alex@example.com', text)
        self.assertNotIn('http', text.split('id="data"')[0])  # nothing is loaded from the network
        self.run_cli('sent', ref)  # an existing page follows every change
        shown = json.loads(re.search(r'id="data">(.*?)</script>', pages.dashboard_file().read_text(encoding='utf-8')).group(1))
        self.assertEqual(shown['requests'][0]['sent'], '2027-01-04')

    def test_view_for_assistants(self):
        self.run_cli('sent', self.start())
        ask = lambda method, **params: mcp_server.handle({'id': 1, 'method': method, 'params': params})
        uri = next(t for t in ask('tools/list')['result']['tools'] if t['name'] == 'gdpr_dashboard')['_meta']['ui']['resourceUri']
        view = ask('resources/read', uri=uri)['result']['contents'][0]
        self.assertEqual(view['mimeType'], 'text/html;profile=mcp-app')
        self.assertIn('id="data">null<', view['text'])
        self.assertIn('error', ask('resources/read', uri='file:///etc/passwd'))
        answer = ask('tools/call', name='gdpr_dashboard')['result']
        self.assertEqual(answer['structuredContent']['counts']['total'], 1)
        self.assertIn('Human jobs', answer['content'][0]['text'])


class Agents(Base):
    """Every test uses an invented home folder and stand-in agent commands."""

    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.top = Path(folder.name).resolve()
        for patch in [mock.patch.dict(os.environ, {'HERMES_HOME': str(self.top / 'hermes'), 'CLAUDE_CONFIG_DIR': str(self.top / 'claude')}),
                      mock.patch.object(agents.shutil, 'which', lambda name: '/bin/' + name),
                      mock.patch.object(agents.subprocess, 'run', side_effect=self.called)]:
            patch.start()
            self.addCleanup(patch.stop)
        self.calls, self.code = [], 0
        self.plugin = self.top / 'hermes' / 'plugins' / 'gdpr-chaser'
        self.skill = self.top / 'claude' / 'skills' / 'gdpr-chaser'

    def called(self, words):
        self.calls.append(words)
        return mock.Mock(returncode=self.code)

    def project(self, name):
        root = self.top / name
        shutil.copytree(agents.ROOT / 'skills', root / 'skills')
        (root / 'gdpr_chaser.py').write_text('')
        patch = mock.patch.object(agents, 'ROOT', root)
        patch.start()
        self.addCleanup(patch.stop)
        return root

    def test_without_a_yes_it_only_shows_the_steps(self):
        for name in ('hermes', 'claude', 'openclaw'):
            text = self.run_cli('setup-agent', '--for', name)
            self.assertIn('Nothing was changed', text)
            self.assertNotIn('Every step worked', text)
        self.assertEqual((self.calls, list(self.top.iterdir())), ([], []))
        self.run_cli('setup-agent', code=1)

    def test_hermes_links_the_real_folder_from_anywhere(self):
        before = os.getcwd()
        self.addCleanup(os.chdir, before)
        os.chdir(self.top)
        self.plugin.parent.mkdir(parents=True)
        self.plugin.symlink_to(self.top / 'gone')  # a broken link is repaired
        self.assertIn('Every step worked', self.run_cli('setup-agent', '--for', 'hermes', '--yes'))
        self.assertEqual(self.plugin.resolve(), agents.ROOT)
        self.assertEqual([p.name for p in self.plugin.parent.iterdir()], ['gdpr-chaser'])
        self.assertEqual(self.calls[-1][1:], ['config', 'set', 'skills.config.gdpr_chaser.path', str(agents.ROOT)])

    def test_a_real_plugin_folder_is_never_replaced(self):
        self.plugin.mkdir(parents=True)
        (self.plugin / 'mine').write_text('x')
        self.run_cli('setup-agent', '--for', 'hermes', '--yes', code=1)
        self.assertEqual(((self.plugin / 'mine').read_text(), self.calls), ('x', []))

    def test_a_failed_step_is_reported_and_stops_the_rest(self):
        self.code = 3
        text = self.run_cli('setup-agent', '--for', 'openclaw', '--yes', code=1)
        self.assertIn('Setup is not finished', text)
        self.assertNotIn('Every step worked', text)
        self.assertEqual(len(self.calls), 1)

    def test_a_missing_agent_changes_nothing(self):
        with mock.patch.object(agents.shutil, 'which', lambda name: None):
            self.assertIn('Nothing was changed', self.run_cli('setup-agent', '--for', 'hermes', '--yes', code=1))
        self.assertFalse(self.plugin.is_symlink())

    def test_openclaw_gets_a_path_with_a_space_in_one_piece(self):
        root = self.project('my folder')
        self.run_cli('setup-agent', '--for', 'openclaw', '--yes')
        self.assertIn(str(root / 'gdpr_chaser.py'), self.calls[0])

    def test_claude_skill_is_copied_and_the_old_one_kept(self):
        self.run_cli('setup-agent', '--for', 'claude', '--yes')
        self.assertTrue(agents.same(agents.ROOT / 'skills' / 'gdpr-chaser', self.skill))
        self.assertIn('Already set up', self.run_cli('setup-agent', '--for', 'claude', '--yes'))
        (self.skill / 'SKILL.md').write_text('my changes')
        self.run_cli('setup-agent', '--for', 'claude', '--yes')
        self.assertTrue(agents.same(agents.ROOT / 'skills' / 'gdpr-chaser', self.skill))
        self.assertEqual([p.read_text() for p in (self.top / 'claude').glob('gdpr-chaser-skill-*/old/SKILL.md')], ['my changes'])

    def test_a_failed_copy_leaves_the_old_skill(self):
        self.skill.mkdir(parents=True)
        (self.skill / 'SKILL.md').write_text('works')
        with mock.patch.object(agents.shutil, 'copytree', side_effect=OSError('disk full')):
            self.run_cli('setup-agent', '--for', 'claude', '--yes', code=1)
        self.assertEqual((self.skill / 'SKILL.md').read_text(), 'works')

    def test_status_only_looks(self):
        home = self.top / 'records'
        with mock.patch.dict(os.environ, {'GDPR_CHASER_HOME': str(home)}):
            self.assertIn('TO DO', self.run_cli('status'))
            self.assertFalse(home.exists())
            self.start()
            file = home / 'state.json'
            os.utime(file, (1, 1))
            text = self.run_cli('status')
            self.assertNotIn('TO DO', text)
            self.assertIn('1 not sent yet, 0 open', text)
            self.assertEqual(file.stat().st_mtime, 1)  # a check is not a run of the agent


if __name__ == '__main__':
    unittest.main()
