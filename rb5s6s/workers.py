"""Number of worker processes a script may use, set by the environment variable RB5S6S_WORKERS."""
from __future__ import annotations

import os
import sys

ENV_VAR = "RB5S6S_WORKERS"

MAX_WORKERS = max(1, os.cpu_count() or 10)


_announced = False


def _announce_sequential(src, why: str) -> None:
    """Print once per process that this run will use a single core."""
    global _announced
    if _announced or MAX_WORKERS <= 1 or src.get("RB5S6S_WORKERS_QUIET"):
        return
    _announced = True
    print(f"workers: one process ({why}), on a computer with {MAX_WORKERS} cores. "
          f"Set {ENV_VAR}=<n> to use a pool of n processes. The output table is the same "
          f"for every number of processes.",
          file=sys.stderr)


def n_workers(env: dict[str, str] | None = None) -> int:
    """Requested worker count, clamped to MAX_WORKERS, with 0 meaning sequential."""
    src = os.environ if env is None else env
    raw = src.get(ENV_VAR, "0")
    try:
        n = int(raw)
    except ValueError:
        _announce_sequential(src, f"{ENV_VAR}={raw!r} is not an integer")
        return 0
    if n <= 0:
        _announce_sequential(src, f"{ENV_VAR} unset" if ENV_VAR not in src
                             else f"{ENV_VAR}={raw}")
        return 0
    if n > MAX_WORKERS:
        print(f"{ENV_VAR}={n} exceeds MAX_WORKERS={MAX_WORKERS}; "
              f"using {MAX_WORKERS}", file=sys.stderr)
        return MAX_WORKERS
    return n
