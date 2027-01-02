"""The command line: every command, its options, and what it prints."""
from __future__ import annotations

import argparse
import base64
import contextlib
import io
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Iterator, Sequence

from . import APP, SLUG, VERSION, authorities, clock, companies, dashboard, errors, mail, pages, person, replies, storage, templates, tracker
from .errors import Oops

WARNING = 'Each letter gives the company your name and email address. Write only to companies you have a reason to ask.'
BATCH = 10


def ask(question: str, default: str = '') -> str:
    if not sys.stdin.isatty():
        return default
    return input(question + (' [' + default + ']' if default else '') + ': ').strip() or default


def yes(question: str) -> bool:
    return sys.stdin.isatty() and input(question + ' (y/N): ').strip().lower() in ('y', 'yes')


def day_of(args: Any) -> Any:
    day = clock.parse(args.date) if getattr(args, 'date', '') else clock.today()
    if day > clock.today():
        raise Oops('That date is in the future.')
    return day


def ready(state: dict) -> None:
    path, count = pages.send_page(state)
    if count:
        print('\n' + str(count) + (' letter is' if count == 1 else ' letters are') + ' ready. Read and send from this page: ' + path.as_uri()
              + '\nThen run "sent REF" (or "sent all"). Or let the tool send the emails: "send".')


def do_status(state: dict, args: Any) -> None:
    """Health check: report what is working and what needs attention."""
    import platform
    import sys as sys_module
    
    checks = []
    
    # Python version
    py_version = f"{sys_module.version_info.major}.{sys_module.version_info.minor}.{sys_module.version_info.micro}"
    py_ok = sys_module.version_info >= (3, 9)
    checks.append(("Python version", py_version, py_ok, "3.9 or newer required" if not py_ok else ""))
    
    # Data folder
    home = storage.home()
    home_exists = home.exists()
    checks.append(("Data folder", str(home), home_exists, "Missing (run 'setup' first)" if not home_exists else ""))
    
    # Profile
    profile = state.get('profile')
    profile_ok = bool(profile)
    checks.append(("Your details", profile.get('name', '') if profile else 'Not set', profile_ok, "Run 'setup'" if not profile_ok else ""))
    
    # Requests
    requests = state.get('requests', {})
    checks.append(("Requests", str(len(requests)), True, ""))
    
    # Email capability
    email_ok = profile and (profile.get('email') or 'Not set') != 'Not set'
    checks.append(("Email for replies", profile.get('email') if profile else "Not set", email_ok, "Set in 'setup'" if not email_ok else ""))
    
    # Print results
    print(f"\n{APP} Status\n")
    for name, value, ok, fix in checks:
        status = "✓" if ok else "✗"
        print(f"  {status}  {name.ljust(20)} {str(value)[:40]}")
        if fix:
            print(f"      {fix}")
    
    print(f"\nPlatform: {platform.system()} {platform.release()}")
    print(f"Data stored in: {home}")
    
    if not profile_ok or not email_ok:
        print(f"\nTo get started: python3 {SLUG}.py setup")


