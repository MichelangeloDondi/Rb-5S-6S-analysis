"""Digital twin: simulate an experiment that has not been built, then read its precision."""

from __future__ import annotations

import inspect
import math
from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy.special import jv

from . import blackbody, cascade, model_registry, stark, twin_volume
from .fullmodel import full_profile
from .lineshape import (composite_profile, local_ramp_density, model_profile,
                        ramp_mixture, stark_ramp)
from .linefit import (fit_condition, fitter_beam, FITTER_BEAM_KIND, GNAT_MHZ, JOINT_SEED,
                      JOINT_Z_RATIO)
from .constants import W0_CENTRAL_M
from .noise import sigma_of_v

SIMULATION_SEED = JOINT_SEED + 1
SIMULATION_N_PATH = 20000

__all__ = ["synthetic_traces", "build_simulated_trace", "forecast_precision",
           "n_eff", "external_constraint_gain", "twin_preflight"]


#: largest cell temperature and drive power of the 2025 data, which bound the regime "2025" of the model registry
T_MAX_2025_C = 130.0
P_MAX_2025_W = 0.270


def twin_preflight(executes, registry: Optional[str], *, T_C: float, power_w: float = 0.0) -> dict:
    """Check the terms a simulation executes against the model registry, before its first draw.

    The check raises an error unless the executed terms are those of the registered model or
    the simulation is declared as a study with a stated reason.
    """
    regime = "2025" if (float(T_C) <= T_MAX_2025_C + 1e-9 and float(power_w) <= P_MAX_2025_W + 1e-9) else "campaign"
    executes = set(executes)
    if registry is None:
        return model_registry.preflight("twin", regime, executes)
    carried = set(model_registry.carried_term_ids("twin", regime))
    why = str(registry)
    return model_registry.preflight("twin", regime, executes, scope="study",
                                    gaps={t: why for t in carried - executes},
                                    extras={t: why for t in executes - carried})


def _correlate(w: np.ndarray, tau_int: float) -> np.ndarray:
    """Filter unit-variance white noise to a given integrated correlation time."""
    if not (tau_int > 1.0):
        if tau_int < 1.0:
            raise ValueError(
                f"tau_int below one sample is not a correlation time: {tau_int}")
        return w
    a = (tau_int - 1.0) / (tau_int + 1.0)
    root = math.sqrt(1.0 - a * a)
    x = np.empty_like(w)
    x[0] = w[0]
    for i in range(1, w.size):
        x[i] = a * x[i - 1] + root * w[i]
    return x


def _traces_from_shape(nu: np.ndarray, shape: np.ndarray, *, n_traces: int, noise: object,
                       amp: float, amp_spread: float, offset: float, offset_spread: float,
                       halo_fraction: float, tau_int: Optional[float], residual_source,
                       rng: np.random.Generator) -> Tuple[List[np.ndarray], List[np.ndarray]]:
    """Return noisy synthetic traces (frequency and voltage lists) built from a normalized line
    shape.
    """
    freqs: List[np.ndarray] = []
    volts: List[np.ndarray] = []
    for i in range(int(n_traces)):
        a = float(amp) * (1.0 + float(amp_spread) * i) * (1.0 + float(halo_fraction))
        base = float(offset) + float(offset_spread) * i
        clean = a * shape + base
        _tau = (tau_int if tau_int is not None
                else (float(noise.get("tau_int", 1.0))
                      if isinstance(noise, dict) else 1.0))
        _w = (np.asarray(residual_source(rng, nu.size), float) if residual_source is not None
              else _correlate(rng.standard_normal(nu.size), _tau))
        if isinstance(noise, dict):
            sig = np.asarray([sigma_of_v(v, noise) for v in clean])
            v = clean + sig * _w
        else:
            v = clean + float(noise) * a * _w
        freqs.append(nu.copy())
        volts.append(v)
    return freqs, volts


def n_eff(n: int, tau_int: float) -> float:
    """Return the effective number of independent samples: n over the correlation time."""
    if n <= 0:
        raise ValueError(f"sample count must be positive: {n}")
    if tau_int < 1.0:
        raise ValueError(f"tau_int below one sample is not meaningful: {tau_int}")
    return n / tau_int


