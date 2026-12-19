"""Time-resolved sweep-rate model: the sweep rate as a linear function of acquisition time."""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

import numpy as np

from . import config as C

MODEL_CSV = "ruler_rate_model.csv"
MIN_TRACES = 4          # fewer clocked rulers than this: no model, fallback
MIN_SPAN_H = 0.4        # less time leverage than this: no slope worth fitting
# The limit is 0.4 h because each P-session power sequence spans only 0.49-0.76 h between its
# rulers, and the 4207 slope is 5.6 sigma inside 0.65 h. The limit rejects slope fits with
# no time leverage; the P session must pass it.


def load_clock(root: Path | None = None) -> dict[str, float]:
    """Map from file basename to acquisition epoch, read from the recovered backup."""
    if root is None:
        C.require_repo_data("data_raw")
    root = root or C.REPO_ROOT
    clock: dict[str, float] = {}
    by_md5: dict[str, float] = {}
    with open(root / "data_recovered" / "CLOCK.csv") as fh:
        for r in csv.DictReader(fh):
            n = Path(r["path"]).name.lower()
            t = float(r["mtime_epoch"])
            clock[n] = min(clock.get(n, t), t)
            md5 = r.get("md5")
            if md5:
                by_md5[md5] = min(by_md5.get(md5, t), t)
    manifest = root / "data_raw" / "MANIFEST.csv"
    if manifest.exists():
        with open(manifest) as fh:
            for r in csv.DictReader(fh):
                n = Path(r["file"]).name.lower()
                t = by_md5.get(r.get("md5", ""))
                if t is not None:
                    clock[n] = min(clock.get(n, t), t)
    return clock


def fit_rate_models(trace_rows: list[dict], clock: dict[str, float]) -> list[dict]:
    """Per-(session, peak) linear rate(t) fits over the ruler traces."""
    groups: dict[tuple[str, str], list[tuple[float, float]]] = defaultdict(list)
    for r in trace_rows:
        n = Path(r["file"]).name.lower()
        if n in clock:
            groups[(r["session"], r["peak"])].append(
                (clock[n], float(r["rate_MHzms"])))
    out = []
    for (session, peak), d in sorted(groups.items()):
        if len(d) < MIN_TRACES:
            continue
        t = np.array([x[0] for x in d])
        rate = np.array([x[1] for x in d])
        if (t.max() - t.min()) / 3600.0 < MIN_SPAN_H:
            continue
        t0 = float(t.mean())
        th = (t - t0) / 3600.0
        A = np.vstack([np.ones_like(th), th]).T
        ab, *_ = np.linalg.lstsq(A, rate, rcond=None)
        resid = rate - A @ ab
        s2 = float(np.sum(resid * resid)) / max(len(d) - 2, 1)
        cov = s2 * np.linalg.inv(A.T @ A)
        out.append({
            "session": session, "peak": peak,
            "a_rate_laser": float(ab[0]), "b_per_hour": float(ab[1]),
            "t0_epoch": t0,
            "var_a": float(cov[0, 0]), "cov_ab": float(cov[0, 1]),
            "var_b": float(cov[1, 1]),
            "scatter_pct": 100.0 * float(np.sqrt(s2)) / float(ab[0]),
            "n_traces": len(d),
            "t_min_epoch": float(t.min()), "t_max_epoch": float(t.max()),
        })
    return out


def write_models(rows: list[dict], root: Path | None = None) -> Path:
    """Write the fitted rate models to the results table and return its path."""
    root = root or C.REPO_ROOT
    path = (C.RESULTS_DIR if root is None or root == C.REPO_ROOT
            else root / "results") / MODEL_CSV
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=[*rows[0].keys(), "status"], lineterminator="\n")
        w.writeheader()
        w.writerows({**row, "status": "MEASURED"} for row in rows)
    return path


def read_models(root: Path | None = None) -> dict[tuple[str, str], dict]:
    """Read the rate-model table into a dict keyed by (session, peak)."""
    root = root or C.REPO_ROOT
    path = (C.RESULTS_DIR if root is None or root == C.REPO_ROOT
            else root / "results") / MODEL_CSV
    if not path.exists():
        return {}
    models = {}
    with open(path) as fh:
        for r in csv.DictReader(fh):
            # the `status` column is text: convert the cells that parse as numbers and keep the rest
            row = {}
            for k, v in r.items():
                try:
                    row[k] = float(v)
                except (TypeError, ValueError):
                    row[k] = v
            models[(r["session"], r["peak"])] = row
    return models


def rate_at(model: dict, epoch: float) -> tuple[float, float]:
    """(laser-axis rate, relative error) of one model at one time."""
    th = (epoch - model["t0_epoch"]) / 3600.0
    r = model["a_rate_laser"] + model["b_per_hour"] * th
    var = model["var_a"] + 2.0 * th * model["cov_ab"] + th * th * model["var_b"]
    return float(r), float(np.sqrt(var) / r)


def science_times(role_dir: str, root: Path | None = None) -> dict[str, float]:
    """Map from file basename to epoch for the canonical science traces of one role."""
    if root is None:
        C.require_repo_data("data_raw")
    root = root or C.REPO_ROOT
    clock = load_clock(root)
    out = {}
    for f in sorted((root / "data_raw" / role_dir).glob("*.csv")):
        n = f.name.lower()
        if n in clock:
            out[f.name] = clock[n]
    return out