def do_setup_agent(state: dict, args: Any) -> None:
    """Interactive wizard to set up gdpr-chaser for an agent platform."""
    import subprocess
    import shutil
    
    platform_choice = args.for_platform.lower() if args.for_platform else None
    
    if not platform_choice:
        print(f"\n{APP} Agent Setup Wizard\n")
        print("Which agent platform are you using?")
        print("  1  OpenClaw")
        print("  2  Hermes")
        print("  3  Claude Code")
        print("  4  Manual setup")
        choice = input("\nEnter 1-4: ").strip()
        platform_map = {'1': 'openclaw', '2': 'hermes', '3': 'claude', '4': 'manual'}
        platform_choice = platform_map.get(choice, '')
    
    if not platform_choice or platform_choice not in ('openclaw', 'hermes', 'claude', 'manual'):
        raise Oops('Invalid platform. Use: --for openclaw|hermes|claude|manual')
    
    # Check Python version first
    import sys as sys_module
    if sys_module.version_info < (3, 9):
        raise Oops(f'Python 3.9+ required, you have {sys_module.version_info.major}.{sys_module.version_info.minor}')
    
    gdpr_path = Path.cwd() if Path('gdpr_chaser.py').exists() or Path('src/gdpr_chaser').exists() else Path.home() / 'gdpr-chaser'
    
    print(f"\nSetting up for {platform_choice.upper()}...\n")
    
    if platform_choice == 'openclaw':
        print("Step 1: Ensure OpenClaw is installed and accessible.")
        print(f"  gdpr-chaser path: {gdpr_path}\n")
        
        # Check if openclaw CLI exists
        if shutil.which('openclaw'):
            print("  ✓ openclaw CLI found\n")
            print("Step 2: Add MCP server.")
            script = f"openclaw mcp add gdpr-chaser --command python3 --arg {gdpr_path}/gdpr_chaser.py --arg mcp"
            print(f"  {script}\n")
            
            if yes("Run this command now?"):
                try:
                    subprocess.run(script.split(), check=True)
                    print("  ✓ MCP server added\n")
                except subprocess.CalledProcessError as e:
                    print(f"  ✗ Command failed: {e}\n")
                    print("  Run it manually:\n  " + script)
            
            print("Step 3: Enable MCP apps.")
            script = "openclaw config set mcp.apps.enabled true --strict-json"
            print(f"  {script}\n")
            
            if yes("Run this command now?"):
                try:
                    subprocess.run(script.split(), check=True)
                    print("  ✓ MCP apps enabled\n")
                except subprocess.CalledProcessError as e:
                    print(f"  ✗ Command failed: {e}\n")
                    print("  Run it manually:\n  " + script)
            
            print("Step 4: Restart OpenClaw gateway.")
            print("  Restart from Settings → Gateway, or use: openclaw gateway restart\n")
            print("Done! You can now ask OpenClaw to show your GDPR dashboard.\n")
        else:
            print("  ✗ openclaw CLI not found. Install OpenClaw first.\n")
            print("  After install, run this again.")
    
    elif platform_choice == 'hermes':
        print(f"Step 1: Link gdpr-chaser as a Hermes plugin.")
        link_target = Path.home() / '.hermes' / 'plugins' / 'gdpr-chaser'
        print(f"  mkdir -p ~/.hermes/plugins")
        print(f"  ln -s {gdpr_path} {link_target}\n")
        
        if yes("Create this symlink now?"):
            try:
                Path.home().joinpath('.hermes/plugins').mkdir(parents=True, exist_ok=True)
                if link_target.exists():
                    link_target.unlink()
                link_target.symlink_to(gdpr_path)
                print("  ✓ Plugin linked\n")
            except OSError as e:
                print(f"  ✗ Failed: {e}\n")
        
        print("Step 2: Enable in Hermes.")
        print("  hermes plugins enable gdpr-chaser")
        print("  hermes config set skills.config.gdpr_chaser.path \"" + str(gdpr_path) + "\"\n")
        
        print("Step 3: Restart Hermes.")
        print("  hermes gateway restart\n")
        print("Done! The GDPR Chaser page will appear in Hermes sidebar.\n")
    
    elif platform_choice == 'claude':
        skill_target = Path.home() / '.claude' / 'skills' / 'gdpr-chaser'
        skill_src = gdpr_path / 'skills' / 'gdpr-chaser'
        
        print(f"Step 1: Copy the skill to your Claude skills folder.")
        print(f"  mkdir -p ~/.claude/skills")
        print(f"  cp -R {skill_src} {skill_target}\n")
        
        if yes("Copy the skill now?"):
            try:
                Path.home().joinpath('.claude/skills').mkdir(parents=True, exist_ok=True)
                import shutil as sh
                if skill_target.exists():
                    sh.rmtree(skill_target)
                sh.copytree(skill_src, skill_target)
                print("  ✓ Skill copied\n")
            except OSError as e:
                print(f"  ✗ Failed: {e}\n")
        
        print("Step 2: Start Claude in the gdpr-chaser folder.")
        print(f"  cd {gdpr_path}")
        print(f"  claude\n")
        print("Step 3: Ask Claude: 'Check my email for data breaches' or 'Show my GDPR dashboard'\n")
    
    else:  # manual
        print(f"Manual Setup Instructions\n")
        print(f"Your agent can run gdpr-chaser via:")
        print(f"  python3 {gdpr_path}/gdpr_chaser.py <command> <args>\n")
        print(f"Available commands: setup, ask, list, chase, dashboard")
        print(f"See AGENTS.md for detailed instructions for your platform.\n")