class SimulatedTrace(np.ndarray):
    """A synthetic trace that carries `simulation`, the dict of the settings its noiseless line was drawn at.

    The keys are `form` ("joint" or "separable"), `T_C`, `s0`, `w0_m`, `m2`,
    `z_ratio` and `transit_fwhm`, each None where the form does not read it.
    """

    simulation: Optional[Dict] = None

    def __new__(cls, values, settings: Dict):
        obj = np.asarray(values, dtype=float).view(cls)
        obj.simulation = dict(settings)
        return obj

    def __array_finalize__(self, obj):
        self.simulation = getattr(obj, "simulation", None)

    def __array_wrap__(self, arr, context=None, return_scalar=False):
        if return_scalar or np.ndim(arr) == 0:
            return np.asarray(arr)[()]
        return super().__array_wrap__(arr, context, return_scalar)

    def __array_ufunc__(self, ufunc, method, *inputs, out=None, **kwargs):
        settings_list = [x.simulation for x in inputs if isinstance(x, SimulatedTrace) and x.simulation is not None]
        arrays = sum(1 for x in inputs if isinstance(x, np.ndarray) and x.size > 1)
        base = [x.view(np.ndarray) if isinstance(x, SimulatedTrace) else x for x in inputs]
        if out is not None:
            kwargs["out"] = tuple(o.view(np.ndarray) if isinstance(o, SimulatedTrace) else o for o in out)
        result = getattr(ufunc, method)(*base, **kwargs)
        if method != "__call__" or not settings_list:
            return result
        settings = dict(settings_list[0])
        if arrays > 1:
            settings["post_draw"] = True

        def wrap(r):
            if not isinstance(r, np.ndarray) or r.ndim == 0:
                return r
            w = r.view(SimulatedTrace)
            w.simulation = settings
            return w
        return tuple(wrap(r) for r in result) if isinstance(result, tuple) else wrap(result)

    def __reduce__(self):
        fn, args, state = super().__reduce__()
        return fn, args, (state, self.simulation)

    def __setstate__(self, state):
        nd_state, settings = state
        super().__setstate__(nd_state)
        self.simulation = settings


class SimulationFitterMismatch(ValueError):
    """Raised when the fitter settings do not describe the simulation settings of a trace."""


SIMULATION_FIT_FORM = {"joint": "joint", "separable": "separable"}
#: a declared mismatch names what it measures, in at least the minimum number of words
#: that the model registry requires for a reason
MIN_MISMATCH_REASON_WORDS = 6


def _same_value(a, b) -> bool:
    return (a is not None and b is not None
            and math.isclose(float(a), float(b), rel_tol=1e-9, abs_tol=1e-12))


def settings_disagreements(settings: Dict, *, model: str, T_C: float, s0: float, w0_m: float, m2: float,
                        z_ratio: float, transit_fwhm: float, fit_transit: bool,
                        transit_default: float, laser_kind: str = "gaussian", gamma_l: float = 0.0,
                        fit_gamma_l: bool = False) -> List[str]:
    """Return a description of each difference between the fitter settings and the simulation settings; empty if they agree."""
    if settings.get("post_draw"):
        return ["post-draw: an array was added to or multiplied into the line after the generator drew it, a change "
                "the fitter does not model"]
    form = settings.get("form")
    want = SIMULATION_FIT_FORM.get(form)
    if want is None:
        return [f"the form {form!r} of the simulation is not known to this check ({sorted(SIMULATION_FIT_FORM)})"]
    out: List[str] = []
    same_form = model == want
    if not same_form:
        out.append(f"form: the simulation uses the {form} line and the fitter uses model={model!r}; the matching choice "
                   f"is model={want!r}")
    if settings.get("T_C") is not None and not _same_value(settings["T_C"], T_C):
        out.append(f"temperature: the simulation is at {settings['T_C']} C and the fit at {T_C} C")
    if not _same_value(settings.get("s0", 0.0), s0):
        out.append(f"shift: S0 is {settings.get('s0')} MHz in the simulation and {s0} MHz in the fit")
    if settings.get("laser_kind", "gaussian") != laser_kind:
        out.append(f"laser kernel: {settings.get('laser_kind')!r} in the simulation and {laser_kind!r} in the fit")
    if not fit_gamma_l and not _same_value(settings.get("gamma_l", 0.0), gamma_l):
        out.append(f"gas width: the simulation has a Lorentzian of {settings.get('gamma_l')} MHz and the fit holds "
                   f"{gamma_l} MHz fixed")
    if same_form and form == "joint":
        if settings.get("beam") != FITTER_BEAM_KIND:
            out.append(f"beam: the simulation uses the {settings.get('beam')!r} beam and the table of the fitter uses the "
                       f"{FITTER_BEAM_KIND!r} one")
        for key, fitv in (("w0_m", w0_m), ("m2", m2), ("z_ratio", z_ratio)):
            if not _same_value(settings.get(key), fitv):
                out.append(f"{key}: {settings.get(key)} in the simulation and {fitv} in the fit")
        if not _same_value(transit_fwhm, transit_default):
            out.append(f"transit: {transit_fwhm} MHz was passed to the joint fitter, which never reads it (the "
                       "table's transit is the ensemble's at the waist and temperature); pass none, or study a "
                       "transit with model='separable' on both sides")
    elif same_form and not fit_transit and not _same_value(settings.get("transit_fwhm"), transit_fwhm):
        out.append(f"transit: the transit width is {settings.get('transit_fwhm')} MHz in the simulation and the fit holds "
                   f"{transit_fwhm} MHz")
    return out


