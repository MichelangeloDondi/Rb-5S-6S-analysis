"""The oscilloscopes as objects the twin can acquire with."""
from __future__ import annotations

import math

from dataclasses import dataclass
from typing import Dict, Optional

import numpy as np


@dataclass(frozen=True)
class ResolutionMode:
    """One vertical-resolution setting of one instrument."""

    name: str
    kind: str                    # "raw", "boxcar" or "moving_average"
    bits: float                  # effective bits at the campaign's timebase
    correlates_neighbours: bool  # the FIR does, the disjoint boxcar does not
    note: str = ""


@dataclass(frozen=True)
class Instrument:
    """An oscilloscope, as far as the twin needs to know it."""

    key: str
    model: str
    adc_bits: Optional[int]           # native converter depth, None if unprinted
    max_points: int                   # deepest record the export tolerates
    default_points: int               # what the campaign or the design uses
    channels: int
    modes: Dict[str, ResolutionMode]
    default_mode: str
    provenance: str = ""

    def mode(self, name: Optional[str] = None) -> ResolutionMode:
        return self.modes[name or self.default_mode]

    def lsb_volts(self, full_scale_v: float, mode: Optional[str] = None) -> float:
        """The vertical step at this full scale, from the mode's bit depth."""
        return float(full_scale_v) / (2.0 ** self.mode(mode).bits)


AGILENT = Instrument(
    key="agilent_3054a",
    model="Agilent dso-x 3054a (InfiniiVision)",
    adc_bits=8,                 # printed: the hires table's fast-sweep row
                                # is "8 bits of resolution" with no averaging
                                # (manual p. 195), which is the converter
    max_points=64_000,          # the CSV export cap measured on the bench
    default_points=2_000,       # the 2025 campaign's own record
    channels=4,
    modes={
        "raw": ResolutionMode("raw", "raw", 8.0, False),
        "hires": ResolutionMode(
            "hires", "boxcar", 12.0, False,
            "ceiling from the manual's table, reached at or above 20 us/div"),
    },
    default_mode="hires",
    provenance="Keysight InfiniiVision instrument manual, local/Manuals",
)

LECROY = Instrument(
    key="lecroy_ws3104z",
    model="LeCroy WaveSurfer 3104z",
    adc_bits=None,              # the operator's manual prints no native
    max_points=500_001,         # measured in the rehearsal files
    default_points=500_001,
    channels=4,
    modes={
        "raw": ResolutionMode("raw", "raw", 8.0, False,
                              "the design's choice: smooth offline instead. "
                              "8.0 is assumed, the held manual printing no "
                              "native depth"),
        "eres_1.5": ResolutionMode(
            "eres_1.5", "eres_fir", 9.5, True,
            "1.5 bits, and it halves bandwidth three times over"),
        "eres_3.0": ResolutionMode(
            "eres_3.0", "eres_fir", 11.0, True,
            "the top of the range, at the cost of most of the bandwidth"),
    },
    default_mode="raw",
    provenance="WaveSurfer 3000z operator manual, local/Manuals",
)

# The borrowable instrument. High resolution is decimation, the same disjoint
# family as the Agilent, and the stored words go to sixteen bits. Sixteen-bit
# words are not sixteen effective bits and the native depth is not printed.
RTM3004 = Instrument(
    key="rtm3004",
    model="R&S RTM3004",
    adc_bits=None,              # the manual does not print it
    max_points=80_000_000,
    default_points=5_000_000,
    channels=4,
    modes={
        "raw": ResolutionMode("raw", "raw", 8.0, False),
        "hires": ResolutionMode(
            "hires", "boxcar", 16.0, False,
            "16-bit stored words, effective depth unprinted, so this is the "
            "word length and an upper bound on the resolution"),
    },
    default_mode="hires",
    provenance="RTM3000 instrument manual, local/Manuals",
)

INSTRUMENTS: Dict[str, Instrument] = {
    i.key: i for i in (AGILENT, LECROY, RTM3004)
}


def get(key: str) -> Instrument:
    if key not in INSTRUMENTS:
        raise KeyError(f"unknown instrument {key!r}, have {sorted(INSTRUMENTS)}")
    return INSTRUMENTS[key]


def quantise(v: np.ndarray, step: float) -> np.ndarray:
    """Round onto the vertical grid."""
    if step <= 0:
        return v
    return np.round(np.asarray(v, dtype=float) / step) * step


ERES_TABLE: Dict[float, tuple] = {
    0.5: (0.5, 2),
    1.0: (0.241, 5),
    1.5: (0.121, 10),
    2.0: (0.058, 24),
    2.5: (0.029, 51),
    3.0: (0.016, 117),
}


def eres_kernel(bits_increase: float) -> np.ndarray:
    """The ERes FIR at one of the manual's six steps."""
    bw_nyquist, length = ERES_TABLE[float(bits_increase)]
    f3 = 0.5 * bw_nyquist                 # cycles per sample
    sigma = math.sqrt(math.log(2.0)) / (2.0 * math.pi * f3)
    n = np.arange(length, dtype=float) - (length - 1) / 2.0
    k = np.exp(-0.5 * (n / sigma) ** 2)
    return k / k.sum()


def apply_resolution_mode(v: np.ndarray, mode: ResolutionMode,
                          *, raw_per_point: int = 1) -> np.ndarray:
    """What the instrument's own vertical processing does to the samples."""
    if mode.kind != "eres_fir":
        return v
    kernel = eres_kernel(mode.bits - 8.0)
    if kernel.size <= 1:
        return v
    return np.convolve(np.asarray(v, dtype=float), kernel, mode="same")