def do_setup(state: dict, args: Any) -> None:
    old = state['profile'] or {}
    name = args.name or ask('Your full name', old.get('name', ''))
    address = args.email or ask('Your email (replies come here)', old.get('email', ''))
    country = args.country or ask('Country you live in', authorities.COUNTRIES[old['country']]['country'] if old else '')
    others = args.other if args.other is not None else ask('Other emails companies may know you by, separated by commas', ', '.join(old.get('other_emails', [])))
    land = args.land or old.get('land', '')
    if not country:
        raise Oops('Say where you live: --country Ireland')
    if authorities.code(country) == 'de' and not land:
        land = ask('Your Land, for example Bayern (it decides which authority covers most companies)')
    state['profile'] = person.build(name, address, country, others, land)
    for request in state['requests'].values():  # a first letter that has not gone is written again with the new details
        if request['state'] == 'draft':
            request['law'] = person.law(state['profile'])
            tracker.queue(request, 'request', 'Request', templates.first(state['profile'], request), clock.today())
    print('Saved on this computer only, in ' + str(storage.home()) + '.\n\nYour data protection authority:\n' + authorities.describe(authorities.of(state['profile'])))


def do_authority(state: dict, args: Any) -> None:
    if args.country and args.country.lower() == 'all':
        for entry in authorities.COUNTRIES.values():
            print(entry['country'].ljust(16) + entry['name'] + '\n' + ' ' * 16 + (entry.get('complaint') or entry['web']))
        return
    if args.country:
        code = authorities.code(args.country)
        print(authorities.describe(authorities.for_country(code, authorities.land(args.land) if args.land else '')))
        return
    print(authorities.describe(authorities.of(person.need(state))))


def do_find(state: dict, args: Any) -> None:
    country = (state['profile'] or {}).get('country', '')
    found = companies.find(state, args.text, country)
    print('\n'.join(companies.line(k, c) for k, c in found[:30]) or 'Nothing found. Add it with "add".')
    if len(found) > 30:
        print('  ... and ' + str(len(found) - 30) + ' more. Use more of the name.')


def do_majors(state: dict, args: Any) -> None:
    country = (state['profile'] or {}).get('country', '')
    for key, entry in sorted(companies.everything(state).items(), key=lambda i: i[1]['name'].lower()):
        if entry.get('major') and (not country or companies.fits(entry, country)):
            print(companies.line(key, entry))


def do_add(state: dict, args: Any) -> None:
    key = companies.add(state, args.name, args.email, args.form)
    print('Saved as "' + key + '". Your own entries are used before the list\'s.')


def do_ask(state: dict, args: Any) -> None:
    if args.questions_file:
        args.question = args.question + [q for q in Path(args.questions_file).read_text(encoding='utf-8').splitlines() if q.strip()]
    made = tracker.ask(state, args.company, args.kind, clock.today(), notice_date=args.notice_date, notice=args.notice, notified=not args.not_notified,
                       identifier=args.identifier, again=args.again, told=args.told, questions=args.question, notice_lost=args.notice_lost)
    print('Drafted ' + made['ref'] + ': ' + args.kind + ' request to ' + made['company_name'] + ' (' + made['to'] + ').\n' + WARNING)
    # Scam check: does the company's own website match the domain you heard from?
    profile = state.get('profile') or {}
    company = companies.everything(state).get(made['company'], {})
    sender = (args.sender_domain or '').strip()
    if sender:
        warn = companies.scam_check(sender, company)
        if warn:
            print('\\n' + warn)
    ready(state)


