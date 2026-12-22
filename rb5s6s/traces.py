"""The acquisition log and the oscilloscope traces of the 2025 campaign.

The log `data/acquisition_log.csv` lists every file. The traces themselves are not public. The environment variable
RB5S6S_TRACES gives the folder that holds them.
"""

from __future__ import annotations

import csv
import os
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "data" / "acquisition_log.csv"
RESULTS = Path(os.environ.get("RB5S6S_RESULTS", ROOT / "results"))

SAMPLES = 2000  # stored samples per trace
INTERVAL_MS = 0.5  # between samples


def traces_folder() -> Path:
    """Folder of the raw traces, or an error that says where they are."""
    folder = os.environ.get("RB5S6S_TRACES")
    if folder and Path(folder).is_dir():
        return Path(folder)
    raise FileNotFoundError(
        "The raw traces are not part of the repository and are available on request. Set the "
        "environment variable RB5S6S_TRACES to the folder that holds them."
    )


def acquisition_log() -> list[dict]:
    """The rows of the acquisition log, with numbers converted."""
    with open(LOG, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["temperature_C"] = int(r["temperature_C"])
        r["power_mW"] = int(r["power_mW"]) if r["power_mW"] else None
        r["repeat"] = int(r["repeat"]) if r["repeat"] else None
    return rows


def groups(kind: str) -> dict[tuple, list[dict]]:
    """The used traces of one kind, `line` or `calibration`, grouped by (series, peak, temperature, power, block)."""
    out = defaultdict(list)
    for r in acquisition_log():
        if r["kind"] == kind and r["used"] == "yes":
            out[(r["series"], r["peak"], r["temperature_C"], r["power_mW"], r["block"])].append(r)
    return dict(sorted(out.items(), key=lambda item: tuple(str(x) for x in item[0])))


def load_trace(row: dict) -> tuple[np.ndarray, np.ndarray]:
    """Time in ms and signal in V of one trace. Samples without a voltage are left out."""
    with open(traces_folder() / row["file"], encoding="utf-8") as f:
        lines = f.read().splitlines()[2:]  # two header lines
    pairs = [line.split(",") for line in lines if line.strip()]
    if len(pairs) != SAMPLES:
        raise ValueError(f"{row['file']}: {len(pairs)} samples, expected {SAMPLES}")
    start = float(pairs[0][0]) * 1e3
    keep = np.array([p[1].strip() != "" for p in pairs])
    volts = np.array([float(p[1]) for p, k in zip(pairs, keep) if k])
    return start + INTERVAL_MS * np.flatnonzero(keep), volts
