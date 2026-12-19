"""Oscilloscope models (resolution modes, record lengths) used by the digital twin."""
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
    correlates_neighbors: bool  # True for the FIR filter, False for the disjoint boxcar
    note: str = ""


@dataclass(frozen=True)
class Instrument:
    """An oscilloscope, with the properties the digital twin needs."""

    key: str
    model: str
    adc_bits: Optional[int]           # native converter depth, None if not printed in the manual
    max_points: int                   # longest record the export accepts
    default_points: int               # record length used by the campaign or the design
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
    adc_bits=8,                 # the manual's high-resolution table lists the fast-sweep row as
                                # "8 bits of resolution" with no averaging (manual p. 195),
                                # which is the converter depth
    max_points=64_000,          # CSV export limit measured on the bench
    default_points=2_000,       # record length of the 2025 campaign
    channels=4,
    modes={
        "raw": ResolutionMode("raw", "raw", 8.0, False),
        "hires": ResolutionMode(
            "hires", "boxcar", 12.0, False,
            "ceiling from the manual's table, reached at or above 20 us/div"),
    },
    default_mode="hires",
    provenance="Keysight InfiniiVision instrument manual",
)

LECROY = Instrument(
    key="lecroy_ws3104z",
    model="LeCroy WaveSurfer 3104z",
    adc_bits=None,              # the operator's manual does not print the native depth
    max_points=500_001,         # measured in the test files
    default_points=500_001,
    channels=4,
    modes={
        "raw": ResolutionMode("raw", "raw", 8.0, False,
                              "the design's choice; smoothing is done offline. "
                              "8.0 is assumed, because the manual does not print the "
                              "native depth"),
        "eres_1.5": ResolutionMode(
            "eres_1.5", "eres_fir", 9.5, True,
            "1.5 bits; the bandwidth is halved three times"),
        "eres_3.0": ResolutionMode(
            "eres_3.0", "eres_fir", 11.0, True,
            "top of the range, at the cost of most of the bandwidth"),
    },
    default_mode="raw",
    provenance="WaveSurfer 3000z operator manual",
)

# Oscilloscope available on loan. High resolution is decimation, a disjoint boxcar like the
# Agilent's, and the stored words are 16 bits long. Sixteen-bit words are not 16 effective
# bits, and the native depth is not printed.
RTM3004 = Instrument(
    key="rtm3004",
    model="R&S RTM3004",
    adc_bits=None,              # not printed in the manual
    max_points=80_000_000,
    default_points=5_000_000,
    channels=4,
    modes={
        "raw": ResolutionMode("raw", "raw", 8.0, False),
        "hires": ResolutionMode(
            "hires", "boxcar", 16.0, False,
            "16-bit stored words, effective depth not printed, so this is the "
            "word length and an upper bound on the resolution"),
    },
    default_mode="hires",
    provenance="RTM3000 instrument manual",
)

INSTRUMENTS: Dict[str, Instrument] = {
    i.key: i for i in (AGILENT, LECROY, RTM3004)
}


def get(key: str) -> Instrument:
    """Return the instrument registered under `key`; raise KeyError for an unknown key."""
    if key not in INSTRUMENTS:
        raise KeyError(f"unknown instrument {key!r}, have {sorted(INSTRUMENTS)}")
    return INSTRUMENTS[key]


def quantize(v: np.ndarray, step: float) -> np.ndarray:
    """Round the samples to the vertical grid of step `step` (volts).

    A step <= 0 returns the samples unchanged.
    """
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
    """Gaussian FIR kernel of the enhanced-resolution (ERes) filter, for one of the six steps
    of bit increase tabulated in the manual. The kernel is normalized to unit sum."""
    bw_nyquist, length = ERES_TABLE[float(bits_increase)]
    f3 = 0.5 * bw_nyquist                 # cycles per sample
    sigma = math.sqrt(math.log(2.0)) / (2.0 * math.pi * f3)
    n = np.arange(length, dtype=float) - (length - 1) / 2.0
    k = np.exp(-0.5 * (n / sigma) ** 2)
    return k / k.sum()


def apply_resolution_mode(v: np.ndarray, mode: ResolutionMode,
                          *, raw_per_point: int = 1) -> np.ndarray:
    """Apply the instrument's own vertical processing to the samples.

    Only the 'eres_fir' kind filters the samples with the ERes kernel; the other
    kinds return them unchanged."""
    if mode.kind != "eres_fir":
        return v
    kernel = eres_kernel(mode.bits - 8.0)
    if kernel.size <= 1:
        return v
    return np.convolve(np.asarray(v, dtype=float), kernel, mode="same")