def do_brokers(state: dict, args: Any) -> None:
    profile = person.need(state)
    asked = {r['company'] for r in state['requests'].values()}
    todo = [(k, c) for k, c in sorted(companies.everything(state).items(), key=lambda i: i[1]['name'].lower())
            if 'data broker' in c.get('types', []) and companies.fits(c, profile['country']) and k not in asked]
    if not args.write:
        print(str(len(todo)) + ' EU and UK data brokers you have not asked yet:\n' + '\n'.join(companies.line(k, c) for k, c in todo)
              + '\n\n' + WARNING + '\nTo draft the next ' + str(BATCH) + ': brokers --write [--kind access|erase|object]')
        return
    for key, _ in todo[:BATCH]:
        tracker.ask(state, key, args.kind, clock.today())
    print('Drafted ' + str(min(BATCH, len(todo))) + ' letters. ' + WARNING)
    ready(state)


def do_list(state: dict, args: Any) -> None:
    rows = [r for r in state['requests'].values() if args.all or r['state'] not in ('done', 'dropped')]
    if args.json:
        print(json.dumps([dict(summary(r), waiting=bool(tracker.waiting(r))) for r in rows], ensure_ascii=False, indent=1))
        return
    for r in sorted(rows, key=lambda r: r['due'] or '9999'):
        print(r['ref'] + '  ' + r['kind'].ljust(7) + (r['sent'] or 'not sent').ljust(11) + r['company_name'][:32].ljust(33) + tracker.step(r, clock.today())[1])
    if not rows:
        print('No open requests. Start one with: ask COMPANY --kind breach')


def summary(r: dict) -> dict[str, Any]:
    """One request for another program: where it stands, and the letter that waits, ready to put in an email."""
    code, words = tracker.step(r, clock.today())
    out = {k: r[k] for k in ('ref', 'company_name', 'kind', 'state', 'sent', 'due')}
    pending = tracker.waiting(r)
    return dict(out, next=code, next_text=words, waiting=dict(via=r['via'], to=r['to'], subject=pending[0]['subject'], body=pending[0]['body']) if pending else None)


def do_show(state: dict, args: Any) -> None:
    r = tracker.get(state, args.ref)
    if args.raw:
        pending = tracker.waiting(r)
        if not pending or r['via'] != 'email':
            raise Oops('No email is waiting for ' + args.ref + '.')
        print(base64.urlsafe_b64encode(mail.message(person.need(state), r, pending[0]).as_bytes()).decode())
        return
    if args.json:
        print(json.dumps(summary(r), ensure_ascii=False, indent=1))
        return
    print(r['company_name'] + '  ' + r['ref'] + '  ' + templates.TITLE[r['kind']] + '\nTo: ' + r['to'] + '\nNow: ' + tracker.step(r, clock.today())[1] + '\n')
    print('\n'.join('  ' + e['date'] + '  ' + e['text'] for e in r['events']))
    for letter in r['letters']:
        print('\n--- ' + letter['title'] + (' (sent ' + letter['sent'] + ')' if letter['sent'] else ' (not sent)') + '\nSubject: ' + letter['subject'] + '\n\n' + letter['body'])


def do_edit(state: dict, args: Any) -> None:
    pending = tracker.waiting(tracker.get(state, args.ref))
    if not pending:
        raise Oops('No letter is waiting for ' + args.ref + '.')
    fd, name = tempfile.mkstemp(suffix='.txt')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as out:
            out.write(pending[0]['body'])
        subprocess.run(shlex.split(os.environ.get('VISUAL') or os.environ.get('EDITOR') or 'nano') + [name], check=True)
        body = Path(name).read_text(encoding='utf-8')
    except (OSError, subprocess.CalledProcessError) as problem:
        raise Oops('The editor did not finish: ' + str(problem) + '. Nothing was changed.') from None
    finally:
        os.unlink(name)
    if not body.strip():
        raise Oops('The letter was empty. The old text was kept.')
    pending[0].update(body=body, edited=True)
    ready(state)


def do_page(state: dict, args: Any) -> None:
    tracker.refresh(state, clock.today())
    print(pages.send_page(state)[0].as_uri())


def do_dashboard(state: dict, args: Any) -> None:
    data = dashboard.snapshot(state, clock.today())
    path = pages.dashboard_page(state)
    print(json.dumps(data, ensure_ascii=False, indent=1) if args.json else dashboard.text(data) + '\nOpen the dashboard: ' + path.as_uri())


