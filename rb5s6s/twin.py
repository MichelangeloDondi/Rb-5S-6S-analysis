"""Digital twin: the traces that an instrument would record, for either platform (vapor cell or
nanofiber)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np

from . import blackbody, constants as K, instruments as inst
from .noise import sigma_of_v

C_M_S = K.C_M_PER_S                 # defined in constants.py

# Room temperature of a laboratory nanofiber, in kelvin. It is fixed in the simulation: it is
# the environment the atoms radiate against, and the atom temperature does not enter it.
NANOFIBER_RADIATION_K = 300.0


@dataclass
class Acquisition:
    """One instrument at one set of settings, as a session would record it."""

    instrument: str = "agilent_3054a"
    mode: Optional[str] = None            # None takes the instrument default
    n_points: Optional[int] = None        # None takes the instrument default
    span_mhz: float = 60.0                # half-width for a one-peak trace
    full_scale_v: float = 1.0             # the vertical window
    peak_fraction_of_scale: float = 0.8   # where the line peak sits in it
    n_traces: int = 5
    raw_per_point: int = 1                # boxcar block size, hires only
    tau_int_samples: float = 1.0          # measured sample correlation
    quantize: bool = True

    def resolved(self) -> Tuple[inst.Instrument, inst.ResolutionMode, int]:
        """The instrument, its resolution mode and the number of points, with defaults applied."""
        ins = inst.get(self.instrument)
        mode = ins.mode(self.mode)
        n = self.n_points or ins.default_points
        if n > ins.max_points:
            raise ValueError(
                f"{ins.model} stores at most {ins.max_points} points, asked {n}")
        return ins, mode, n

    def lsb_volts(self) -> float:
        """Voltage of one digitizer step at the chosen full scale and mode."""
        ins, mode, _ = self.resolved()
        return ins.lsb_volts(self.full_scale_v, mode.name)


@dataclass
class Platform:
    """Atomic physics that differs between the two platforms."""

    name: str
    radiation_temperature_k: float
    atom_temperature_k: Optional[float] = None
    transit_fwhm_mhz: float = float("nan")
    gamma_coll_mhz: float = 0.0
    sigma_laser_mhz: float = 0.0
    gamma_l_mhz: float = 0.0
    note: str = ""

    def blackbody_shift_mhz(self) -> float:
        """Differential blackbody shift, at the radiation temperature, in MHz."""
        return blackbody.shift_hz(self.radiation_temperature_k) / 1e6


def vapor_cell(t_c: float, **kw) -> Platform:
    """Heated vapor cell: the atoms radiate against the cell they sit in."""
    kw.setdefault("transit_fwhm_mhz", float(K.transit_fwhm_from_w0(K.W0_CENTRAL_M, t_c)))
    return Platform(name="vapor_cell",
                    radiation_temperature_k=273.15 + t_c,
                    atom_temperature_k=273.15 + t_c,
                    note="radiation temperature equals the cell temperature",
                    **kw)


def nanofiber(atom_temperature_uk: float = 30.0, **kw) -> Platform:
    """Nanofiber: microkelvin atoms in a room-temperature laboratory."""
    return Platform(name="nanofiber",
                    radiation_temperature_k=NANOFIBER_RADIATION_K,
                    atom_temperature_k=atom_temperature_uk * 1e-6,
                    note=("radiation temperature is that of the room, fixed at 300 K, "
                          "while the atoms are at microkelvin. The two are "
                          "independent and the shift follows the room"),
                    **kw)


def line_positions_mhz() -> Dict[str, float]:
    """Transition-axis positions of the four peaks, in MHz, from the hyperfine structure."""
    f = {k: K.two_photon_frequency_hz(k) for k in K.PEAKS}
    ref = max(f.values())
    return {k: (v - ref) / 1e6 for k, v in f.items()}


def _profile(nu: np.ndarray, center: float, platform: Platform) -> np.ndarray:
    """Composite line profile, normalized to a peak of 1, from the package's profile routine."""
    from .linefit import _shared_profile_grid
    if not np.isfinite(platform.transit_fwhm_mhz):
        raise ValueError(f"platform {platform.name!r} carries no transit width; pass transit_fwhm_mhz "
                         f"(a vapor cell derives one from the waist)")
    g, prof = _shared_profile_grid(
        platform.gamma_coll_mhz, platform.sigma_laser_mhz,
        platform.transit_fwhm_mhz, 0.0, "gaussian", platform.gamma_l_mhz)
    pk = float(prof.max()) or 1.0
    return np.interp(nu - center, g, prof, left=0.0, right=0.0) / pk


