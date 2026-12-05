"""A producer may not read a guided quantity solved at another diameter."""
from __future__ import annotations

import csv
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
RESULTS = ROOT / "results"

#: Substrings marking a quantity as a function of the fibre diameter. A row
#: whose name contains any of these is solved on one specific fibre.
GUIDED_MARKERS = (
    "neff", "decay", "mode_area", "stark_area", "effective_area",
    "intensity_onf", "intensity_at_", "s0_onf", "transit_onf",
    "guided_", "evanescent", "flux_fraction", "stark_fraction",
    "atoms_in_", "teeth_per_transit_onf", "two_photon_rate_onf",
)

#: How a producer states the fibre it solves.
_DIAMETER = re.compile(
    r"^(?:DIAMETER_NM|PROFILE_DIAMETER_NM|ONF_DIAMETER_NM)\s*=\s*([0-9.]+)",
    re.M,
)
_RADIUS = re.compile(r"^FIBER_RADIUS_NM\s*=\s*([0-9.]+)", re.M)


def _is_guided(quantity: str) -> bool:
    q = quantity.lower()
    return any(m in q for m in GUIDED_MARKERS)


def _declared_diameters(text: str) -> set[float]:
    """Every fibre diameter in nm a producer states, radii doubled."""
    out = {float(v) for v in _DIAMETER.findall(text)}
    out |= {2.0 * float(v) for v in _RADIUS.findall(text)}
    return out


def _fibre_producers() -> dict[str, tuple[set[float], str]]:
    """Producers that solve a guided mode, by stem -> (diameters, source)."""
    found = {}
    for path in sorted(SCRIPTS.glob("run_*.py")):
        text = path.read_text()
        if "solve_he11" not in text and "HE11Field" not in text:
            continue
        diameters = _declared_diameters(text)
        if diameters:
            found[path.stem] = (diameters, text)
    return found


def _committed_quantities(stem: str) -> dict[str, str]:
    """The quantity column of the CSV a producer writes, if it is committed."""
    csv_path = RESULTS / f"{stem.removeprefix('run_')}.csv"
    if not csv_path.exists():
        return {}
    with csv_path.open() as handle:
        return {
            row["quantity"]: row.get("value", "")
            for row in csv.DictReader(handle)
            if row.get("quantity")
        }


@pytest.mark.parametrize("stem", sorted(_fibre_producers()))
def test_no_producer_reads_a_guided_row_from_another_diameter(stem):
    """The property this file exists for."""
    producers = _fibre_producers()
    mine, text = producers[stem]

    offences = []
    for other, (theirs, _) in producers.items():
        if other == stem or theirs == mine:
            continue
        for quantity, value in _committed_quantities(other).items():
            if _is_guided(quantity) and f'"{quantity}"' in text:
                offences.append(
                    f"{quantity} = {value}, solved at {sorted(theirs)} nm in "
                    f"results/{other.removeprefix('run_')}.csv")

    assert not offences, (
        f"scripts/{stem}.py declares a fibre of {sorted(mine)} nm and names "
        f"{len(offences)} guided quantity/quantities solved on a different "
        "fibre:\n  " + "\n  ".join(offences) + "\n"
        "A guided quantity is a function of the diameter. Solve it on this "
        "producer's own fibre with rb5s6s.fibre, or read it from a producer "
        "that declares the same diameter.")
