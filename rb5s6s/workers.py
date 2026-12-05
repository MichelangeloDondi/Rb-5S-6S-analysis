"""How many worker processes a producer may use, read in one place."""
from __future__ import annotations

import os
import sys

ENV_VAR = "RB5S6S_WORKERS"

MAX_WORKERS = max(1, os.cpu_count() or 10)


_announced = False


def _announce_sequential(src, why: str) -> None:
    """Say, ONCE per process, that this run will use one core of many."""
    global _announced
    if _announced or MAX_WORKERS <= 1 or src.get("RB5S6S_WORKERS_QUIET"):
        return
    _announced = True
    print(f"workers: SEQUENTIAL ({why}); this run will use 1 core of "
          f"{MAX_WORKERS}. Set {ENV_VAR}=<n> to pool it -- the contract above "
          f"promises a byte-identical CSV at every worker count.",
          file=sys.stderr)


def n_workers(env: dict[str, str] | None = None) -> int:
    """The requested worker count, clamped, with 0 meaning sequential."""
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
