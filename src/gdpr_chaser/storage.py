"""Your records: one state file and an outbox, in a private folder in your home. Nothing is stored anywhere else."""
from __future__ import annotations

import contextlib
import datetime as dt
import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any, Iterator

from . import ENV, SLUG
from .errors import Oops

State = dict


def place() -> Path:
    """Where the records are, or will be."""
    return Path(os.environ.get(ENV + 'HOME') or Path.home() / ('.' + SLUG)).expanduser()


def home() -> Path:
    path = place()
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


def outbox() -> Path:
    path = home() / 'outbox'
    path.mkdir(mode=0o700, exist_ok=True)
    return path


def write_private(path: Path, text: str) -> Path:
    """Write beside the destination, then swap it in, so an interrupted run never leaves half a file."""
    fd, temporary = tempfile.mkstemp(dir=str(path.parent))  # mkstemp creates it readable by the owner only
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as out:
            out.write(text)
        os.replace(temporary, path)
    except BaseException:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(temporary)
        raise
    return path


def load() -> State:
    file = home() / 'state.json'
    state: Any = {}
    if file.exists():
        try:
            state = json.loads(file.read_text(encoding='utf-8'))
            if not isinstance(state, dict):
                raise ValueError
        except ValueError:
            # Never treat a damaged file as a fresh start: that would forget what was already sent.
            raise Oops('Your records at ' + str(file) + ' cannot be read. Nothing was changed. '
                       'The copy from one step earlier is state.bak in the same folder.') from None
    state.setdefault('profile', None)
    state.setdefault('companies', {})
    state.setdefault('requests', {})
    return state


def save(state: State) -> None:
    file = home() / 'state.json'
    if file.exists():
        shutil.copy2(file, file.with_suffix('.bak'))
    write_private(file, json.dumps(state, indent=1, ensure_ascii=False))


def last_run() -> str | None:
    """When the tool last ran. Every command saves the records, so their file time is the honest sign that someone is on watch."""
    file = home() / 'state.json'
    return dt.datetime.fromtimestamp(file.stat().st_mtime, dt.timezone.utc).isoformat(timespec='seconds') if file.exists() else None


def backup() -> Path:
    """A full private copy of the records beside the folder, before something that cannot be undone."""
    source = home()
    target = Path(tempfile.mkdtemp(prefix=source.name + '-backup-', dir=str(source.parent)))  # mkdtemp is owner-only
    shutil.copytree(source, target / source.name)
    return target / source.name


@contextlib.contextmanager
def locked() -> Iterator[None]:
    """One run at a time, so a scheduled run and a manual one cannot overwrite each other's records."""
    with open(home() / 'state.lock', 'a') as handle:
        try:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except ImportError:  # Windows
            pass
        except OSError:
            raise Oops('Another run is still working. Nothing was changed. Try again when it has finished.') from None
        yield