def do_sent(state: dict, args: Any) -> None:
    refs = [r['ref'] for r in state['requests'].values() if tracker.waiting(r) and r['via'] == 'email'] if args.refs == ['all'] else args.refs
    for ref in refs:
        request = tracker.get(state, ref)
        tracker.sent(request, day_of(args))
        print(ref + '  ' + request['company_name'] + ': ' + tracker.step(request, clock.today())[1])
    left = [r['ref'] for r in state['requests'].values() if tracker.waiting(r) and r['via'] == 'form']
    if args.refs == ['all'] and left:
        print('Forms are recorded one by one, once submitted: ' + ', '.join(left))


def do_send(state: dict, args: Any) -> None:
    profile = person.need(state)
    tracker.refresh(state, clock.today())
    todo = [(r, tracker.waiting(r)[0]) for r in state['requests'].values() if tracker.waiting(r) and r['via'] == 'email']
    if not todo:
        print('No email is waiting to go.')
        return
    print('\n'.join('  ' + r['company_name'] + ' <' + r['to'] + '>: ' + l['subject'] for r, l in todo) + '\n' + WARNING)
    if not (args.yes or yes('Send these ' + str(len(todo)) + ' emails from ' + profile['email'] + '?')):
        print('Nothing was sent.')
        return
    for request, problem in mail.send(profile, todo):
        if problem:
            print('  not sent to ' + request['company_name'] + ': ' + problem)
            continue
        tracker.sent(request, clock.today())
        storage.save(state)  # after every email, so an interruption never sends one twice
        print('  sent to ' + request['company_name'])


def do_draft_gmail(state: dict, args: Any) -> None:
    from . import mail as gmail
    draft_id = gmail.draft_gmail(state, args.ref)
    print('Gmail draft created: ' + draft_id)
    print('Open Gmail and review it before you send. Then run: sent ' + args.ref)



def do_inbox(state: dict, args: Any) -> None:
    open_now = [r for r in state['requests'].values() if r['state'] in ('open', 'filed')]
    if not open_now:
        print('No request is waiting for a reply.')
        return
    seen, new = set(state.setdefault('seen', [])), 0
    for note in mail.inbox(person.need(state), open_now):
        if note['id'] and note['id'] in seen:
            continue
        new += 1
        state['seen'].append(note['id'])
        state['requests'][note['ref']]['incoming'] = {k: note[k] for k in ('from', 'subject', 'date', 'text')}
        kind = replies.guess(note['text'])
        print(note['ref'] + '  from ' + note['from'] + ('' if note['known'] else '  (NOT the address you wrote to: check it is really them)') + '\n  ' + note['subject']
              + '\n  Looks like: ' + (tracker.REPLIES[kind] if kind else 'unclear, read it yourself') + '\n  Record it: reply ' + note['ref'] + (' --kind ' + kind if kind else '')
              + (' --date ' + note['date'] if note['date'] else ''))
    print(str(new) + ' new. Nothing was recorded or answered; that is up to you. Never open links or attachments you are unsure of.')


def do_reply(state: dict, args: Any) -> None:
    request = tracker.get(state, args.ref)
    kind = args.kind
    if not kind:
        if args.file:
            text = sys.stdin.read() if args.file == '-' else Path(args.file).read_text(encoding='utf-8', errors='replace')
        else:
            text = request.get('incoming', {}).get('text', '')
            if not text and sys.stdin.isatty():
                print('Paste the reply, then a line with only a dot:')
                lines = iter(input, '.')
                text = '\n'.join(lines)
        kind = replies.guess(text)
        print('It looks like: ' + (kind + ' (' + tracker.REPLIES[kind] + ')' if kind else 'unclear'))
        if not sys.stdin.isatty() or args.file == '-':
            print('Read it yourself, then record it: reply ' + args.ref + ' --kind KIND\n' + '\n'.join('  ' + k.ljust(14) + v for k, v in tracker.REPLIES.items()))
            return
        print('\n'.join('  ' + k.ljust(14) + v for k, v in tracker.REPLIES.items()))
        kind = ask('Which is it?', kind)
    print(tracker.reply(state, args.ref, kind, day_of(args)))
    request.pop('incoming', None)
    if tracker.waiting(request):
        ready(state)


