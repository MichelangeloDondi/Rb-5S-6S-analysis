"""The twin's bias on a windowed statistic, read from the window surface and never interpolated."""
from __future__ import annotations

import csv
import pathlib
from typing import Dict, Iterable, Optional, Tuple


def _read(path: pathlib.Path) -> Dict[Tuple[str, str], Tuple[float, float]]:
    out: Dict[Tuple[str, str], Tuple[float, float]] = {}
    with pathlib.Path(path).open() as fh:
        for row in csv.DictReader(fh):
            q = row.get("quantity", "")
            if "@" not in q or not q.startswith(("k", "mu")):
                continue
            try:
                v = float(row["value"])
            except (KeyError, ValueError):
                continue
            try:
                e = float(row.get("err") or "nan")
            except ValueError:
                e = float("nan")
            out[(row["case"], q)] = (v, e)
    return out


class TwinBias:
    """The surface's bias table: one noiseless file and one file per noise level."""

    def __init__(self, noiseless: pathlib.Path, levels: Dict[float, pathlib.Path]):
        self.noiseless_path = pathlib.Path(noiseless)
        self.truth = _read(self.noiseless_path)
        self.levels: Dict[float, Dict[Tuple[str, str], Tuple[float, float]]] = {}
        for lvl, p in levels.items():
            self.levels[float(lvl)] = _read(pathlib.Path(p))
        if not self.truth:
            raise ValueError(f"{self.noiseless_path}: no k<n>@<window> rows; not a window surface")

    def bias(self, case: str, statistic: str, level: float) -> Tuple[float, float]:
        """(bias, standard error) of `statistic` (a key like 'k4@8' or 'mu4@8') for `case` at
        `level`.
        """
        key = (str(case), str(statistic))
        if key not in self.truth:
            raise KeyError(f"no noiseless cell for {key} in {self.noiseless_path.name}")
        lvl = float(level)
        if lvl == 0.0:
            return 0.0, 0.0
        if lvl not in self.levels:
            raise KeyError(f"no surface at level {lvl:g}; the levels held are {sorted(self.levels)}")
        table = self.levels[lvl]
        if key not in table:
            raise KeyError(f"no cell for {key} at level {lvl:g}")
        mean, se = table[key]
        return mean - self.truth[key][0], se

    def missing(self, wanted: Iterable[Tuple[str, str]], level: float) -> list:
        """The (case, statistic) pairs a producer reads that the surface lacks at `level`: the
        set-difference Phase 2's DONE WHEN prints.
        """
        lvl = float(level)
        table = self.truth if lvl == 0.0 else self.levels.get(lvl, {})
        return sorted(k for k in set(tuple(w) for w in wanted) if k not in table or k not in self.truth)


def load(noiseless: pathlib.Path, levels: Optional[Dict[float, pathlib.Path]] = None) -> TwinBias:
    return TwinBias(noiseless, levels or {})
