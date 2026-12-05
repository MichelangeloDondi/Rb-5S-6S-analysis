"""Helpers to run a long computation in slices and pool the slices' results."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
WAVE_FLAGS = ("--from", "--n", "--dump", "--combine")
DUMP_GLOB = "wave_*.json"


# ------------------------------------------------------------------ arguments
class Wave:
    """The parsed wave flags."""

    def __init__(self, mode: Optional[str], start: int = 0, n: int = 0, dump: Optional[Path] = None,
                 combine_dir: Optional[Path] = None, rest: Sequence[str] = (), block_cost: Optional[float] = None):
        self.mode, self.start, self.n = mode, start, n
        self.dump, self.combine_dir, self.rest = dump, combine_dir, list(rest)
        self.block_cost = block_cost


def parse(argv: Sequence[str], allow_block_cost: bool = False) -> Wave:
    """Split `argv` into the wave flags and the producer's own flags."""
    argv = list(argv)
    vals: Dict[str, str] = {}
    rest: List[str] = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in WAVE_FLAGS or a == "--block-cost":
            if i + 1 >= len(argv):
                raise SystemExit(f"{a} needs a value")
            vals[a] = argv[i + 1]
            i += 2
            continue
        rest.append(a)
        i += 1
    block_cost = None
    if "--block-cost" in vals:
        if not allow_block_cost:
            raise SystemExit("--block-cost is not a flag of this producer: its units are not cut by cost")
        try:
            block_cost = float(vals.pop("--block-cost"))
        except ValueError:
            raise SystemExit("--block-cost is a number") from None
        if not block_cost > 0:
            raise SystemExit("--block-cost is above zero")
    if "--combine" in vals and ({"--from", "--n", "--dump"} & set(vals)):
        raise SystemExit("--combine cannot be given with --from, --n or --dump: one call computes a slice or assembles, never both")
    if "--combine" in vals:
        return Wave("combine", combine_dir=Path(vals["--combine"]), rest=rest, block_cost=block_cost)
    if vals:
        missing = [f for f in ("--from", "--n", "--dump") if f not in vals]
        if missing:
            raise SystemExit(f"a slice needs --from, --n and --dump together; missing {missing}")
        try:
            start, n = int(vals["--from"]), int(vals["--n"])
        except ValueError:
            raise SystemExit("--from and --n are whole numbers") from None
        if start < 0 or n < 1:
            raise SystemExit("--from is zero or more and --n is one or more")
        return Wave("slice", start=start, n=n, dump=Path(vals["--dump"]), rest=rest, block_cost=block_cost)
    return Wave(None, rest=rest, block_cost=block_cost)


def refuse_stray_flags(wave: Wave, known: Iterable[str] = ()) -> None:
    """A wave call takes only the flags the producer declares: a typo would otherwise be ignored
    inside a run that costs an hour.
    """
    stray = [a for a in wave.rest if a.startswith("-") and a not in set(known)]
    if stray:
        raise SystemExit(f"unknown flag(s) {stray} beside the wave flags")


# ---------------------------------------------------------------------- codec
def enc(o: Any) -> Any:
    """JSON-safe form of `o` that `dec` inverts exactly: tuples, dicts with any
    hashable-encodable key, numpy scalars and arrays.
    """
    if o is None or isinstance(o, (bool, str)):
        return o
    if isinstance(o, int):
        return int(o)
    if isinstance(o, float):
        return float(o)
    if isinstance(o, tuple):
        return {"__t": [enc(x) for x in o]}
    if isinstance(o, list):
        return [enc(x) for x in o]
    if isinstance(o, dict):
        return {"__d": [[enc(k), enc(v)] for k, v in o.items()]}
    try:
        import numpy as np
    except ImportError:                              # pragma: no cover - numpy is a dependency of the package
        np = None
    if np is not None:
        if isinstance(o, np.bool_):
            return bool(o)
        if isinstance(o, np.integer):
            return int(o)
        if isinstance(o, np.floating):
            return float(o)
        if isinstance(o, np.ndarray):
            return {"__a": enc(o.tolist()), "dtype": str(o.dtype)}
    raise TypeError(f"_slice_units.enc: cannot encode a {type(o).__name__}; a dump holds plain numbers, strings, "
                    "lists, tuples, dicts and numpy scalars and arrays, and nothing else silently")