def _kind(msg: str) -> str:
    return msg.split(":", 1)[0].strip()


def check_simulation_fit(volts, *, where: str, reason: Optional[Dict[str, str]], **fit) -> List[str]:
    """Raise `SimulationFitterMismatch` unless every trace in `volts` carries simulation settings that the fitter
    settings `fit` describe (see `settings_disagreements`).
    """
    settings_list = [getattr(v, "simulation", None) for v in volts]
    bare = sum(w is None for w in settings_list)
    if bare:
        raise SimulationFitterMismatch(
            f"{where}: {bare} of {len(settings_list)} traces carry no simulation settings. A simulated trace comes from `synthetic_traces` "
            "or `build_simulated_trace`, which tag it; an operation that drops the tag (`np.asarray`, `np.interp`, "
            "`np.concatenate`) is re-tagged with `SimulatedTrace(values, trace.simulation)`. A real trace goes to "
            "`linefit.fit_condition`, never here.")
    seen, msgs = set(), []
    for w in settings_list:
        key = tuple(sorted(w.items()))
        if key not in seen:
            seen.add(key)
            msgs += settings_disagreements(w, **fit)
    if not msgs:
        return []
    if reason is not None and not isinstance(reason, dict):
        raise SimulationFitterMismatch(f"{where}: mismatch_reason is keyed by the disagreement it admits "
                                  f"(a dict of kind to reason), not {type(reason).__name__}")
    reason = reason or {}
    unadmitted = [m for m in msgs if len(str(reason.get(_kind(m), "")).split()) < MIN_MISMATCH_REASON_WORDS]
    if not unadmitted:
        return msgs
    raise SimulationFitterMismatch(
        f"{where}: the fitter settings differ from the simulation settings of these traces:\n  - "
        + "\n  - ".join(unadmitted)
        + f"\nFit with the settings of the simulation, or declare mismatch_reason={{kind: reason}} naming each "
        f"kind ({', '.join(sorted({_kind(m) for m in unadmitted}))}) in at least {MIN_MISMATCH_REASON_WORDS} words "
        "saying what the mismatch measures.")


def _defaults(fn) -> Dict:
    return {k: p.default for k, p in inspect.signature(fn).parameters.items()
            if p.default is not inspect.Parameter.empty}


def fit_simulated(freqs, volts, *, mismatch_reason: Optional[Dict[str, str]] = None, **fit_kw) -> Dict:
    """Run `linefit.fit_condition` on synthetic traces after `check_simulation_fit`.

    The check compares the traces with the fitter settings, whose defaults are read from the
    signature of the fitter.
    """
    if "T_C" not in fit_kw:
        raise TypeError("fit_simulated: T_C is required, as linefit.fit_condition requires it")
    d = _defaults(fit_condition)
    kw = {**d, **fit_kw}
    check_simulation_fit(volts, where="fit_simulated", reason=mismatch_reason, model=kw["model"], T_C=kw["T_C"],
                    s0=kw["s0"], w0_m=kw["w0_m"], m2=kw["m2"], z_ratio=kw["z_ratio"],
                    transit_fwhm=kw["transit_fwhm"], fit_transit=kw["fit_transit"],
                    transit_default=d["transit_fwhm"], laser_kind=kw["laser_kind"], gamma_l=kw["gamma_l"],
                    fit_gamma_l=kw["fit_gamma_l"])
    return fit_condition(freqs, volts, **fit_kw)