def _correlate(x: np.ndarray, tau_int: float,
               rng: np.random.Generator) -> np.ndarray:
    """Impose a measured integrated autocorrelation time on a white sequence."""
    if tau_int <= 1.0:
        return x
    rho = (tau_int - 1.0) / (tau_int + 1.0)
    out = np.empty_like(x)
    out[0] = x[0]
    for i in range(1, x.size):
        out[i] = rho * out[i - 1] + x[i]
    return out * np.sqrt(1.0 - rho ** 2)


def acquire(platform: Platform, acq: Acquisition, *,
            detection_channel=None, halo_fraction: float = 0.0,
            kind: str = "one_peak",
            peak: str = "4154",
            amp_v: Optional[float] = None,
            noise_law: Optional[dict] = None,
            noise_frac: float = 0.004,
            baseline_v: float = 0.01,
            amp_spread: float = 0.05,
            center_jitter_mhz: float = 0.0,
            drift_mhz_per_trace: float = 0.0,
            rng: Optional[np.random.Generator] = None,
            ) -> Tuple[List[np.ndarray], List[np.ndarray], Dict]:
    """Produce the traces this instrument would store, in the form the fitter takes."""
    if rng is None:
        rng = np.random.default_rng()
    ins, mode, n_points = acq.resolved()
    pos = line_positions_mhz()

    peak_v = amp_v if amp_v is not None else (
        acq.peak_fraction_of_scale * acq.full_scale_v - baseline_v)
    bbr_mhz = platform.blackbody_shift_mhz()

    if kind == "one_peak":
        nu = np.linspace(-acq.span_mhz, acq.span_mhz, n_points)
        centers = {peak: 0.0}
        shares = {peak: 1.0}
    elif kind == "four_peak":
        lo, hi = min(pos.values()) - acq.span_mhz, max(pos.values()) + acq.span_mhz
        nu = np.linspace(lo, hi, n_points)
        centers = dict(pos)
        if detection_channel is None:
            # equal shares unless the caller supplies a brightness model, since
            # no branching ratio is available here
            shares = {k: 1.0 for k in pos}
        else:
            from . import amplitudes as _amp
            base = _amp.predicted_shares()
            shares = {k: base[k] * (1.0 + halo_fraction) for k in pos}
    else:
        raise ValueError(f"kind must be one_peak or four_peak, got {kind!r}")

    freqs, volts = [], []
    for i in range(acq.n_traces):
        drift = drift_mhz_per_trace * i
        jitter = center_jitter_mhz * rng.standard_normal() if center_jitter_mhz else 0.0
        amp = peak_v * (1.0 + amp_spread * rng.standard_normal())
        v = np.full(nu.size, baseline_v, dtype=float)
        for key, c0 in centers.items():
            # the blackbody term shifts the line, at the radiation
            # temperature of this platform and not at the atom temperature
            c = c0 - bbr_mhz + drift + jitter
            v = v + amp * shares[key] * _profile(nu, c, platform)
        if noise_law is not None:
            sig = sigma_of_v(np.clip(v - baseline_v, 0.0, None), noise_law)
        else:
            sig = noise_frac * peak_v * np.sqrt(
                np.clip(v, 0.0, None) / max(peak_v, 1e-12))
        white = rng.standard_normal(nu.size)
        v = v + sig * _correlate(white, acq.tau_int_samples, rng)
        v = inst.apply_resolution_mode(v, mode, raw_per_point=acq.raw_per_point)
        if acq.quantize:
            v = inst.quantize(v, acq.lsb_volts())
        freqs.append(nu.copy())
        volts.append(v)

    meta = {
        "instrument": ins.model,
        "mode": mode.name,
        "mode_kind": mode.kind,
        "correlates_neighbors": mode.correlates_neighbors,
        "n_points": n_points,
        "lsb_volts": acq.lsb_volts(),
        "peak_over_lsb": peak_v / acq.lsb_volts() if acq.lsb_volts() else float("inf"),
        "kind": kind,
        "platform": platform.name,
        "radiation_temperature_k": platform.radiation_temperature_k,
        "atom_temperature_k": platform.atom_temperature_k,
        "blackbody_shift_mhz": bbr_mhz,
        "tau_int_samples": acq.tau_int_samples,
    }
    return freqs, volts, meta