def do_gaps(state: dict, args: Any) -> None:
    request = tracker.get(state, args.ref)
    if not args.missing:
        print('A full answer contains:\n' + '\n'.join('  ' + k.ljust(15) + templates.item(k, request['kind'], request['law']) for k in templates.ITEMS[request['kind']])
              + '\nName what is missing: gaps ' + args.ref + ' source recipients')
        return
    tracker.gaps(state, args.ref, args.missing, clock.today())
    ready(state)


def do_chase(state: dict, args: Any) -> None:
    tracker.refresh(state, clock.today())
    found = tracker.chase(state, clock.today())
    for request, code, words in found:
        print(request['ref'] + '  ' + request['company_name'] + ': ' + words + ('  ->  complaint ' + request['ref'] if code == 'complain' else ''))
    print('Nothing is overdue.' if not found else '')
    ready(state)


def do_complaint(state: dict, args: Any) -> None:
    text, checks = tracker.complaint(state, args.ref, clock.today(), args.force)
    authority = authorities.of(person.need(state))
    path = pages.complaint_page(tracker.get(state, args.ref), text, authority)
    print('\n'.join('Check: ' + c for c in checks) + ('\n' if checks else '') + 'Complaint for ' + authority['name'] + ': ' + path.as_uri() + '\n' + authority.get('note', '')
          + '\nYou file it yourself. Then run: filed ' + args.ref + ' --case NUMBER')


def do_score(state: dict, args: Any) -> None:
    rows = tracker.score(state, clock.today())
    print('Company'.ljust(34) + 'Asked'.ljust(9) + 'Days'.rjust(5) + 'Late'.rjust(6) + '  Outcome')
    for r in rows:
        outcome = ('still waiting' if r['open'] else 'closed') + (', refused' if r['refusals'] else '') + (', complaint filed' if r['complaint'] else '')
        print(r['company'][:33].ljust(34) + r['kind'].ljust(9) + str(r['days']).rjust(5) + str(r['late']).rjust(6) + '  ' + outcome)


def simple(action: Any, said: str) -> Any:
    def run(state: dict, args: Any) -> None:
        action(tracker.get(state, args.ref), args)
        print(said.format(ref=args.ref))
    return run


def do_reset(state: dict, args: Any) -> None:
    if not args.yes:
        raise Oops('This clears every request and drafts the open drafts again. Your details and companies stay. If that is what you want: reset --yes')
    trial = dict(state)
    count, made = tracker.reset(trial, clock.today())
    print('Backup: ' + str(storage.backup()))
    state['requests'] = trial['requests']
    print(str(count) + ' cleared, ' + str(len(made)) + ' drafted again. Nothing was sent.')
    for r in made:
        print('  ' + r['ref'] + '  ' + r['company_name'] + ' (' + r['kind'] + ') to ' + r['to'])
    ready(state)


def drop_letter(request: dict, args: Any) -> None:
    if request['state'] == 'draft':
        raise Oops('That is the request itself. Use "drop ' + request['ref'] + '".')
    request['letters'] = [l for l in request['letters'] if l.get('sent')]