def fit_simulated_beta(conditions: List[Dict], *, mismatch_reason: Optional[Dict[str, str]] = None,
                   **beta_kw) -> Dict:
    """Run `beta.fit_beta_self` on synthetic conditions after `check_simulation_fit`.

    The check is applied to the traces of every condition at the temperature of that condition.
    """
    from .beta import fit_beta_self
    from .linefit import transit_fwhm_at_T
    d = _defaults(fit_beta_self)
    kw = {**d, **beta_kw}
    for cond in conditions:
        if kw["model"] == "joint":
            tr, tr_default = kw["transit_ref_mhz"], d["transit_ref_mhz"]
        else:
            tr = tr_default = transit_fwhm_at_T(cond["T_C"], kw["transit_ref_mhz"], kw["T_ref_C"])
        check_simulation_fit(cond["volts"], where=f"fit_simulated_beta at {cond['T_C']} C", reason=mismatch_reason,
                        model=kw["model"], T_C=cond["T_C"], s0=0.0, w0_m=kw["w0_m"], m2=kw["m2"],
                        z_ratio=kw["z_ratio"], transit_fwhm=tr, fit_transit=kw["fit_transit"],
                        transit_default=tr_default, laser_kind=kw["laser_kind"], gamma_l=kw["gamma_l"],
                        fit_gamma_l=kw["fit_gamma_l"])
    return fit_beta_self(conditions, **beta_kw)


def synthetic_traces(gamma_coll: float, sigma_laser: float, transit_fwhm: float,
                     *, span_mhz: float = 60.0, n_points: int = 2000,
                     n_traces: int = 5, noise: object = 0.004,
                     amp: float = 1.0, amp_spread: float = 0.05,
                     offset: float = 0.010, offset_spread: float = 0.002,
                     center_mhz: float = 0.0,
                     laser_kind: str = "gaussian", gamma_l: float = 0.0,
                     tau_int: Optional[float] = None,
                     s0: float = 0.0, halo_fraction: float = 0.0,
                     rng: Optional[np.random.Generator] = None,
                     residual_source=None,
                     model: str = "joint", T_C: Optional[float] = None,
                     w0_m: float = W0_CENTRAL_M, m2: float = 1.0,
                     z_ratio: float = JOINT_Z_RATIO, n_path: int = SIMULATION_N_PATH,
                     seed: int = SIMULATION_SEED, registry: Optional[str] = None,
                     ) -> Tuple[List[np.ndarray], List[np.ndarray]]:
    """Generate the traces that the instrument would record for this line."""
    if model not in ("joint", "separable"):
        raise ValueError(f"synthetic_traces: model must be 'joint' or 'separable', "
                         f"got {model!r}")
    if T_C is None:
        if model == "joint":
            raise ValueError("synthetic_traces(model='joint') needs T_C: pass the temperature that the fit "
                             "uses, so that the simulation and the fit refer to the same condition")
        T_C = 110.0
    _ex = {"natural_width", "transit"}
    if s0 > 0.0:
        _ex.add("ac_stark_ramp")
    if gamma_coll > 0.0:
        _ex.add("self_broadening_vdw")
    if sigma_laser > 0.0:
        _ex.add("laser_kernel")
    if halo_fraction > 0.0:
        _ex.add("radiation_trapping")
    if model == "joint":
        _ex |= {"beam_quality_m2", "bore_clipping"}
        if s0 > 0.0:
            _ex.add("transit_chirp")
        if z_ratio > 0.0:
            _ex.add("axial_collection_window")
    twin_preflight(_ex, registry, T_C=T_C)
    if model == "joint":
        beam = fitter_beam(float(w0_m), float(m2))
        _lorentz_laser = laser_kind != "gaussian"
        homog = (GNAT_MHZ + max(gamma_coll, 0.0) + max(gamma_l, 0.0)
                + (max(sigma_laser, 0.0) if _lorentz_laser else 0.0))
        sigma_for_line = 0.0 if _lorentz_laser else max(sigma_laser, 0.0)
        if rng is None:
            # The generator is seeded from the arguments, never from system entropy, so a
            # trace set is reproducible from its arguments alone.
            rng = np.random.default_rng(np.random.SeedSequence([int(seed), 1]))
        nu, shape = twin_volume.simulated_shape(
            beam=beam, T_C=T_C, S0_mhz=s0, gamma_hom_mhz=homog,
            sigma_laser_mhz=sigma_for_line, z_ratio=z_ratio, span_mhz=span_mhz,
            n_points=n_points, center_mhz=center_mhz, n_path=n_path, seed=seed)
        freqs, volts = _traces_from_shape(nu, shape, n_traces=n_traces, noise=noise, amp=amp,
                                          amp_spread=amp_spread, offset=offset,
                                          offset_spread=offset_spread, halo_fraction=halo_fraction,
                                          tau_int=tau_int, residual_source=residual_source, rng=rng)
        _settings = {"form": "joint", "T_C": float(T_C), "s0": float(s0), "w0_m": float(w0_m), "m2": float(m2),
                  "z_ratio": float(z_ratio), "transit_fwhm": None, "laser_kind": laser_kind,
                  "gamma_l": float(gamma_l), "halo_fraction": float(halo_fraction), "beam": FITTER_BEAM_KIND}
        return freqs, [SimulatedTrace(v, _settings) for v in volts]
    if rng is None:
        rng = np.random.default_rng()
    nu = np.linspace(-span_mhz, span_mhz, n_points)
    if s0 > 0.0:
        # model_profile includes lineshape.stark_ramp, so the 2/3 S0 pull and the skew
        # come from the library, and the side of the ramp is lineshape.RAMP_SIDE.
        shape = model_profile(nu - center_mhz, gamma_coll=gamma_coll,
                              sigma_laser_fwhm=sigma_laser,
                              transit_fwhm=transit_fwhm, s0=s0,
                              laser_kind=laser_kind, gamma_l=gamma_l)
    else:
        grid, prof = composite_profile(gamma_coll, sigma_laser, transit_fwhm,
                                       laser_kind, gamma_l=gamma_l)
        shape = np.interp(nu - center_mhz, grid, prof, left=0.0, right=0.0)
    peak = shape.max()
    if peak <= 0.0:
        raise ValueError("the composite profile vanished on this axis: widen "
                         "span_mhz or check the widths")
    shape = shape / peak

    freqs, volts = _traces_from_shape(nu, shape, n_traces=n_traces, noise=noise, amp=amp,
                                      amp_spread=amp_spread, offset=offset, offset_spread=offset_spread,
                                      halo_fraction=halo_fraction, tau_int=tau_int,
                                      residual_source=residual_source, rng=rng)
    _settings = {"form": "separable", "T_C": None, "s0": float(s0), "w0_m": None, "m2": None,
              "z_ratio": None, "transit_fwhm": float(transit_fwhm), "laser_kind": laser_kind,
              "gamma_l": float(gamma_l), "halo_fraction": float(halo_fraction)}
    return freqs, [SimulatedTrace(v, _settings) for v in volts]