def dec(o: Any) -> Any:
    """Inverse of `enc`."""
    if isinstance(o, list):
        return [dec(x) for x in o]
    if isinstance(o, dict):
        if "__t" in o:
            return tuple(dec(x) for x in o["__t"])
        if "__d" in o:
            return {dec(k): dec(v) for k, v in o["__d"]}
        if "__a" in o:
            import numpy as np
            return np.asarray(dec(o["__a"]), dtype=o["dtype"])
        raise ValueError(f"_slice_units.dec: unrecognised object {sorted(o)}")
    return o


def _canon(e: Any) -> Any:
    """The encoded form with every dict's pairs sorted by key, for fingerprints only."""
    if isinstance(e, list):
        return [_canon(x) for x in e]
    if isinstance(e, dict):
        if "__d" in e:
            return {"__d": sorted(([_canon(k), _canon(v)] for k, v in e["__d"]), key=lambda kv: json.dumps(kv[0]))}
        return {k: _canon(v) for k, v in e.items()}
    return e


def digest(o: Any) -> str:
    """A short stable fingerprint of any encodable object."""
    return hashlib.sha1(json.dumps(_canon(enc(o)), sort_keys=True).encode()).hexdigest()[:16]


def code_digest(*extra_files: os.PathLike) -> str:
    """Fingerprint of the package's source and of `extra_files` (the producer itself, this
    helper).
    """
    h = hashlib.sha1()
    files = sorted((ROOT / "rb5s6s").glob("*.py")) + [Path(f) for f in extra_files]
    for f in files:
        h.update(f.name.encode())
        h.update(f.read_bytes())
    return h.hexdigest()[:16]