REF = ('ref', dict(help='the gdpr-... reference'))
DATE = ('--date', dict(default='', metavar='YYYY-MM-DD', help='when it happened, if not today'))
COMMANDS: list[tuple[str, str, Any, list[tuple[str, dict]]]] = [
    ('status', 'health check: what is installed and ready', do_status, []),
    ('setup-agent', 'wizard to set up gdpr-chaser for your AI agent', do_setup_agent, [('--for', dict(dest='for_platform', default='', help='openclaw|hermes|claude|manual'))]),
    ('setup', 'say who you are and where you live', do_setup, [('--name', {}), ('--email', {}), ('--country', {}), ('--other', dict(help='other emails, separated by commas')), ('--land', dict(help='Germany: your Land'))]),
    ('authority', 'the data protection authority where you live, or for a country ("all" lists them)', do_authority, [('country', dict(nargs='?', default='')), ('--land', dict(default=''))]),
    ('majors', 'the major companies on the list', do_majors, []),
    ('find', 'look up a company', do_find, [('text', {})]),
    ('add', 'add a company, or correct its contact', do_add, [('name', {}), ('--email', dict(default='')), ('--form', dict(default=''))]),
    ('ask', 'draft a request', do_ask, [('company', {}), ('--kind', dict(choices=list(templates.KINDS), default='breach', help='; '.join(k + ': ' + v for k, v in templates.KINDS.items()))),
        ('--notice-date', dict(default='', metavar='YYYY-MM-DD', help='breach: when they told you')), ('--notice', dict(default='', help='breach: the key sentence of their notice')),
        ('--not-notified', dict(action='store_true', help='breach: you heard about it elsewhere, not from them')), ('--identifier', dict(default='', help='a customer number or username they know you by')),
        ('--notice-lost', dict(action='store_true', help='breach: you cannot find their notice; the letter asks for a copy')),
        ('--told', dict(nargs='+', default=[], choices=list(templates.BREACH), help='breach: what their notice already told you, left out of the questions')),
        ('--question', dict(action='append', default=[], help='breach: a question of your own; repeat for more')),
        ('--questions-file', dict(default='', help='the same from a text file, one question per line')),
        ('--again', dict(action='store_true', help='ask again within six months, because something new happened')),
        ('--sender-domain', dict(default='', help='breach: the domain the notice came from, for a scam check'))]),
    ('brokers', 'data brokers in Europe: list them, or draft the next ' + str(BATCH), do_brokers, [('--write', dict(action='store_true')), ('--kind', dict(choices=['access', 'erase', 'object'], default='access'))]),
    ('page', 'write the page you send letters from', do_page, []),
    ('dashboard', 'where every request stands, and the human work the answers take', do_dashboard, [('--json', dict(action='store_true', help='the data, for another program'))]),
    ('sent', 'record letters you sent yourself; the deadline starts', do_sent, [('refs', dict(nargs='+', help='references, or "all" for the emails')), DATE]),
    ('send', 'send the waiting emails from your own mailbox', do_send, [('--yes', dict(action='store_true', help='do not ask first'))]),
    ('draft-gmail', 'create a Gmail draft for one waiting letter so you can review and send it yourself', do_draft_gmail, [REF, DATE]),
    ('list', 'every open request and what it needs', do_list, [('--all', dict(action='store_true')), ('--json', dict(action='store_true', help='for another program'))]),
    ('show', 'one request: its history and letters', do_show, [REF, ('--json', dict(action='store_true', help='where it stands and the waiting letter, for another program')), ('--raw', dict(action='store_true', help='the waiting email as the "raw" value the Gmail API takes'))]),
    ('edit', 'change a waiting letter in your editor', do_edit, [REF]),
    ('inbox', 'look for replies in your mailbox, read-only', do_inbox, []),
    ('reply', 'a company answered: record it and get your answer', do_reply, [REF, ('file', dict(nargs='?', default='', help='a text file with the reply, or -')), ('--kind', dict(choices=list(tracker.REPLIES))), DATE]),
    ('gaps', 'their answer is incomplete: ask for the missing parts', do_gaps, [REF, ('missing', dict(nargs='*'))]),
    ('resume', 'you gave them the ID or details they needed: count the month from then', simple(lambda r, a: tracker.resume(r, day_of(a)), 'The deadline now counts from that day. See "show {ref}".'), [REF, DATE]),
    ('readdress', 'send a draft or bounced request to another address or form', simple(lambda r, a: tracker.readdress(r, a.to, clock.today()), 'Ready to go to the new address: "page" or "send".'), [REF, ('to', {})]),
    ('chase', 'write what is due: reminders, last letters; shows when to complain', do_chase, []),
    ('complaint', 'write the complaint to your authority, with the evidence', do_complaint, [REF, ('--force', dict(action='store_true'))]),
    ('filed', 'record that you filed the complaint', simple(lambda r, a: tracker.filed(r, day_of(a), a.case), 'Recorded. "chase" tells you when to ask the authority for news.'), [REF, ('--case', dict(default='')), DATE]),
    ('done', 'the company answered in full', simple(lambda r, a: tracker.close(r, day_of(a)), 'Closed.'), [REF, DATE]),
    ('drop', 'throw a request away', simple(lambda r, a: tracker.close(r, clock.today(), 'dropped'), 'Dropped.'), [REF]),
    ('drop-letter', 'do not send the waiting follow-up', simple(drop_letter, 'Set aside.'), [REF]),
    ('reset', 'start again: clear every request and draft the open drafts again', do_reset, [('--yes', dict(action='store_true', help='yes, clear them'))]),
    ('scoreboard', 'how each company did, without your details', do_score, []),
    ('update-list', 'download the current open company list', None, []),
    ('mcp', 'run as an MCP server for an AI assistant', None, []),
]


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(prog=SLUG, description=APP + ': make companies answer for the data they hold on you. Run with no command for the menu.')
    top.add_argument('--version', action='version', version=APP + ' ' + VERSION)
    sub = top.add_subparsers(dest='command', metavar='command')
    for name, text, _, takes in COMMANDS:
        command = sub.add_parser(name, help=text, description=text)
        for flag, options in takes:
            command.add_argument(flag, **options)
    return top