def build_simulated_trace(power_w: float, kappa: float, t_c: float,
                     order_idx: int, n_rungs: int,
                     rng: np.random.Generator, layers: Dict, *,
                     positions: Dict[str, float], shares: Dict[str, float],
                     gamma_coll: float, sigma_laser_fwhm: float,
                     transit_fwhm: float, power_max_w: float,
                     cycles_at_max: float, drift_mhz_total: float,
                     noise_frac_bright: float, adc_levels: int,
                     range_headroom: float = 1.25,
                     halo_fraction: float = 0.0,
                     gamma_l: float = 0.0,
                     laser_kind: str = "gaussian",
                     resolve_shift: bool = False,
                     tooth_of: Optional[Dict[str, str]] = None,
                     offset: float = 0.01,
                     range_anchor: str = "global",
                     grid_span: Optional[Tuple[float, float]] = None,
                     z_ratio: Optional[float] = None,
                     fringe_density: Optional[Tuple[np.ndarray, np.ndarray]] = None,
                     t_bbr_k: Optional[float] = None,
                     pedestal_height_frac: float = 0.0,
                     retro_tilt_rad: float = 0.0,
                     m2: float = 1.0,
                     tau_int: float = 1.0,
                     baseline_tilt_sigma: float = 0.0,
                     noise_floor_v: float = 0.0,
                     w0_m: Optional[float] = None,
                     omega_mhz: Optional[float] = None,
                     registry: Optional[str] = None,
                     model: str = "separable",
                     ) -> Tuple[np.ndarray, np.ndarray, Dict]:
    """Return one campaign trace: every peak in `positions`, on one vertical range."""
    _ex = {"natural_width", "transit"}
    # The window passed by the caller, before the separable path folds M2 into it. The joint
    # branch carries M2 in the beam itself, so it reads this value and M2 is counted once.
    _z_ratio_arg = z_ratio
    if sigma_laser_fwhm > 0.0:
        _ex.add("laser_kernel")
    if gamma_coll > 0.0:
        _ex.add("self_broadening_vdw")
    if layers["stark"] and kappa * power_w > 0.0:
        _ex.add("ac_stark_ramp")
    if layers["saturation"]:
        _ex.add("saturation")
    if layers["cascade"]:
        _ex |= {"depletion_cascade", "hyperfine_pumping"}
    if layers["bbr"]:
        _ex.add("blackbody")
    if halo_fraction > 0.0:
        _ex.add("radiation_trapping")
    if (z_ratio is not None and float(z_ratio) > 0.0) or float(m2) != 1.0:
        _ex |= {"axial_collection_window", "beam_quality_m2"}
    if fringe_density is not None:
        _ex.add("fringe_tail")
    if pedestal_height_frac > 0.0:
        _ex.add("doppler_pedestal")
    if retro_tilt_rad > 0.0:
        _ex.add("retro_tilt")
    if model not in ("separable", "joint"):
        raise ValueError(f"build_simulated_trace: model must be 'separable' or 'joint', got {model!r}")
    if model == "joint":
        _unc = [n for n, on in (("pedestal_height_frac", pedestal_height_frac > 0.0),
                                ("retro_tilt_rad", retro_tilt_rad > 0.0),
                                ("omega_mhz", omega_mhz is not None),
                                ("fringe_density", fringe_density is not None)) if on]
        if _unc:
            raise ValueError(f"build_simulated_trace(model='joint') does not include {', '.join(_unc)}: the "
                             "trajectory-resolved line has no such term")
        _ex |= {"beam_quality_m2", "axial_collection_window", "bore_clipping"}
        if layers["stark"] and kappa * power_w > 0.0:
            _ex.add("transit_chirp")
    twin_preflight(_ex, registry, T_C=t_c, power_w=power_w)
    if grid_span is None:
        nu = np.linspace(min(positions.values()) - 60.0, 60.0, 6000)
    else:
        lo, hi = float(grid_span[0]), float(grid_span[1])
        nu = np.linspace(lo, hi, int(round((hi - lo) / (120.0 / 5999))) + 1)
    s0 = kappa * power_w
    if float(m2) != 1.0:
        if w0_m is None:
            raise ValueError("m2 != 1 needs w0_m: beam quality reaches the line "
                             "only through the collection ratio, which needs a waist")
        from . import constants as _K
        z_ratio = float(m2) * (_K.collection_z_ratio(w0_m=float(w0_m))
                               if z_ratio is None else z_ratio)
    if z_ratio is None and fringe_density is None:
        profile = stark_ramp
    else:
        if fringe_density is None:
            _xg = np.linspace(0.0, 1.0, 4001)      # blue-side support
            _gx = local_ramp_density(_xg)
        else:
            _xg, _gx = fringe_density
        _zr = 0.0 if z_ratio is None else float(z_ratio)

        _memo: Dict = {}

        def profile(nu_, s0_, _xg=_xg, _gx=_gx, _zr=_zr, _memo=_memo):
            # One evaluation per (shift, grid): the peaks of a trace share the shift and the
            # profile grid, so the mixture is computed once.
            key = (float(s0_), nu_.shape[0], float(nu_[0]), float(nu_[1] - nu_[0]))
            if key not in _memo:
                _memo[key] = ramp_mixture(nu_, s0_, _zr, _xg, _gx)
            return _memo[key]
    p_rel = (power_w / power_max_w)

    v = np.zeros_like(nu)
    truth_amps = {}
    for peak, share in shares.items():
        amp = share * p_rel ** 2                      # two-photon: signal ~ P^2
        amp *= (1.0 + halo_fraction)                  # trapped-light halo, flat in nu
        # The teeth of an EOM comb are the same physical line excited through different
        # photon pairs, so a tooth keyed "4192@+12.5" looks up its cascade and saturation
        # under "4192". Without a map the key is used unchanged.
        phys = (tooth_of or {}).get(peak, peak)
        rate = 1.0
        if tooth_of is not None:
            own = sum(s for q, s in shares.items()
                      if (tooth_of or {}).get(q, q) == phys)
            if own > 0.0:
                rate = share / own
        if layers["cascade"]:
            # Depletion counts cycles, so a weak tooth accumulates fewer of them than the
            # whole line.
            amp *= cascade.amplitude_factor(phys, cycles_at_max * p_rel * rate)
        gamma = gamma_coll
        if layers["saturation"]:
            gamma = gamma + stark.companion_gamma_mhz(s0 * float(np.sqrt(rate)), phys)
        center = positions[peak]
        if layers["bbr"]:
            t_rad_k = 273.15 + t_c if t_bbr_k is None else float(t_bbr_k)
            center += -blackbody.shift_hz(t_rad_k) / 1e6
        if layers["drift"]:
            center += drift_mhz_total * (order_idx / max(n_rungs - 1, 1) - 0.5)
        _prof = full_profile
        _extra = dict(pedestal_height_frac=pedestal_height_frac,
                      retro_tilt_rad=retro_tilt_rad, T_C=t_c,
                      peak=peak, m2=m2, w0_m=w0_m)
        if omega_mhz is not None:
            if layers.get("saturation"):
                raise ValueError(
                    "omega_mhz and layers['saturation'] both add the "
                    "saturation companion, which double counts it. Pass "
                    "omega_mhz with the layer off to parameterize the "
                    "companion by the Rabi frequency, or leave omega_mhz "
                    "as None so that the layer uses the light shift.")
            _extra["omega_mhz"] = float(omega_mhz) * float(np.sqrt(rate))
        if model == "joint":
            _lor = laser_kind != "gaussian"
            _hom = (GNAT_MHZ + max(gamma, 0.0) + max(gamma_l, 0.0)
                    + (max(sigma_laser_fwhm, 0.0) if _lor else 0.0))
            _span = float(np.max(np.abs(nu - center))) + 1.0
            _gx, _gs = twin_volume.simulated_shape(
                beam=fitter_beam(float(W0_CENTRAL_M if w0_m is None else w0_m), float(m2)), T_C=float(t_c),
                S0_mhz=(s0 if layers["stark"] else 0.0), gamma_hom_mhz=_hom,
                sigma_laser_mhz=(0.0 if _lor else max(sigma_laser_fwhm, 0.0)),
                z_ratio=(JOINT_Z_RATIO if _z_ratio_arg is None else float(_z_ratio_arg)), span_mhz=_span,
                n_points=int(round(2.0 * _span / 0.02)) + 1, center_mhz=0.0, n_path=SIMULATION_N_PATH, seed=SIMULATION_SEED)
            shape = np.interp(nu - center, _gx, _gs, left=0.0, right=0.0)
            v += amp * (shape / shape.max())
            truth_amps[peak] = amp
            continue
        shape = _prof(nu - center,
                              gamma_coll=gamma,
                              sigma_laser_fwhm=sigma_laser_fwhm,
                              transit_fwhm=transit_fwhm,
                              gamma_l=gamma_l,
                              laser_kind=laser_kind,
                              profile=profile,
                              resolve_shift=resolve_shift,
                              s0=(s0 if layers["stark"] else 0.0), **_extra)
        v += amp * (shape / shape.max())
        truth_amps[peak] = amp
    v += offset                                        # detector offset
    if range_anchor == "per_rung":
        bright_peak = max(shares.values()) * p_rel ** 2 + offset
    elif range_anchor == "global":
        bright_peak = max(shares.values()) + offset
    else:
        raise ValueError(f"unknown range_anchor {range_anchor!r}")
    sigma = np.hypot(
        noise_frac_bright * np.sqrt(np.clip(v, 0.0, None) * bright_peak),
        float(noise_floor_v))
    v = v + sigma * _correlate(rng.standard_normal(nu.size), tau_int)
    if baseline_tilt_sigma:
        _ramp = np.linspace(-0.5, 0.5, nu.size)
        v = v + baseline_tilt_sigma * noise_frac_bright * bright_peak * _ramp
    if layers["quantize"]:
        step = range_headroom * bright_peak / adc_levels
        v = np.round(v / step) * step
    _s0w = float(s0 if layers["stark"] else 0.0)
    if model == "joint":
        _settings = {"form": "joint", "T_C": float(t_c), "s0": _s0w,
                  "w0_m": float(W0_CENTRAL_M if w0_m is None else w0_m), "m2": float(m2),
                  "z_ratio": float(JOINT_Z_RATIO if _z_ratio_arg is None else _z_ratio_arg), "transit_fwhm": None,
                  "laser_kind": laser_kind, "gamma_l": float(gamma_l), "halo_fraction": float(halo_fraction),
                  "beam": FITTER_BEAM_KIND}
    else:
        _settings = {"form": "separable", "T_C": float(t_c), "s0": _s0w,
                  "w0_m": None if w0_m is None else float(w0_m), "m2": float(m2),
                  "z_ratio": None if z_ratio is None else float(z_ratio), "transit_fwhm": float(transit_fwhm),
                  "laser_kind": laser_kind, "gamma_l": float(gamma_l), "halo_fraction": float(halo_fraction)}
    return nu, SimulatedTrace(v, _settings), truth_amps


