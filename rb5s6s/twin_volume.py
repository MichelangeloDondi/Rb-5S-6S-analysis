"""Synthetic traces drawn from the atom-sampled line of volume_line.joint_spectrum, so that a fit
is tested against a simulated line that is computed independently of the fit's own line form.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import numpy as np

from .constants import DELTA_ALPHA_AU, GAMMA_NAT_HZ, RHO_RETRO
from .lineshape import aperture_onaxis_factor_actual, stark_shift_S0_mhz
from .noise import sigma_of_v
from .volume_line import N_TAU, TAU_EDGE, GaussianBeam, collection_half_window_m, joint_spectrum

__all__ = ["stark_s0_mhz", "simulated_shape", "synthetic_traces"]


def stark_s0_mhz(power_w: float, w0_m: float, rho: float = RHO_RETRO,
                 delta_alpha_au: float = DELTA_ALPHA_AU, *, clamp_floor: bool = False) -> float:
    """On-axis, aperture-corrected AC-Stark S0 (MHz) at the actual (bore-limited) focus `w0_m`.

    Equals `stark_shift_S0_mhz(power_w, w0_m, rho, delta_alpha_au) *
    aperture_onaxis_factor_actual(w0_m, clamp_floor=clamp_floor)`.
    """
    return (stark_shift_S0_mhz(float(power_w), float(w0_m), rho=float(rho),
                               delta_alpha_au=delta_alpha_au)
            * aperture_onaxis_factor_actual(float(w0_m), clamp_floor=clamp_floor))


_LINE_CACHE: Dict[tuple, np.ndarray] = {}
_LINE_CACHE_MAX = 64


def _simulated_line_cached(*, S0_mhz: float, gamma_hom_mhz: float, sigma_laser_mhz: float, beam,
                       T_C: float, half_window_m: float, n_path: int, seed: int,
                       delta_mhz: np.ndarray, n_tau: int, tau_edge: float, retro=None) -> np.ndarray:
    """`volume_line.joint_spectrum`, cached per condition and seed.

    The line is recomputed only when one of its inputs changes: not once per trace, and not
    twice for an identical design point (two forecast calls at the same condition and seed
    return the cached array).
    """
    key = (round(float(S0_mhz), 12), round(float(gamma_hom_mhz), 12),
          round(float(sigma_laser_mhz), 12), repr(beam), round(float(T_C), 9),
          round(float(half_window_m), 15), int(n_path), int(seed),
          round(float(delta_mhz[0]), 9), round(float(delta_mhz[-1]), 9), int(delta_mhz.size),
          int(n_tau), round(float(tau_edge), 9), repr(retro))
    cached = _LINE_CACHE.get(key)
    if cached is not None:
        return cached.copy()
    line = joint_spectrum(S0_mhz=S0_mhz, gamma_hom_mhz=gamma_hom_mhz, beam=beam, T_C=T_C,
                          half_window_m=half_window_m, n_path=n_path, seed=seed,
                          delta_mhz=delta_mhz, n_tau=n_tau, tau_edge=tau_edge,
                          sigma_laser_mhz=sigma_laser_mhz, retro=retro)
    if len(_LINE_CACHE) > _LINE_CACHE_MAX:
        _LINE_CACHE.clear()
    _LINE_CACHE[key] = line.copy()
    return line.copy()


def simulated_shape(*, beam, T_C: float, S0_mhz: float, gamma_hom_mhz: float,
                sigma_laser_mhz: float = 0.0, z_ratio: float = 0.6,
                span_mhz: float = 60.0, n_points: int = 2000,
                center_mhz: float = 0.0, n_path: int = 20000, seed: int = 0,
                n_tau: int = N_TAU, tau_edge: float = TAU_EDGE, retro=None,
                ) -> Tuple[np.ndarray, np.ndarray]:
    """Frequency axis and simulated line shape (peak 1) from the atom-sampled joint spectrum."""
    nu = np.linspace(-float(span_mhz), float(span_mhz), int(n_points))
    half_window_m = collection_half_window_m(beam, z_ratio)
    line = _simulated_line_cached(S0_mhz=S0_mhz, gamma_hom_mhz=gamma_hom_mhz,
                               sigma_laser_mhz=sigma_laser_mhz, beam=beam, T_C=T_C,
                               half_window_m=half_window_m, n_path=n_path, seed=seed,
                               delta_mhz=nu - center_mhz, n_tau=n_tau, tau_edge=tau_edge, retro=retro)
    peak = line.max()
    if peak <= 0.0:
        raise ValueError("twin_volume.simulated_shape: the joint line vanishes on this axis: "
                         "widen span_mhz, or check n_path/T_C/beam")
    return nu, line / peak


def synthetic_traces(*, beam, T_C: float, S0_mhz: float, gamma_hom_mhz: float,
                     sigma_laser_mhz: float = 0.0, z_ratio: float = 0.6,
                     span_mhz: float = 60.0, n_points: int = 2000, n_traces: int = 5,
                     noise: object = 0.004, amp: float = 1.0, amp_spread: float = 0.05,
                     offset: float = 0.010, offset_spread: float = 0.002,
                     center_mhz: float = 0.0, n_path: int = 20000, seed: int = 0,
                     n_tau: int = N_TAU, tau_edge: float = TAU_EDGE,
                     rng: Optional[np.random.Generator] = None,
                     registry: Optional[str] = None, retro=None,
                     ) -> Tuple[List[np.ndarray], List[np.ndarray]]:
    """Generate the traces that the instrument would record.

    The line is computed by the atom-sampled joint Monte Carlo (`volume_line.joint_spectrum`)
    with `n_path` atoms. It is not the fitter's `volume_line.JointTable` (see the module
    docstring).
    """
    from .forecast import twin_preflight
    _ex = {"natural_width", "transit", "beam_quality_m2"}
    if not isinstance(beam, GaussianBeam):
        _ex.add("bore_clipping")
    if S0_mhz > 0.0:
        _ex |= {"ac_stark_ramp", "transit_chirp"}
    if z_ratio > 0.0:
        _ex.add("axial_collection_window")
    if sigma_laser_mhz > 0.0:
        _ex.add("laser_kernel")
    if gamma_hom_mhz > GAMMA_NAT_HZ / 1e6 + 1e-12:
        _ex.add("self_broadening_vdw")
    if retro is not None:
        _ex |= retro.registry_terms()
    twin_preflight(_ex, registry, T_C=T_C)
    if rng is None:
        # the noise stream is derived from `seed` and is independent of the sampling stream of
        # the line, so a trace set is reproducible from its arguments alone
        rng = np.random.default_rng(np.random.SeedSequence([int(seed), 1]))
    nu, shape = simulated_shape(beam=beam, T_C=T_C, S0_mhz=S0_mhz, gamma_hom_mhz=gamma_hom_mhz,
                            sigma_laser_mhz=sigma_laser_mhz, z_ratio=z_ratio, span_mhz=span_mhz,
                            n_points=n_points, center_mhz=center_mhz, n_path=n_path, seed=seed,
                            n_tau=n_tau, tau_edge=tau_edge, retro=retro)

    freqs: List[np.ndarray] = []
    volts: List[np.ndarray] = []
    for i in range(int(n_traces)):
        a = float(amp) * (1.0 + float(amp_spread) * i)
        base = float(offset) + float(offset_spread) * i
        clean = a * shape + base
        w_noise = rng.standard_normal(nu.size)
        if isinstance(noise, dict):
            sig = np.asarray([sigma_of_v(v, noise) for v in clean])
            v = clean + sig * w_noise
        else:
            v = clean + float(noise) * a * w_noise
        freqs.append(nu.copy())
        volts.append(v)
    return freqs, volts