# ---------------------------------------------------------------------- dumps
def write_dump(path: os.PathLike, header: Dict, units: Dict[int, Any], extra: Optional[Dict] = None) -> None:
    """Write one wave's dump atomically (a kill mid-write leaves the old file or none, never a
    torn one).
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    body = {"header": enc(header), "units": {str(k): enc(v) for k, v in sorted(units.items())},
            "extra": enc(extra or {})}
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w") as fh:
        json.dump(body, fh)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def load_dir(d: os.PathLike) -> List[Tuple[Path, Dict]]:
    """Every `wave_*.json` in `d`, parsed, in name order."""
    d = Path(d)
    out = []
    for f in sorted(d.glob(DUMP_GLOB)):
        try:
            body = json.loads(f.read_text())
            out.append((f, {"header": dec(body["header"]),
                            "units": {int(k): dec(v) for k, v in body["units"].items()},
                            "extra": dec(body.get("extra", {}))}))
        except (OSError, ValueError, KeyError) as exc:
            raise SystemExit(f"{f}: not a readable wave dump ({exc}); move it aside and run its wave again") from None
    return out


def header_diff(a: Dict, b: Dict) -> List[str]:
    return sorted(k for k in set(a) | set(b) if digest(a.get(k)) != digest(b.get(k)))


def merge(dumps: Sequence[Tuple[Path, Dict]], header: Dict) -> Dict[int, Any]:
    """The units of every dump in one dict."""
    units: Dict[int, Any] = {}
    holder: Dict[int, Path] = {}
    for f, d in dumps:
        diff = header_diff(d["header"], header)
        if diff:
            raise SystemExit(f"{f}: its header differs from this run's in {diff}; it was computed for another grid, "
                             "other data or other code and cannot be pooled")
        for k, v in d["units"].items():
            if k in units:
                raise SystemExit(f"unit {k} is held twice, by {holder[k].name} and {f.name}; a unit is present exactly once")
            units[k], holder[k] = v, f
    return units


def require_complete(units: Dict[int, Any], n_units: int, where: os.PathLike) -> None:
    """SystemExit naming every unit of 0..n_units-1 that no dump holds, and every unit beyond the
    run's end.
    """
    missing = [k for k in range(n_units) if k not in units]
    if missing:
        raise SystemExit(f"--combine: units {missing} have no dump in {where}; the run is not complete")
    extra = sorted(k for k in units if not 0 <= k < n_units)
    if extra:
        raise SystemExit(f"--combine: units {extra} lie beyond the run's {n_units} units")


PROGRESS_MARKS = (5, 20, 50, 80, 95)


def progress_path(dump: os.PathLike) -> Path:
    """The progress file of the wave whose dump is `dump`: the dump's own name with `.progress`
    appended.
    """
    return Path(str(dump) + ".progress")


class Progress:
    """Real progress of one wave: `step(k)` after each unit of work done, a line written at each
    of PROGRESS_MARKS as the done share crosses it, one at the start and one at `finish()`.
    """

    def __init__(self, dump: os.PathLike, planned: int, what: str = ""):
        import time as _t
        self._t = _t
        self.path = progress_path(dump)
        self.planned = max(int(planned), 1)
        self.done = 0
        self._next = 0
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._write(0.0, f"started: {what}")

    def _write(self, pct: float, what: str) -> None:
        with open(self.path, "a") as fh:
            fh.write(f"{self._t.time():.0f}\t{self._t.strftime('%H:%M:%S')}\t{pct:.0f}\t{self.done}/{self.planned}\t{what}\n")
            fh.flush()
            os.fsync(fh.fileno())

    def step(self, k: int = 1, what: str = "") -> None:
        self.done = min(self.done + int(k), self.planned)
        pct = 100.0 * self.done / self.planned
        while self._next < len(PROGRESS_MARKS) and pct >= PROGRESS_MARKS[self._next]:
            self._write(float(PROGRESS_MARKS[self._next]), what)
            self._next += 1

    def finish(self, what: str = "done") -> None:
        self.step(self.planned - self.done, what)
        self._write(100.0, what)


PROGRESS_ENV = "RB5S6S_PROGRESS_DUMP"


def env_progress(planned: int, what: str = "") -> Optional["Progress"]:
    """The wave's Progress when the chain running this producer named its dump in PROGRESS_ENV,
    else None: a producer run by hand, or inside a slice of several items, whose marks the
    chain writes at item boundaries itself.
    """
    d = os.environ.get(PROGRESS_ENV, "").strip()
    return Progress(d, planned, what) if d else None


def read_progress(dump: os.PathLike) -> List[Tuple[float, float]]:
    """[(epoch, per cent), ...] from a wave's progress file, oldest first; [] when the wave has
    written none.
    """
    out: List[Tuple[float, float]] = []
    p = progress_path(dump)
    if not p.exists():
        return out
    for line in p.read_text().splitlines():
        parts = line.split("\t")
        try:
            out.append((float(parts[0]), float(parts[2])))
        except (IndexError, ValueError):
            continue
    return out

# --------------------------------------------------------------------- replay
class WaveFull(Exception):
    """The wave has completed its quota of blocks."""


class NotInDumps(Exception):
    """The combine's replay asked for an evaluation no dump holds."""


def fwhm_key(tag: str) -> Callable:
    """Key of one `stark._fwhm_of(gamma_coll, sigma_laser, transit, s0, nu)` call: the four
    numbers to the last bit (`float.hex`) and the fitting grid's size and ends, under a
    variant tag.
    """
    def key(gamma_coll, sigma_laser, transit, s0, nu):
        return "|".join((tag, float(gamma_coll).hex(), float(sigma_laser).hex(), float(transit).hex(),
                         float(s0).hex(), str(int(len(nu))), float(nu[0]).hex(), float(nu[-1]).hex()))
    return key


