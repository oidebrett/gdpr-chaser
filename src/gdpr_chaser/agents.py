"""Setting the tool up for an AI agent. Everything is checked before anything is changed, and a failed step stops the rest."""
from __future__ import annotations

import filecmp
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable, NamedTuple

from . import SLUG
from .errors import Oops

ROOT = Path(__file__).resolve().parents[2]  # the project folder, wherever the command is run from
NAMES = {'openclaw': 'OpenClaw', 'hermes': 'Hermes', 'claude': 'Claude Code', 'other': 'another agent'}


class Step(NamedTuple):
    text: str
    act: Callable[[], None]


class Plan(NamedTuple):
    steps: list[Step]
    after: str


def project() -> Path:
    if not (ROOT / 'gdpr_chaser.py').is_file() or not (ROOT / 'skills' / SLUG / 'SKILL.md').is_file():
        raise Oops('This needs the whole project folder, not only the installed package. Get it with "git clone", then run setup-agent from there. Nothing was changed.')
    return ROOT


def python() -> str:
    return sys.executable if os.name == 'nt' else shutil.which('python3') and 'python3' or sys.executable


def command(*words: str) -> Step:
    found = shutil.which(words[0])
    if not found:
        raise Oops('The "' + words[0] + '" command was not found. Install it, or add it to your PATH, and run this again. Nothing was changed.')

    def act() -> None:
        code = subprocess.run([found, *words[1:]]).returncode
        if code:
            raise Oops('"' + shlex.join(words) + '" failed (exit code ' + str(code) + ').')
    return Step(shlex.join(words), act)


def link(source: Path, target: Path) -> list[Step]:
    if target.is_symlink():
        if target.resolve() == source.resolve():
            return []
        text = 'Point the link ' + str(target) + ' to ' + str(source) + ' (now: ' + os.readlink(target) + ')'
    elif target.exists():
        raise Oops(str(target) + ' is already there and is not a link. Move it away first. Nothing was changed.')
    else:
        text = 'Link ' + str(target) + ' to ' + str(source)

    def act() -> None:
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=str(target.parent), prefix='.' + SLUG + '-') as folder:
            fresh = Path(folder) / SLUG
            fresh.symlink_to(source, target_is_directory=True)
            os.replace(fresh, target)  # the old link stays until the new one exists
    return [Step(text, act)]


def same(one: Path, two: Path) -> bool:
    found = filecmp.dircmp(one, two, ignore=['__pycache__', '.DS_Store'])
    if found.left_only or found.right_only or found.common_funny:
        return False
    return not any(filecmp.cmpfiles(one, two, found.common_files, shallow=False)[1:]) and all(same(one / name, two / name) for name in found.common_dirs)


def copy(source: Path, target: Path) -> list[Step]:
    old = target.exists() or target.is_symlink()
    if old and target.resolve() == source.resolve():
        return []
    if old and (target.is_symlink() or not target.is_dir()):
        raise Oops(str(target) + ' is already there and is not a folder of its own. Move it away first. Nothing was changed.')
    if old and same(source, target):
        return []

    def act() -> None:
        target.parent.mkdir(parents=True, exist_ok=True)
        fresh = Path(tempfile.mkdtemp(dir=str(target.parent.parent), prefix=SLUG + '-skill-'))
        try:
            shutil.copytree(source, fresh / 'new', ignore=shutil.ignore_patterns('__pycache__', '.DS_Store'))
            if old:
                os.replace(target, fresh / 'old')
                print('  Your earlier copy is kept in ' + str(fresh / 'old'))
            try:
                os.replace(fresh / 'new', target)
            except OSError:
                if old:
                    os.replace(fresh / 'old', target)
                raise
        finally:
            if not (fresh / 'old').exists():
                shutil.rmtree(fresh, ignore_errors=True)
    return [Step(('Replace ' if old else 'Copy the skill to ') + str(target) + (' with the current skill (the earlier copy is kept)' if old else ''), act)]


def plan(name: str) -> Plan:
    root = project()
    if name == 'hermes':
        home = Path(os.environ.get('HERMES_HOME') or Path.home() / '.hermes').expanduser()
        return Plan([*link(root, home / 'plugins' / SLUG), command('hermes', 'plugins', 'enable', SLUG), command('hermes', 'config', 'set', 'skills.config.gdpr_chaser.path', str(root))],
                    'Restart Hermes: "hermes gateway restart". If NemoClaw or a container runs Hermes for you, restart it there instead.\n'
                    'In the desktop app, open Capabilities > Plugins, choose Rescan and switch GDPR Chaser on.')
    if name == 'claude':
        home = Path(os.environ.get('CLAUDE_CONFIG_DIR') or Path.home() / '.claude').expanduser()
        return Plan(copy(root / 'skills' / SLUG, home / 'skills' / SLUG), 'Start "claude" in ' + str(root) + '.')
    if name == 'openclaw':
        return Plan([command('openclaw', 'mcp', 'add', SLUG, '--command', python(), '--arg', str(root / 'gdpr_chaser.py'), '--arg', 'mcp', '--no-probe'),
                     command('openclaw', 'config', 'set', 'mcp.apps.enabled', 'true', '--strict-json')],
                    'Restart the gateway: "openclaw gateway restart". Then ask: "Show my GDPR dashboard".')
    return Plan([], 'If your agent can run commands, tell it to read ' + str(root / 'AGENTS.md') + '.\nIf it uses MCP, add a server with the command "' + python() + '" and the arguments "'
                + str(root / 'gdpr_chaser.py') + '" and "mcp".')
