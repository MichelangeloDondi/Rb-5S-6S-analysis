"""Exclusive lock for a script that writes into `results/`."""
from __future__ import annotations

import contextlib
import fcntl
import os
import pathlib
import sys

LOCK_DIR = pathlib.Path(__file__).resolve().parents[1] / ".script_locks"


@contextlib.contextmanager
def script_lock(name: str):
    """Hold an exclusive lock named `name`, or exit 3 if another run holds it."""
    LOCK_DIR.mkdir(exist_ok=True)
    path = LOCK_DIR / f"{name}.lock"
    fh = open(path, "a+")
    try:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.seek(0)
        holder = fh.read().strip() or "unknown"
        fh.close()
        sys.stderr.write(
            f"{name}: another run holds this script's lock (pid {holder}). "
            f"Two processes writing one results CSV produce a valid file that "
            f"mixes both runs, which nothing downstream can detect. "
            f"Wait for it to finish.\n")
        raise SystemExit(3)
    try:
        fh.seek(0)
        fh.truncate()
        fh.write(str(os.getpid()))
        fh.flush()
        yield
    finally:
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        finally:
            fh.close()


def take_script_lock(name: str) -> None:
    """Acquire the lock for the life of the process."""
    import atexit
    cm = script_lock(name)
    cm.__enter__()
    atexit.register(lambda: cm.__exit__(None, None, None))