#: the internal grid size of a FWHM evaluation with no shift at the record's own widths, which one cost unit names
FWHM_COST_REF_POINTS = 1200.0


def fwhm_cost(key: str) -> float:
    """The estimated cost of the evaluation `key` names, in units of one shift-free evaluation."""
    from math import ceil
    from rb5s6s.constants import GAMMA_NAT_HZ
    from rb5s6s.lineshape import model_grid_step_mhz
    parts = key.split("|")
    gamma_coll, sigma, transit, s0 = (max(float.fromhex(x), 0.0) for x in parts[1:5])
    dnu = model_grid_step_mhz(gamma_coll=gamma_coll, sigma_laser_fwhm=sigma, transit_fwhm=transit, s0=s0)
    widths = [GAMMA_NAT_HZ / 1e6 + gamma_coll, sigma, transit] + ([s0] if s0 > 0 else [])
    span = 6.0 * (sum(widths) + max(widths)) + 5.0
    points = 2 * ceil(span / dnu) + 1
    return (points / FWHM_COST_REF_POINTS) ** 2


class Replay:
    """Memoise a pure function, hold its values in first-request order, and stop after `quota`
    blocks.
    """

    def __init__(self, known: Optional[Dict[str, Any]], quota: int, block_cost: float, cost: Callable[[str], float]):
        self.known = dict(known or {})
        self.new: Dict[str, Any] = {}
        self.bounds: List[int] = []
        self.quota, self.block_cost, self.cost = int(quota), float(block_cost), cost
        self.used = set()
        self.hits = 0
        self._acc = 0.0
        self.spent = 0.0                                   # the summed cost of the evaluations computed in this wave
        self.known_units = 0                               # how many whole units `known` holds, the next unit's number

    def call(self, key: str, thunk: Callable[[], Any]) -> Any:
        if key in self.known:
            self.used.add(key)
            self.hits += 1
            return self.known[key]
        if key in self.new:
            self.hits += 1
            return self.new[key]
        if self.quota == 0:
            raise NotInDumps(key)
        if len(self.bounds) >= self.quota:
            raise WaveFull(key)
        val = thunk()
        self.new[key] = val
        c = self.cost(key)
        self._acc += c
        self.spent += c
        if self._acc >= self.block_cost:
            self.bounds.append(len(self.new))
            self._acc = 0.0
        return val

    def wrap(self, fn: Callable, keyfn: Callable) -> Callable:
        """`fn` behind this replay, `keyfn(*args, **kwargs)` naming each call."""
        def wrapped(*a, **k):
            return self.call(keyfn(*a, **k), lambda: fn(*a, **k))
        return wrapped

    def check_all_used(self) -> None:
        """The combine's integrity check: every dumped evaluation must have been asked for."""
        unused = [k for k in self.known if k not in self.used]
        if unused:
            raise SystemExit(f"--combine: {len(unused)} dumped evaluations were never asked for by the replay "
                             f"(first: {unused[0]}); the dumps come from a different computation")


def _first_close(keys: Sequence[str], block_cost: float, cost: Callable[[str], float]) -> Optional[int]:
    """Index of the evaluation at which a block over `keys` closes, summing in request order as
    `Replay.call` does.
    """
    acc = 0.0
    for i, k in enumerate(keys):
        try:
            acc += cost(k)
        except (ValueError, IndexError):
            raise SystemExit(f"a dumped evaluation carries a key that is not this producer's ({k!r})") from None
        if acc >= block_cost:
            return i
    return None