def _one_trial(truth: Dict, design: Dict, rng: np.random.Generator) -> Dict:
    s0 = float(truth.get("s0", 0.0))
    model = design.get("model", "joint")
    T_C = design.get("T_C", 130.0)
    w0_m = design.get("w0_m", W0_CENTRAL_M)
    m2 = design.get("m2", 1.0)
    freqs, volts = synthetic_traces(
        truth["gamma_coll"], truth["sigma_laser"], truth["transit_fwhm"],
        span_mhz=design.get("span_mhz", 60.0),
        n_points=design.get("n_points", 2000),
        n_traces=design.get("n_traces", 5),
        noise=design.get("noise", 0.004),
        amp=design.get("amp", 1.0),
        s0=s0, model=model, T_C=T_C, w0_m=w0_m, m2=m2,
        rng=rng, registry=design.get("registry"))
    fit_kw = dict(T_C=T_C, s0=float(design.get("fit_s0", s0)), law=design.get("law"), model=model,
                  w0_m=w0_m, m2=m2)
    if model == "separable":
        fit_kw["transit_fwhm"] = truth["transit_fwhm"]
    return fit_simulated(freqs, volts, mismatch_reason=(
        {"shift": "design['fit_s0'] gives the fit a light shift different from the simulated one, which measures what "
                   "omitting or mis-sizing the ramp costs the widths"} if "fit_s0" in design else None), **fit_kw)