def run(argv: Sequence[str]) -> int:
    args = parser().parse_args(argv)
    if not args.command:
        return menu()
    if args.command == 'mcp':
        from . import mcp_server
        return mcp_server.serve()
    if args.command == 'update-list':
        print(str(companies.update(clock.today().isoformat())) + ' companies. Your own entries stay as they are.')
        return 0
    with storage.locked():
        state = storage.load()
        next(action for name, _, action, _ in COMMANDS if name == args.command)(state, args)
        storage.save(state)
        if args.command != 'dashboard' and pages.dashboard_file().exists():
            pages.dashboard_page(state)  # an open dashboard stays current
    return 0


MENU = [('Set up or change your details', 'setup'), ('I was in a data breach: ask what they hold and what was taken', 'ask {} --kind breach'), ('Ask a company what it holds on me', 'ask {} --kind access'),
        ('Have a company delete my data', 'ask {} --kind erase'), ('Major companies on the list', 'majors'), ('Data brokers in Europe', 'brokers'), ('Send the waiting letters (page)', 'page'),
        ('I sent them: start the clock', 'sent all'), ('Where things stand', 'list'), ('Dashboard', 'dashboard'), ('A company answered', 'reply {}'), ('Chase the late ones', 'chase'), ('Write a complaint', 'complaint {}'), ('My data protection authority', 'authority')]


def menu() -> int:
    if not sys.stdin.isatty():
        parser().print_help()
        return 0
    while True:
        print('\n' + APP + '\n' + '\n'.join(str(n).rjust(3) + '  ' + text for n, (text, _) in enumerate(MENU, 1)) + '\n  q  Quit')
        choice = input('> ').strip().lower()
        if choice in ('q', 'quit', ''):
            return 0
        if not choice.isdigit() or not 1 <= int(choice) <= len(MENU):
            continue
        command = MENU[int(choice) - 1][1].split()
        if '{}' in command:
            value = input('Company: ' if command[0] == 'ask' else 'Reference (gdpr-...): ').strip()
            if not value:
                continue
            command[command.index('{}')] = value
            if command[-1] == 'breach':
                when = input('Date they told you, YYYY-MM-DD (Enter to leave out): ').strip()
                command += ['--notice-date', when] if when else []
        try:
            run(command)
        except (Oops, OSError) as problem:
            print(problem)
        except SystemExit:  # argparse has said what was wrong
            pass


class Output(io.TextIOWrapper):
    """Piped output. A reader that stops early ("| head -1") must not stop a command before its record is saved."""

    def write(self, text: str) -> int:
        with quiet_pipe():
            return super().write(text)
        return len(text)

    def flush(self) -> None:
        with quiet_pipe():
            super().flush()


@contextlib.contextmanager
def quiet_pipe() -> Iterator[None]:
    try:
        yield
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), 1)


def main(argv: Sequence[str] | None = None) -> int:
    if sys.stdout is sys.__stdout__ and not sys.stdout.isatty():
        sys.stdout = Output(sys.stdout.detach(), encoding='utf-8', line_buffering=True)
    try:
        return run(sys.argv[1:] if argv is None else argv)
    except (Oops, OSError) as problem:
        print(str(problem), file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print()
        return 130