def _pairs_to_known(units: Dict[int, Any], upto: int, block_cost: float, cost: Callable[[str], float],
                    final_ok: Optional[int]) -> Dict[str, Any]:
    known: Dict[str, Any] = {}
    for u in range(upto):
        pairs = units[u]
        last = final_ok is not None and u == final_ok - 1
        close = _first_close([k for k, _ in pairs], block_cost, cost)
        if close != len(pairs) - 1 and not (last and close is None):
            raise SystemExit(f"unit {u} does not close where a block of cost {block_cost:g} closes (it holds "
                             f"{len(pairs)} evaluations and closes at {close}); only the run's last unit may end short")
        for k, v in pairs:
            if k in known:
                raise SystemExit(f"evaluation {k} appears in two units; the dumps are not one run's")
            known[k] = v
    return known


def replay_slice(wave: Wave, header: Dict, block_cost: float, cost: Callable[[str], float]) -> Replay:
    """The `Replay` for `--from K --n N --dump PATH`: known = every evaluation of units 0..K-1
    read from the dumps beside PATH, quota = N blocks.
    """
    own = wave.dump.resolve()
    dumps = [(p, d) for p, d in load_dir(wave.dump.parent) if p.resolve() != own]
    units = merge(dumps, header)
    done = [d["extra"]["total_units"] for _, d in dumps if d["extra"].get("complete")]
    total = max(done) if done else None
    prefix = 0
    while prefix < wave.start and prefix in units:
        prefix += 1
    if prefix < wave.start and not (total is not None and prefix >= total):
        raise SystemExit(f"a slice from unit {wave.start} needs units {prefix}..{wave.start - 1} dumped first in "
                         f"{wave.dump.parent}: the waves of this producer run in order, each replaying the earlier ones")
    r = Replay(_pairs_to_known(units, prefix, block_cost, cost, total), wave.n, block_cost, cost)
    r.known_units = prefix
    return r


def replay_finish(wave: Wave, replay: Replay, header: Dict, complete: bool) -> Dict:
    """Write the wave's dump: its new evaluations cut into the blocks the replay closed, numbered
    from `--from`, and whether the computation finished inside this wave (then `total_units`
    is the run's length and the last unit may be a block that never reached its cost).
    """
    new = [[k, v] for k, v in replay.new.items()]
    edges = [0] + replay.bounds
    tail = edges[-1] < len(new)
    if tail and not complete:
        raise RuntimeError("_slice_units: a wave stopped inside a block; the quota is counted in whole blocks")
    if tail:
        edges.append(len(new))
    units = {replay.known_units + i: new[a:b] for i, (a, b) in enumerate(zip(edges[:-1], edges[1:]))}
    total_units = (replay.known_units + len(units)) if complete else None
    extra = {"complete": bool(complete), "total_evals": (len(replay.known) + len(new)) if complete else None,
             "total_units": total_units}
    write_dump(wave.dump, header, units, extra)
    return {"new": len(new), "cached": len(replay.known), "hits": replay.hits, "units": sorted(units),
            "complete": bool(complete), "total_units": total_units, "cost": replay.spent}


def replay_combine(wave: Wave, header: Dict, block_cost: float, cost: Callable[[str], float]) -> Replay:
    """The `Replay` for `--combine DIR`: known = every evaluation in DIR, quota zero."""
    dumps = load_dir(wave.combine_dir)
    if not dumps:
        raise SystemExit(f"--combine: no wave_*.json in {wave.combine_dir}")
    units = merge(dumps, header)
    totals = {d["extra"]["total_units"] for _, d in dumps if d["extra"].get("complete")}
    if not totals:
        nxt = 1 + max(units) if units else 0
        raise SystemExit(f"--combine: no dump in {wave.combine_dir} reports the computation complete; "
                         f"units 0..{nxt - 1} are dumped, run the next wave from unit {nxt}")
    if len(totals) > 1:
        raise SystemExit(f"--combine: the dumps disagree on the run's length ({sorted(totals)} units)")
    total = totals.pop()
    require_complete(units, total, wave.combine_dir)
    r = Replay(_pairs_to_known(units, total, block_cost, cost, total), 0, block_cost, cost)
    r.known_units = total
    return r