def forecast_precision(truth: Dict, design: Dict, *, n_trials: int = 8,
                       seed: int = 0, scalings: bool = True,
                       return_trials: bool = False, registry: Optional[str] = None) -> Dict:
    """Simulate `n_trials` datasets of a design, fit each, and return the medians of the fit uncertainties.

    With `return_trials` the fitted collisional width, its uncertainty and the width correlation of every
    dataset are returned as well.
    """
    if registry is not None:
        design = {**design, "registry": registry}
    rng = np.random.default_rng(seed)
    trials = [_one_trial(truth, design, rng) for _ in range(n_trials)]

    def med(key: str) -> float:
        vals = [t[key] for t in trials if key in t and np.isfinite(t[key])]
        return float(np.median(vals)) if vals else float("nan")

    out: Dict = {
        "gamma_coll_err": med("gamma_coll_err"),
        **({"gamma_coll_trials":
            [t.get("gamma_coll", float("nan")) for t in trials],
            "gamma_coll_err_trials":
            [t.get("gamma_coll_err", float("nan")) for t in trials],
            "corr_laser_coll_trials":
            [t.get("corr_laser_coll", float("nan")) for t in trials]}
           if return_trials else {}),
        "sigma_laser_err": med("sigma_laser_err"),
        "corr_laser_coll": med("corr_laser_coll"),
        "chi2_red": med("chi2_red"),
        "n_trials": n_trials,
        "assumptions": (
            "truth as stated, design as stated, noise model as stated, "
            "transit width held fixed at its true value, and the two-photon "
            "SNR arithmetic (signal ~ P^2, shot noise ~ P) for the power "
            "scaling"),
    }

    if scalings:
        base = out["gamma_coll_err"]
        scaled: Dict[str, float] = {}
        for label, mod in (
            ("power_x2", {"amp": design.get("amp", 1.0) * 4.0,
                          "noise": _scaled_noise(design, 0.5)}),
            ("repeats_x2", {"n_traces": design.get("n_traces", 5) * 2}),
            ("points_x2", {"n_points": design.get("n_points", 2000) * 2}),
        ):
            d2 = dict(design)
            d2.update(mod)
            rng2 = np.random.default_rng(seed + 1)
            t2 = [_one_trial(truth, d2, rng2) for _ in range(max(4, n_trials // 2))]
            vals = [t["gamma_coll_err"] for t in t2 if np.isfinite(t.get("gamma_coll_err", np.nan))]
            scaled[label] = float(np.median(vals)) / base if vals and base else float("nan")
        out["gamma_coll_err_ratio"] = scaled
    return out


def _scaled_noise(design: Dict, factor: float) -> object:
    noise = design.get("noise", 0.004)
    if isinstance(noise, dict):
        return noise
    return float(noise) * factor


def comb_tooth_weights(two_beta, n_orders=8, drive_hz=None, retro_delay_s=None):
    """Return the two-photon comb tooth weights, in the zero-delay limit and beyond it."""
    s = np.arange(n_orders)
    if drive_hz is None and retro_delay_s is None:
        return jv(s, two_beta) ** 2
    if drive_hz is None or retro_delay_s is None:
        raise ValueError("give both drive_hz and retro_delay_s, or neither")
    lo, hi = retro_delay_s
    tau = np.linspace(lo, hi, 2001)
    eff = two_beta * np.cos(np.pi * drive_hz * tau)
    return np.array([float(np.mean(jv(k, eff) ** 2)) for k in s])


def external_constraint_gain(correlation: float) -> float:
    """Return the factor by which fixing one parameter of a correlated pair reduces the error
    of the other.
    """
    if not -1.0 < correlation < 1.0:
        raise ValueError(f"correlation must lie strictly inside (-1, 1): {correlation}")
    return math.sqrt(1.0 - correlation ** 2)
