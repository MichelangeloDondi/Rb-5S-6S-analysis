"""Monte Carlo of atom trajectories through the excitation beam, written to results/kernel_mc.csv.

For one node (waist w0, beam quality factor M2, retro-reflection ratio rho, temperature T and
power P) the script samples the atoms that cross the beam in steady state and computes nine
readings. Each reading compares the Monte Carlo with what the line model of the package uses at
that node. The table holds the readings of every node, the widening of the transit kernel by
depletion, the shift of the line shares and the excitation cycles per crossing.

Sampling. Atoms are uniform in the collected column (axial position z over the collection
half-window). The impact parameter b is uniform out to a cut at that z, which is the line measure
of an isotropic gas. The beam radius is w(z) and the Rayleigh range is z_R = pi w0^2 / (M2 lambda).
Transverse speeds follow the two-dimensional Maxwellian and each chord is weighted by its
crossing flux. Every atom enters with the thermal hyperfine populations: the wall relaxes F
between crossings and the gas-phase refill is much slower than a transit. Along its chord an atom
sees u(t) = I(t) / I0, the local two-photon rate G(P u) with saturation and optical pumping
(`platforms.excitation_rate_per_atom`, tabulated once per node), the light shift S0 u(t), and the
population N of its driven hyperfine state. N obeys dN/dt = -q G N, where q is the probability
that the cascade ends in the other hyperfine state (`cascade.BRANCHING_F`). The standing wave
enters through rho in the shift and in the Doppler-free rate. The per-atom line is Gaussian in
frequency with the width of the chord. Depletion reweights atoms and does not reshape the pulse.

Readings (tolerances in `rb5s6s.kernel_validation.READINGS`):
  transit_fwhm_rel         FWHM of the flux-weighted kernel against `constants.transit_fwhm_from_w0`
                           with the axial width of the beam (`beam_field.clipped_transit_fwhm_mhz`)
  transit_shape_rel        kernel against the two-sided exponential at its own FWHM
  ramp_mu2_rel, ramp_mu3_rel
                           variance and third central moment of the rate-weighted instantaneous
                           shift, against the model's ramp at the saturation of the node
                           (`beam_field.shift_moments`); the weak-field Monte Carlo and the
                           movement of mu3 when the chord grid is halved are stored beside them
  amplitude_power_law_abs  d ln A / d ln P with saturation and depletion, against the model law
                           P^2 times `cascade.amplitude_factor` at the on-axis cycles
  shares_abs               shares of the four lines (thermal population times the surviving
                           signal of each line) against `amplitudes.predicted_shares` times the
                           model factor
  depleted_line_abs        depleted kernel after the natural Lorentzian, on the line with the
                           largest widening, against the cusp at the bare width times the fitted
                           widening, peak-normalized
  joint_shape_abs, joint_moment_sigma_abs
                           the joint line of shift and transit of a random subsample of the atoms
                           against `volume_line.JointTable` at the same conditions (weak field,
                           natural width only): the largest difference of the two peak-normalized
                           lines, and the worst deviation of mu2, mu3, mu4 over the windows
                           `rb5s6s.windows.VALIDATION` in standard deviations of the measured noise

Usage:
  python scripts/run_kernel_mc.py                       all nodes, about 3 min per node on one core
  python scripts/run_kernel_mc.py --workers 8 --resume-dir DIR
  python scripts/run_kernel_mc.py --node W0 T P         one node, compared with the table
  python scripts/run_kernel_mc.py --limit-check | --self-test
Writes results/kernel_mc.csv (path set by RB5S6S_RESULTS_DIR).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import csv
import dataclasses
import json
import math
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rb5s6s.config import RESULTS_DIR as _RESULTS_DIR  # noqa: E402
from rb5s6s import constants as K                                   # noqa: E402
from rb5s6s import beam_field as BF                                 # noqa: E402
from rb5s6s import fullmodel as FM                                  # noqa: E402
from rb5s6s import kernel_validation as KV                          # noqa: E402
from rb5s6s import lineshape                                        # noqa: E402
from rb5s6s import linefit                                          # noqa: E402
from rb5s6s import volume_line as VL                                # noqa: E402
from rb5s6s._compat import trapezoid                                # noqa: E402
from rb5s6s.amplitudes import predicted_shares                      # noqa: E402
from rb5s6s.cascade import BRANCHING_F, amplitude_factor            # noqa: E402
from rb5s6s.moments import windowed_moments                         # noqa: E402
from rb5s6s.noise import load_noise_model, sigma_of_v               # noqa: E402
from rb5s6s.platforms import PLATFORMS, excitation_rate_per_atom    # noqa: E402
from rb5s6s.volume_line import JointTable                           # noqa: E402
from rb5s6s.volume_line import N_TAU as VL_N_TAU, TAU_EDGE as VL_TAU_EDGE   # noqa: E402
from rb5s6s.windows import VALIDATION as JOINT_WINDOWS_MHZ              # noqa: E402

# ---- nodes of the table (all at M2 = 1 and rho = 0.94) ----------------------------------------
# Waists in um. Each waist is run at the (temperature in C, power in mW) conditions of the 2025
# dataset.
WAISTS_UM = (41.0, 41.2, 41.4, 42.0, 42.5, 43.0, 43.5, 44.0, 44.5,
             46.0, 48.0, 50.0, 52.0, 54.0, 56.0, 58.0)
CONDITIONS = ((70, 225), (90, 225), (110, 225), (130, 25), (130, 75), (130, 90), (130, 125),
              (130, 175), (130, 180), (130, 225), (130, 270))
# Two waists are extended to powers above the dataset.
HIGH_POWER_WAISTS_UM = (41.0, 42.0)
HIGH_POWER_CONDITIONS = ((70, 500), (90, 500), (110, 500), (130, 350), (130, 500))
# One further node at 45 um.
EXTRA_NODES = ((45.0, 130, 225),)
M2_TABLE = 1.0
RHO_TABLE = 0.94

# ---- numerics of the sampler ------------------------------------------------------------------
N_ATOMS = 400_000
B_CUT = 3.0                   # Gaussian beam: impact parameters out to three beam radii
TAIL_FRACTION = 0.20          # share of the impact parameters drawn from the uniform component
B_CUT_CLIPPED = 8.0           # clipped beam: the rings fall as a power of the radius, so 2.4e-4 of
                              # the two-photon weight lies past three radii (2.3e-16 for a Gaussian)
                              # and the cut is the one of `beam_field.shift_moments`
TAU_EDGE = 3.0                # chord half-length in units of w/v
N_TAU = 41                    # points along the chord; the grid movement uses half of them
POWER_STEP = 0.05             # relative step of the central difference for d ln A / d ln P

# ---- joint-line reading -----------------------------------------------------------------------
# The transit kernel and the ramp are validated separately by the readings above. The joint-line
# reading validates their joint line. A random subsample of the sampled atoms is run through the
# per-atom recipe of `volume_line.joint_spectrum`, and the result is compared with
# `volume_line.JointTable`. Binned (histogram) versions of the joint line did not converge: the
# transit time scale w/v is heavily skewed, with 99.9999 percent of the flux weight in the lowest
# one percent of its range, and the two-time correlation of an atom is not linear in its cell mean.
# A random subsample is unbiased. Its scatter against a 200000-atom reference is 0.002 to 0.011
# of the peak for 500 to 8000 atoms.
JOINT_HALF_SPAN_MHZ = 40.0     # as volume_line.HOMOG_MARGIN_MHZ: wider than the largest window
JOINT_N_FREQ = 4001
JOINT_N_PATH = 4000            # atoms in the subsample and in the table build
JOINT_S0_GRID_N = 9            # S0 points of the table: the interpolation error at the node's S0 is
                               # 0.2 percent of the peak, against 2.8 for a two-point grid
JOINT_SD_REPS = 8              # noisy replicas that give the standard deviation of each moment
JOINT_NOISE_COND = dict(role="p_sweep", peak="4207", temperature_C=130.0, power_mW=225.0)

NOTE_READING = "value of the Monte Carlo (mc) and value of the line model (model) at this node"
NOTE_WIDENING = ("transit width fitted to the kernel of the atoms that remain after depletion, combined "
                 "with the natural Lorentzian, relative to the width without depletion, minus one")
NOTE_FWHM = ("FWHM of the transit kernel of the atoms that remain after depletion, relative to the FWHM "
             "without depletion, minus one")
NOTE_SHARES = ("largest change of the share of one hyperfine line between the thermal populations and "
               "the depleted ones")
NOTE_CYCLES_AXIS = "excitation cycles of an atom that crosses the beam axis at the mean transverse speed"
NOTE_CYCLES_MEAN = "excitation cycles averaged over all chords with the flux weight"
TABLE_COLUMNS = ["node", "quantity", "mc", "model", "unit", "verdict", "note", "n_atoms", "seed",
                 "status"]
SECONDS_PER_NODE = 180.0


def _rate_table(P_W: float, w0_m: float, T_C: float, rho: float, n: int = 240):
    """Tabulate G(P_local) on a log grid of local powers, with saturation.

    Below the grid the rate is quadratic in the power (weak field), which is the limit at the
    foot of the table.
    """
    plat = dataclasses.replace(PLATFORMS["cell_130C"], w0_m=w0_m, temperature_k=T_C + 273.15)
    p = np.geomspace(P_W * 1e-5, P_W, n)
    g = np.array([excitation_rate_per_atom(float(x), plat, rho=rho) for x in p])
    return np.log(p), np.log(np.maximum(g, 1e-300))


def _rate(logp_tab, logg_tab, p_local):
    lp = np.log(np.maximum(p_local, 1e-300))
    out = np.exp(np.interp(lp, logp_tab, logg_tab))
    low = lp < logp_tab[0]
    if np.any(low):
        out[low] = np.exp(logg_tab[0] + 2.0 * (lp[low] - logp_tab[0]))
    return out


# ---- beam -------------------------------------------------------------------------------------
# The beam is a clipped Gaussian: the input beam passes the fixed 3 mm bore, and a node names the
# waist of the focus. The input radius that gives that focus is found by bisection on
# `ClippedBeam.actual_focus_m()`. The input radii below are the range of the tabulated field; they
# give foci of 94.9 to 40.9 um, down to the diffraction floor of the bore (40.85 um) that no input
# radius reaches.
_BEAM_CACHE: dict = {}
W_IN_LO_M, W_IN_HI_M = 0.50e-3, 14.0e-3


class _GaussianBeam:
    """Diffracting Gaussian beam with the two calls the sampler uses, w(z) and u(r, z)."""

    def __init__(self, w0_m: float, m2: float):
        self.w0_m, self.m2 = float(w0_m), float(m2)
        self.z_R = math.pi * self.w0_m ** 2 / (self.m2 * K.LAMBDA_LASER_M)

    def w(self, z_m, clamp=False):
        return self.w0_m * np.sqrt(1.0 + (np.asarray(z_m, float) / self.z_R) ** 2)

    def u(self, r_m, z_m, clamp=False):
        w = self.w(z_m)
        return (self.w0_m / w) ** 2 * np.exp(-2.0 * np.asarray(r_m, float) ** 2 / w ** 2)


def _beam_for(w0_m: float, m2: float):
    """Return (beam, note) for a clipped beam whose actual focus is `w0_m`.

    Where no input radius gives that focus, the beam is a diffracting Gaussian and the note says
    so.
    """
    key = (round(float(w0_m), 12), round(float(m2), 6))
    if key in _BEAM_CACHE:
        return _BEAM_CACHE[key]
    try:
        f_lo = float(BF.ClippedBeam(w_in_m=W_IN_LO_M, m2=m2).actual_focus_m())   # widest focus
        f_hi = float(BF.ClippedBeam(w_in_m=W_IN_HI_M, m2=m2).actual_focus_m())   # bore floor
    except Exception as exc:                       # an M2 that the field cannot carry
        out = (_GaussianBeam(w0_m, m2), f"gaussian: the clipped beam cannot be computed for this node ({exc})")
        _BEAM_CACHE[key] = out
        return out
    if not (f_hi <= w0_m <= f_lo):
        side = ("below the smallest focus of the clipped beam" if w0_m < f_hi
                else "above the largest focus of the clipped beam")
        out = (_GaussianBeam(w0_m, m2),
               f"gaussian: {w0_m * 1e6:.2f} um is {side} ({f_hi * 1e6:.2f} to {f_lo * 1e6:.2f} um)")
        _BEAM_CACHE[key] = out
        return out
    lo, hi = W_IN_LO_M, W_IN_HI_M                  # the focus decreases with the input radius
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if float(BF.ClippedBeam(w_in_m=mid, m2=m2).actual_focus_m()) > w0_m:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-9:
            break
    w_in = 0.5 * (lo + hi)
    beam = BF.ClippedBeam(w_in_m=w_in, m2=m2)
    out = (beam, f"clipped: w_in {w_in * 1e3:.4f} mm gives focus {beam.actual_focus_m() * 1e6:.3f} um")
    _BEAM_CACHE[key] = out
    return out


def _sample(rng, n, w0_m, m2, T_C, half_window_m, beam=None):
    """Draw n atoms. Returns the beam radius at each atom's z, the speed v, the peak of the chord
    u_b, the weight of the crossing flux, the impact parameter b and the axial position z."""
    sv = math.sqrt(K.K_B_J_PER_K * (T_C + 273.15) / K.M_RB87_KG)
    if beam is None:
        beam, _ = _beam_for(w0_m, m2)
    z0 = rng.uniform(-half_window_m, half_window_m, n) if half_window_m > 0 else np.zeros(n)
    w = np.asarray(beam.w(z0, clamp=True), float)
    # The chords of a uniform isotropic gas are uniform in the impact parameter (the line measure
    # db dphi), not in its area.
    #
    # Proposal for b. For a Gaussian beam b is drawn from the half-normal exp(-4 b^2 / w^2) and
    # the uniform measure is restored with the weight w exp(+4 b^2 / w^2). The two-photon rate
    # carries exp(-4 b^2 / w^2) and cancels it, so the weights are flat. Behind a bore the rate
    # falls as a power, the cancellation fails and the weight diverges (exp(36) at three radii).
    # For a clipped beam 20 percent of the draws therefore come from a uniform component over the
    # same support and the weight is one over the mixture density, which is bounded.
    r_max = (B_CUT if isinstance(beam, _GaussianBeam) else B_CUT_CLIPPED) * w
    sig_b = w / (2.0 * math.sqrt(2.0))
    if isinstance(beam, _GaussianBeam):
        # The Gaussian branch does not draw the mixture selector, so its random stream and its
        # weights equal those of `volume_line.sample_atoms`.
        b = np.minimum(np.abs(rng.normal(0.0, 1.0, n)) * sig_b, r_max)
        imp_b = w * np.exp(4.0 * b ** 2 / w ** 2)
    else:
        pick = rng.random(n) < TAIL_FRACTION
        b = np.where(pick, rng.random(n) * r_max,
                     np.minimum(np.abs(rng.normal(0.0, 1.0, n)) * sig_b, r_max))
        p_core = math.sqrt(2.0 / math.pi) / sig_b * np.exp(-0.5 * (b / sig_b) ** 2)
        imp_b = 1.0 / ((1.0 - TAIL_FRACTION) * p_core + TAIL_FRACTION / r_max)
    # Importance sampling of the speed. The kernel weights a chord by its flux times its area over
    # its width, one power of the speed below the Rayleigh density. Drawn from the Maxwellian and
    # weighted by 1/v, the weights have a logarithmically divergent variance. The speed is drawn
    # from the target density, the half-normal exp(-v^2 / 2 sigma^2), and the factor v is carried
    # in `flux_len`.
    v = np.maximum(np.abs(rng.normal(0.0, sv, n)), 1e-9 * sv)
    u_b = np.clip(np.asarray(beam.u(b, z0, clamp=True), float), 0.0, None)  # peak of the chord
    flux_len = v * imp_b * v      # crossing flux, weight of the impact parameter, weight of the speed
    return w, v, u_b, flux_len, b, z0


def _chord(P_W, u_b, w, v, tab, n_tau, q=0.0, weak=False, beam=None, b=None, z0=None):
    """Along the chord: the rate G(t), the population N(t) and the time step. Arrays (atoms, tau)."""
    tau = np.linspace(-TAU_EDGE, TAU_EDGE, n_tau)
    if beam is None or b is None:
        u = u_b[:, None] * np.exp(-2.0 * tau[None, :] ** 2)
    else:
        # At chord time t the radius is sqrt(b^2 + (v t)^2) = sqrt(b^2 + (w tau)^2), with
        # tau = v t / w. For a Gaussian beam this equals u_b exp(-2 tau^2).
        r = np.sqrt(b[:, None] ** 2 + (w[:, None] * tau[None, :]) ** 2)
        zz = np.broadcast_to(z0[:, None], r.shape)
        u = np.clip(np.asarray(beam.u(r, zz, clamp=True), float), 0.0, None)
    if weak:
        g0 = _rate(*tab, np.array([P_W * 1e-3]))[0] / (P_W * 1e-3) ** 2   # weak-field coefficient
        G = g0 * (P_W * u) ** 2
    else:
        G = _rate(*tab, P_W * u)
    dt = (w / v)[:, None] * (tau[1] - tau[0])
    if q > 0.0:
        cum = np.cumsum(0.5 * (G[:, 1:] + G[:, :-1]) * dt, axis=1)
        N = np.exp(-q * np.concatenate([np.zeros((G.shape[0], 1)), cum], axis=1))
    else:
        N = np.ones_like(G)
    return G, N, dt, u


def _kernel(nu_mhz, weights, w, v):
    """Line shape of the ensemble, peak-normalized.

    Each chord contributes its area (its excitations per unit time) times a unit-area Gaussian
    whose peak goes as w/v. Weighting a unit-peak Gaussian by the area instead gives a cusp that is
    too wide by one power of the speed.
    """
    weights = weights * w / v
    kcoef = w ** 2 / (4.0 * v ** 2)
    f = np.asarray(nu_mhz, float) * 1e6
    L = np.array([np.sum(weights * np.exp(-(2.0 * math.pi) ** 2 * x * x * kcoef)) for x in f])
    return L / L[0]


def _fwhm(nu, L):
    i = int(np.argmax(L < 0.5))
    x0, x1, y0, y1 = nu[i - 1], nu[i], L[i - 1], L[i]
    return 2.0 * (x0 + (0.5 - y0) * (x1 - x0) / (y1 - y0))


def _moments(values, weights):
    wsum = weights.sum()
    m = (weights * values).sum() / wsum
    d = values - m
    mu2 = (weights * d ** 2).sum() / wsum
    mu3 = (weights * d ** 3).sum() / wsum
    return float(m), float(mu2), float(mu3)


def _cycles_axis(tab, P_W: float, w0_m: float, T_C: float) -> float:
    """Excitation cycles per crossing on the central chord at power P_W.

    The time-integrated rate at the saturation of the node, over the crossing time at the mean
    transverse speed. The cycles come from the saturated rate, so the depletion departs from P^2
    as the rate does.
    """
    tau = np.linspace(-TAU_EDGE, TAU_EDGE, 4001)
    return float(trapezoid(_rate(*tab, P_W * np.exp(-2.0 * tau ** 2)), tau)
                 * w0_m / math.sqrt(math.pi * K.K_B_J_PER_K * (T_C + 273.15) / (2.0 * K.M_RB87_KG)))


def _joint_line(nu_mhz, s0_mhz, gamma_hom_mhz, w, v, u_b, flux_len, *,
                sign=None, n_tau=VL_N_TAU, tau_edge=VL_TAU_EDGE, beam=None, b=None, z0=None):
    """Joint line of shift and transit for the atoms passed in, peak-normalized to 1.

    The atoms are a random subsample of those drawn by `_sample`. Each atom carries its own light
    shift (`sign * s0_mhz * u_b`, with `u_b` the peak intensity factor of its chord) and its own
    two-time correlation, so the pairing of shift and transit is kept in the sum. The per-atom
    recipe is that of `volume_line.joint_spectrum`, applied through
    `volume_line.coherent_line_from_atoms`. Without a beam the chord is Gaussian, and with a beam
    the correlation follows the beam along the chord. The homogeneous width `gamma_hom_mhz` is
    applied once, after the sum over atoms, as in `volume_line.JointTable.profile`.
    """
    sign = lineshape.RAMP_SIDE if sign is None else float(sign)
    nu_mhz = np.asarray(nu_mhz, dtype=float)
    if beam is None or b is None:
        spec = VL.coherent_line_from_atoms(S0_mhz=float(s0_mhz), beam=None, w=w, v=v, u_b=u_b,
                                           flux_len=flux_len, b_m=None, z_m=None, delta_mhz=nu_mhz,
                                           n_tau=n_tau, tau_edge=tau_edge, sign=sign,
                                           chord="gaussian")
    else:
        spec = VL.coherent_line_from_atoms(S0_mhz=float(s0_mhz), beam=beam, w=w, v=v, u_b=u_b,
                                           flux_len=flux_len, b_m=b, z_m=z0, delta_mhz=nu_mhz,
                                           n_tau=n_tau, tau_edge=tau_edge, sign=sign, chord="beam")
    if gamma_hom_mhz > 0.0:
        dnu = float(nu_mhz[1] - nu_mhz[0])
        spec = np.convolve(spec, lineshape.lorentzian(nu_mhz, float(gamma_hom_mhz)), mode="same") * dnu
    peak = float(spec.max())
    return spec / peak if peak > 0.0 else spec


def _record_sd_of_moments(nu_mhz, clean, law, orders, windows, *, n_rep=JOINT_SD_REPS, seed=0):
    """Standard deviation of each windowed central moment under the measured noise.

    `n_rep` noisy copies of `clean` are drawn with the noise law of the condition
    (`sigma_of_v` at the level of the clean line, peak amplitude 1). The result is the sample
    standard deviation of `windowed_moments` over the copies. It is the unit in which the
    joint-moment reading is expressed.
    """
    rng = np.random.default_rng(seed)
    clean = np.asarray(clean, dtype=float)
    reps = {o: {w: [] for w in windows} for o in orders}
    for _ in range(int(n_rep)):
        sigma = np.asarray(sigma_of_v(np.clip(clean, 0.0, None), law), dtype=float)
        noisy = clean + sigma * rng.standard_normal(clean.shape)
        for wdw in windows:
            vals, _info = windowed_moments(nu_mhz, noisy, wdw, orders=orders, baseline=None)
            for o in orders:
                reps[o][wdw].append(vals[o])
    return {(o, wdw): float(np.std(np.asarray(reps[o][wdw]), ddof=1)) for o in orders for wdw in windows}


def run_node(w0_um, m2, rho, T_C, P_mW, *, n_atoms=N_ATOMS, half_window_m=None, seed=0, n_tau=N_TAU,
             beam_kind="clipped", joint_n_path=JOINT_N_PATH):
    """Monte Carlo of one node. Returns (readings, detail).

    `readings` maps each name of `kernel_validation.READINGS` to a dict with the Monte Carlo value
    `mc`, the model value `model` and extra fields. `detail` holds the quantities that are
    tabulated beside them. The collection half-window defaults to the one of the line model,
    z_ratio times the Rayleigh range. With `beam_kind="clipped"` a ValueError is raised where no
    clipped beam has the waist `w0_um`.
    """
    t0 = time.time()
    w0_m, P_W = w0_um * 1e-6, P_mW * 1e-3
    z_R = math.pi * w0_m ** 2 / (float(m2) * K.LAMBDA_LASER_M)
    if half_window_m is None:
        half_window_m = FM.collection_z_ratio_m2(w0_m, m2) * z_R
    zr = half_window_m / z_R
    rng = np.random.default_rng(seed)
    if beam_kind == "gaussian":
        beam, beam_note = _GaussianBeam(w0_m, m2), "gaussian: asked for by the caller"
    else:
        beam, beam_note = _beam_for(w0_m, m2)
        if beam_note.startswith("gaussian"):
            raise ValueError(f"no clipped beam for this node: {beam_note}. Choose a waist inside the "
                             f"range of the bore or use beam_kind='gaussian'.")
    w, v, u_b, flux_len, b_imp, z_imp = _sample(rng, n_atoms, w0_m, m2, T_C, half_window_m, beam=beam)
    _bk = dict(beam=beam, b=b_imp, z0=z_imp)
    tab = _rate_table(P_W, w0_m, T_C, rho)
    ref_bare = K.transit_fwhm_from_w0(w0_m, T_C, isotope=87)
    # Model width of the transit kernel, with the axial width of the beam. The correction is the
    # ratio of `effective_transit_radius` for the free-space beam and for this beam, weighted by
    # the same saturated chord rate. For a Gaussian beam the ratio is one.
    _rate_w = (lambda uu: _rate(*tab, P_W * uu))
    _ref_beam = beam if not isinstance(beam, _GaussianBeam) else None
    ref_fwhm = BF.clipped_transit_fwhm_mhz(
        w0_m, m2, T_C, isotope=87, z_ratio=zr, half_window_m=half_window_m, rate=_rate_w,
        beam=_ref_beam)
    if zr > 0 and _ref_beam is not None:
        beam_transit_corr = (BF.effective_transit_radius(_GaussianBeam(w0_m, m2), half_window_m, rate=_rate_w)
                             / BF.effective_transit_radius(_ref_beam, half_window_m, rate=_rate_w))
    else:
        beam_transit_corr = 1.0
    nu = np.linspace(0.0, 6.0 * ref_fwhm, 721)
    # --- transit kernel without depletion: the time-integrated rate weights each chord
    G, N1, dt, u = _chord(P_W, u_b, w, v, tab, n_tau, **_bk)
    sig0 = (G * dt).sum(axis=1) * flux_len
    L0 = _kernel(nu, sig0, w, v)
    fwhm_mc = _fwhm(nu, L0)
    cusp = lineshape.two_sided_exponential(nu, fwhm_mc)
    cusp = cusp / cusp[0]
    sel = nu <= 3.0 * fwhm_mc
    shape_dev = float(np.max(np.abs(L0[sel] - cusp[sel])))      # stored as 1 + dev against 1
    # --- ramp: moments of the rate-weighted instantaneous shift, saturated and weak field, and the
    # movement of mu3 when the chord grid is halved
    Gw, _, _, _ = _chord(P_W, u_b, w, v, tab, n_tau, weak=True, **_bk)
    shift = +u                                  # blue-sided shift in units of S0
    wt_sat = (G * dt) * flux_len[:, None]
    wt_weak = (Gw * dt) * flux_len[:, None]
    m_s, mu2_s, mu3_s = _moments(shift, wt_sat)
    m_w, mu2_w, mu3_w = _moments(shift, wt_weak)
    Gh, _, dth, uh = _chord(P_W, u_b, w, v, tab, (n_tau - 1) // 2 + 1, **_bk)
    shift_h = +uh                               # the same sign as the full grid (mu3 is odd)
    _, mu2_h, mu3_h = _moments(shift_h, (Gh * dth) * flux_len[:, None])
    # Model ramp: the moments of the shift distribution of this beam at the saturated rate. The
    # Gaussian-beam moments of the saturated ramp density in the axial mixture are stored beside
    # them; their difference is the effect of the bore on the ramp.
    _xg = np.linspace(0.0, 1.0, 4001)
    _gx = lineshape.saturated_ramp_density(_xg, P_W, w0_m, T_C, rho)
    mm_gauss = lineshape.ramp_mixture_moments(1.0, zr, _xg, _gx, n_photon=2)
    mm = BF.shift_moments(beam, half_window_m, rate=lambda uu: _rate(*tab, P_W * uu))
    m_ref, mu2_ref, mu3_ref = mm["mean"], mm["var"], mm["mu3"]
    # --- depletion per line: surviving signal and surviving kernel width
    per_line, dep = {}, {}
    for peak, q in BRANCHING_F.items():
        Gq, Nq, dtq, _ = _chord(P_W, u_b, w, v, tab, n_tau, q=q, **_bk)
        sig = (Gq * Nq * dtq).sum(axis=1) * flux_len
        per_line[peak] = float(sig.sum() / sig0.sum())                   # surviving signal fraction
        dep[peak] = _fwhm(nu, _kernel(nu, sig, w, v))
    cycles_axis = _cycles_axis(tab, P_W, w0_m, T_C)
    # Flux-weighted mean of the cycles per crossing, by quadrature. As a sample mean it would carry
    # the weight exp(4 b^2 / w^2), whose mean over a finite draw is set by the largest draw.
    _bq = np.linspace(0.0, B_CUT * w0_m, 241)
    _vq = np.linspace(1e-3, 4.5, 121) * math.sqrt(K.K_B_J_PER_K * (T_C + 273.15) / K.M_RB87_KG)
    _tau = np.linspace(-TAU_EDGE, TAU_EDGE, 401)
    _cyc_b = np.array([trapezoid(_rate(*tab, P_W * math.exp(-2.0 * bb ** 2 / w0_m ** 2) * np.exp(-2.0 * _tau ** 2)), _tau)
                       for bb in _bq])                                    # per unit (w/v)
    _sv = math.sqrt(K.K_B_J_PER_K * (T_C + 273.15) / K.M_RB87_KG)
    _fv = _vq * np.exp(-_vq ** 2 / (2.0 * _sv ** 2))                      # 2D Maxwellian
    _flux = _vq * _fv                                                    # crossing flux
    _cyc_v = w0_m / _vq                                                  # chord time per unit tau
    cycles_mean = float((trapezoid(_cyc_b, _bq) * trapezoid(_flux * _cyc_v, _vq))
                        / (trapezoid(np.ones_like(_bq), _bq) * trapezoid(_flux, _vq)))

    # --- local power law of the amplitude on line 4207: Monte Carlo (saturation and depletion)
    # against the model law
    def amp_at(scale, q):
        tab_s = _rate_table(P_W * scale, w0_m, T_C, rho)
        Gs, Ns, dts, _ = _chord(P_W * scale, u_b, w, v, tab_s, n_tau, q=q, **_bk)
        return float(((Gs * Ns * dts).sum(axis=1) * flux_len).sum())
    q4 = BRANCHING_F["4207"]
    a_hi, a_lo = amp_at(1.0 + POWER_STEP, q4), amp_at(1.0 - POWER_STEP, q4)
    expo_mc = math.log(a_hi / a_lo) / math.log((1.0 + POWER_STEP) / (1.0 - POWER_STEP))

    def model_amp(scale):
        # Rate over the transverse plane: with u = I / I0 the measure is du/u, so
        # A(P) = int_0^1 G(P u) du/u, with the saturation of `excitation_rate_per_atom`, times the
        # cascade factor per crossing at the on-axis cycles of the scaled power. In the weak field
        # A is proportional to P^2. The Monte Carlo adds the chord: the velocity-resolved
        # depletion and the finite crossing.
        tab_s = _rate_table(P_W * scale, w0_m, T_C, rho)
        lu = np.linspace(math.log(1e-4), 0.0, 2001)
        uu = np.exp(lu)
        a_plane = float(trapezoid(_rate(*tab_s, P_W * scale * uu), lu))          # du/u = d(ln u)
        c = _cycles_axis(tab_s, P_W * scale, w0_m, T_C)
        return a_plane * amplitude_factor("4207", c)
    expo_model = (math.log(model_amp(1.0 + POWER_STEP) / model_amp(1.0 - POWER_STEP))
                  / math.log((1.0 + POWER_STEP) / (1.0 - POWER_STEP)))
    # --- shares of the four lines
    th = predicted_shares()
    mc_sh = {p: th[p] * per_line[p] for p in th}
    z = sum(mc_sh.values())
    mc_sh = {p: x / z for p, x in mc_sh.items()}
    md_sh = {p: th[p] * amplitude_factor(p, cycles_axis) for p in th}
    z = sum(md_sh.values())
    md_sh = {p: x / z for p, x in md_sh.items()}
    shares_dev = max(abs(mc_sh[p] - md_sh[p]) for p in th)
    shares_shift = max(abs(mc_sh[p] - th[p]) for p in th)          # thermal to depleted
    # --- widening of the transit kernel by depletion, as a fit reads it
    dep_rel = {p: dep[p] / fwhm_mc - 1.0 for p in th}          # widening of the FWHM: a diagnostic
    # Depletion removes the slowest atoms, which form the core of the cusp, and leaves the wings.
    # A cusp fitted to the surviving kernel after the natural Lorentzian therefore widens far less
    # than the FWHM does. The fit carries the fitted ratio, which is computed here.
    from scipy.optimize import minimize_scalar
    nus = np.concatenate([-nu[:0:-1], nu])
    dnu = nus[1] - nus[0]
    gam = K.GAMMA_NAT_HZ / 1e6
    lor = (gam / 2) / math.pi / (nus ** 2 + (gam / 2) ** 2)
    lor /= trapezoid(lor, nus)

    def _sym(Lp):
        a = np.concatenate([Lp[:0:-1], Lp])
        return a / trapezoid(a, nus)

    def _line(a):
        c = np.convolve(a, lor, mode="same") * dnu
        return c / trapezoid(c, nus)

    def _cusp(fw):
        c = lineshape.two_sided_exponential(nus, fw)
        return c / trapezoid(c, nus)

    def _fit(target):
        return float(minimize_scalar(lambda x: float(np.sum((_line(_cusp(x)) - target) ** 2)),
                                     bounds=(0.5 * fwhm_mc, 2.0 * fwhm_mc), method="bounded").x)
    fit_bare = _fit(_line(_sym(L0)))
    dep_fit = {}
    for p in th:
        Gq, Nq, dtq, _ = _chord(P_W, u_b, w, v, tab, n_tau, q=BRANCHING_F[p], **_bk)
        Lq = _kernel(nu, (Gq * Nq * dtq).sum(axis=1) * flux_len, w, v)
        dep_fit[p] = _fit(_line(_sym(Lq))) / fit_bare - 1.0
    # Convergence of the width of the surviving kernel: the chord grid against its half.
    model_dep = {}
    for p in th:
        Gq, Nq, dtq, _ = _chord(P_W, u_b, w, v, tab, (n_tau - 1) // 2 + 1, q=BRANCHING_F[p], **_bk)
        model_dep[p] = _fwhm(nu, _kernel(nu, (Gq * Nq * dtq).sum(axis=1) * flux_len, w, v))
    # Depleted line against the fit's form. After the natural Lorentzian a core narrower than the
    # Lorentzian is mostly an amplitude, so no kernel width is the right observable. The line with
    # the largest widening is composed with the Lorentzian and compared with the cusp at the bare
    # width times the fitted ratio, composed the same way. The reading is the largest difference,
    # relative to the peak.
    worst_q = max(th, key=lambda p: dep_fit[p])
    Gq, Nq, dtq, _ = _chord(P_W, u_b, w, v, tab, n_tau, q=BRANCHING_F[worst_q], **_bk)
    Lq_line = _line(_sym(_kernel(nu, (Gq * Nq * dtq).sum(axis=1) * flux_len, w, v)))
    fit_line = _line(_cusp(fwhm_mc * (1.0 + dep_fit[worst_q])))
    dep_line_misfit = float(np.max(np.abs(fit_line - Lq_line)) / np.max(Lq_line))
    # --- joint line: a random subsample of the node's atoms against volume_line.JointTable, in the
    # weak field with the natural width only (no session width, no laser width). The shape is the
    # largest difference of the two peak-normalized lines. The moments mu2, mu3, mu4 are taken over
    # the windows `QUOTED` and each deviation is divided by the standard deviation of that moment
    # under the noise of JOINT_NOISE_COND.
    s0_mhz = lineshape.stark_shift_S0_mhz(P_W, w0_m, rho)
    gamma_hom_ref_mhz = K.GAMMA_NAT_HZ / 1e6
    nu_joint = np.linspace(-JOINT_HALF_SPAN_MHZ, JOINT_HALF_SPAN_MHZ, JOINT_N_FREQ)
    # The subsample comes from the node's own atoms. Its seed is derived from the node's seed, so
    # it is reproducible and independent of the other draws.
    n_sub = min(int(joint_n_path), w.shape[0])
    sub = np.random.default_rng(seed + 11).choice(w.shape[0], size=n_sub, replace=False)
    L_mc_joint = _joint_line(nu_joint, s0_mhz, gamma_hom_ref_mhz, w[sub], v[sub], u_b[sub], flux_len[sub],
                             beam=beam, b=b_imp[sub], z0=z_imp[sub])
    # The table has one waist node and an S0 axis that brackets the node's own shift, so the
    # bilinear interpolation of the fit is exercised. Nine S0 points keep the interpolation error
    # at 0.2 percent of the peak.
    s0_hi = max(2.0 * s0_mhz, 1e-6)
    # The table is built on the beam of the fitter (`linefit.fitter_beam`), the same clipped beam
    # in which the atoms were sampled. A Gaussian node reads its table on its own beam.
    _table_beam = ((lambda w0v: linefit.fitter_beam(float(w0v), float(m2))) if beam_kind == "clipped"
                   else (lambda w0v, _b=beam: _b))
    joint_table = JointTable.build(S0_grid=np.linspace(0.0, s0_hi, JOINT_S0_GRID_N), w0_grid=np.array([w0_m]),
                                   delta_mhz=nu_joint, m2=m2, T_C=T_C, n_path=int(joint_n_path),
                                   seed=seed, half_window_m=half_window_m, beam_factory=_table_beam)
    L_table_joint = joint_table.profile(nu_joint, s0_mhz=s0_mhz, w0_m=w0_m,
                                        gamma_hom_mhz=gamma_hom_ref_mhz, sigma_laser_mhz=0.0)
    L_table_peak = float(L_table_joint.max())
    L_table_norm = L_table_joint / L_table_peak if L_table_peak > 0.0 else L_table_joint
    joint_shape_dev = float(np.max(np.abs(L_mc_joint - L_table_norm)))
    joint_orders = (2, 3, 4)
    mu_mc = {wdw: windowed_moments(nu_joint, L_mc_joint, wdw, orders=joint_orders, baseline=None)[0]
             for wdw in JOINT_WINDOWS_MHZ}
    mu_tab = {wdw: windowed_moments(nu_joint, L_table_norm, wdw, orders=joint_orders, baseline=None)[0]
              for wdw in JOINT_WINDOWS_MHZ}
    joint_law = load_noise_model(Path(os.environ.get("RB5S6S_RESULTS_DIR", str(_RESULTS_DIR))) / "noise_model.csv",
                                 **JOINT_NOISE_COND)
    joint_sd = _record_sd_of_moments(nu_joint, L_table_norm, joint_law, joint_orders, JOINT_WINDOWS_MHZ,
                                     seed=seed + 7)
    joint_dev_sigma = {(o, wdw): abs(mu_mc[wdw][o] - mu_tab[wdw][o]) / joint_sd[(o, wdw)]
                       for wdw in JOINT_WINDOWS_MHZ for o in joint_orders}
    joint_moment_sigma = float(max(joint_dev_sigma.values()))
    joint_worst = max(joint_dev_sigma, key=joint_dev_sigma.get)
    readings = {
        "transit_fwhm_rel": {"mc": fwhm_mc, "model": ref_fwhm},
        "transit_shape_rel": {"mc": 1.0 + shape_dev, "model": 1.0},
        "ramp_mu2_rel": {"mc": mu2_s, "model": mu2_ref, "weak_field_mc": mu2_w},
        "ramp_mu3_rel": {"mc": mu3_s, "model": mu3_ref, "weak_field_mc": mu3_w,
                         "grid_movement": abs(mu3_s - mu3_h) / abs(mu3_ref)},
        "amplitude_power_law_abs": {"mc": expo_mc, "model": expo_model},
        "shares_abs": {"mc": shares_dev, "model": 0.0},
        "joint_shape_abs": {"mc": joint_shape_dev, "model": 0.0,
                            "note": "a random subsample of the node's atoms, run through the per-atom "
                                    "recipe of joint_spectrum, against volume_line.JointTable: the "
                                    "largest absolute difference of the two peak-normalized lines"},
        "joint_moment_sigma_abs": {"mc": joint_moment_sigma, "model": 0.0,
                                   "worst_at": f"mu{joint_worst[0]}@{joint_worst[1]:g}",
                                   "note": "the worst of |mu2, mu3, mu4 (atom subsample) - mu2, mu3, mu4 "
                                           "(JointTable)| over rb5s6s.windows.VALIDATION, each in standard "
                                           f"deviations of the noise at {JOINT_NOISE_COND}"},
        "depleted_line_abs": {"mc": dep_line_misfit, "model": 0.0, "line": worst_q,
                              "note": "the composed depleted line against the fit's form (the cusp at the "
                                      "bare width times the fitted ratio) composed the same way, "
                                      "peak-normalized"},
    }
    detail = {
        "node": dict(w0_um=w0_um, m2=m2, rho=rho, T_C=T_C, P_mW=P_mW), "n_atoms": n_atoms, "n_tau": n_tau,
        "half_window_m": half_window_m, "seed": seed,
        "beam_kind": beam_kind, "beam_note": beam_note, "beam_transit_corr": beam_transit_corr,
        "ramp_model_gaussian": {"mean": mm_gauss["mean"], "var": mm_gauss["var"], "mu3": mm_gauss["mu3"]},
        "beam_cost_rel": {k: (float(mm[k] / mm_gauss[k] - 1.0) if mm_gauss[k] else float("nan"))
                          for k in ("mean", "var", "mu3")},
        "cycles_on_axis": cycles_axis, "cycles_mean_over_chords": cycles_mean,
        "ramp_mean": {"mc": m_s, "weak_field_mc": m_w, "model": m_ref},
        "ramp_mu2_grid_movement": abs(mu2_s - mu2_h) / abs(mu2_ref),
        "surviving_signal_fraction": per_line, "depleted_fwhm_mhz": dep, "bare_fwhm_mhz": fwhm_mc,
        "depleted_width_convergence": {p: {"n_tau": dep[p], "halved": model_dep[p]} for p in th},
        "shares_shift_abs": shares_shift, "shares_thermal": th,
        "depletion_widening_rel": dep_fit, "depletion_fwhm_rel": dep_rel, "closed_form_bare_mhz": ref_bare,
        "z_ratio": zr,
        "shares_mc": mc_sh, "shares_model": md_sh,
        "approximation": "per-atom Gaussian pulse of the chord's own width; depletion reweights atoms "
                         "and does not reshape the pulse",
        "joint_line_detail": {
            "s0_mhz": s0_mhz, "gamma_hom_mhz": gamma_hom_ref_mhz, "windows_mhz": list(JOINT_WINDOWS_MHZ),
            "orders": list(joint_orders), "n_path": int(joint_n_path), "n_sub": int(n_sub),
            "table_s0_grid": [0.0, s0_hi], "noise_condition": JOINT_NOISE_COND,
            "moment_dev_sigma": {f"mu{o}@{wdw:g}": joint_dev_sigma[(o, wdw)]
                                 for wdw in JOINT_WINDOWS_MHZ for o in joint_orders},
            "record_sd": {f"mu{o}@{wdw:g}": joint_sd[(o, wdw)] for wdw in JOINT_WINDOWS_MHZ for o in joint_orders},
        },
        "seconds": time.time() - t0,
    }
    return readings, detail


# ---- table ------------------------------------------------------------------------------------
def all_nodes() -> list:
    """The nodes of the table as (w0_um, T_C, P_mW)."""
    nodes = [(w, T, P) for w in WAISTS_UM for (T, P) in CONDITIONS]
    nodes += [(w, T, P) for w in HIGH_POWER_WAISTS_UM for (T, P) in HIGH_POWER_CONDITIONS]
    nodes += list(EXTRA_NODES)
    return nodes


def _key(w0, T, P) -> str:
    return KV.node_key(w0, M2_TABLE, RHO_TABLE, T, P)


def _result(readings, detail) -> dict:
    """The numbers of one node that go into the table, as a plain dictionary."""
    return {
        "readings": {n: {"mc": float(r["mc"]), "model": float(r["model"]),
                         "grid_movement": r.get("grid_movement")} for n, r in readings.items()},
        "depletion_widening_rel": {k: float(x) for k, x in detail["depletion_widening_rel"].items()},
        "depletion_fwhm_rel": {k: float(x) for k, x in detail["depletion_fwhm_rel"].items()},
        "shares_shift_abs": float(detail["shares_shift_abs"]),
        "cycles_on_axis": float(detail["cycles_on_axis"]),
        "cycles_mean_over_chords": float(detail["cycles_mean_over_chords"]),
        "n_atoms": int(detail["n_atoms"]), "seed": int(detail["seed"]),
        "seconds": float(detail["seconds"]),
    }


def _table_rows(key: str, res: dict) -> list:
    """The rows of one node: nine readings, then the depletion rows, shares and cycles."""
    verdict = KV.judge(res["readings"])[0]
    tail = [res["n_atoms"], res["seed"], "DIAGNOSTIC"]
    rows = []
    for name, val in res["readings"].items():
        rows.append([key, name, f"{val['mc']:.6g}", f"{val['model']:.6g}", "", verdict, NOTE_READING] + tail)
    for line, x in res["depletion_widening_rel"].items():
        rows.append([key, f"depletion_widening_rel_{line}", f"{x:.6g}", "", "", verdict, NOTE_WIDENING] + tail)
    for line, x in res["depletion_fwhm_rel"].items():
        rows.append([key, f"depletion_fwhm_rel_{line}", f"{x:.6g}", "", "", verdict, NOTE_FWHM] + tail)
    rows.append([key, "shares_shift_abs", f"{res['shares_shift_abs']:.6g}", "", "", verdict, NOTE_SHARES] + tail)
    rows.append([key, "cycles_on_axis", f"{res['cycles_on_axis']:.6g}", "", "", verdict, NOTE_CYCLES_AXIS] + tail)
    rows.append([key, "cycles_mean_over_chords", f"{res['cycles_mean_over_chords']:.6g}", "", "",
                 verdict, NOTE_CYCLES_MEAN] + tail)
    return rows


def _summary(key: str, res: dict) -> str:
    r = res["readings"]
    verdict = KV.judge(r)[0]
    return (f"  {key}: {verdict}  transit {r['transit_fwhm_rel']['mc']:.4f}/{r['transit_fwhm_rel']['model']:.4f}  "
            f"shape {r['transit_shape_rel']['mc']:.3g}  "
            f"mu2 {r['ramp_mu2_rel']['mc']:.4f}/{r['ramp_mu2_rel']['model']:.4f}  "
            f"mu3 {r['ramp_mu3_rel']['mc']:.5f}/{r['ramp_mu3_rel']['model']:.5f}  "
            f"expo {r['amplitude_power_law_abs']['mc']:.3f}/{r['amplitude_power_law_abs']['model']:.3f}  "
            f"shares {r['shares_abs']['mc']:.4f}  line misfit {r['depleted_line_abs']['mc']:.1e}  "
            f"joint shape {r['joint_shape_abs']['mc']:.2e}  "
            f"joint moment {r['joint_moment_sigma_abs']['mc']:.3f} sd  "
            f"cycles axis {res['cycles_on_axis']:.4f} mean {res['cycles_mean_over_chords']:.4f}  "
            f"{res['seconds']:.0f} s")


def _task(args):
    """Compute one node of the table. Runs in a worker process."""
    w0, T, P, resume_dir = args
    key = _key(w0, T, P)
    if resume_dir is not None:
        f = Path(resume_dir) / f"{key}.json"
        if f.is_file():
            return key, json.loads(f.read_text()), True
    readings, detail = run_node(w0, M2_TABLE, RHO_TABLE, T, P)
    res = _result(readings, detail)
    if resume_dir is not None:
        # written under a temporary name and renamed, so an interrupted run leaves no partial file
        f = Path(resume_dir) / f"{key}.json"
        tmp = f.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(res))
        os.replace(tmp, f)
    return key, res, False


def write_table(nodes, workers: int, resume_dir) -> int:
    """Compute every node and write the table, with rows in the order of the node keys."""
    if resume_dir is not None:
        Path(resume_dir).mkdir(parents=True, exist_ok=True)
    print(f"{len(nodes)} nodes, about {SECONDS_PER_NODE / 60:.0f} min per node on one core: "
          f"about {len(nodes) * SECONDS_PER_NODE / 3600 / max(workers, 1):.1f} h on {max(workers, 1)} "
          f"process(es)", flush=True)
    jobs = [(w, T, P, resume_dir) for (w, T, P) in nodes]
    results = {}

    def _land(key, res, cached):
        results[key] = res
        print(_summary(key, res) + ("  (read from the resume directory)" if cached else ""), flush=True)

    if workers > 1 and len(jobs) > 1:
        with cf.ProcessPoolExecutor(max_workers=workers) as ex:
            for fut in cf.as_completed([ex.submit(_task, j) for j in jobs]):
                _land(*fut.result())
    else:
        for j in jobs:
            _land(*_task(j))
    out = Path(os.environ.get("RB5S6S_RESULTS_DIR", str(_RESULTS_DIR))) / "kernel_mc.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as fh:
        wr = csv.writer(fh, lineterminator="\n")
        wr.writerow(TABLE_COLUMNS)
        for key in sorted(results):
            wr.writerows(_table_rows(key, results[key]))
    print(f"wrote {out} ({len(results)} nodes)")
    return 0


def single_node(a) -> int:
    """Compute one node and print its rows beside those of the table. Writes nothing."""
    w0, T, P = a.node
    window = None if a.window_mm is None else a.window_mm * 1e-3
    readings, detail = run_node(w0, a.m2, a.rho, T, P, n_atoms=a.n_atoms, half_window_m=window,
                                seed=a.seed, beam_kind=a.beam, joint_n_path=a.joint_n_path)
    res = _result(readings, detail)
    key = KV.node_key(w0, a.m2, a.rho, T, P)
    print(_summary(key, res))
    print(f"  beam: {detail['beam_note']}")
    try:
        table = KV.load_table().get(key)
    except OSError:
        table = None
    rows = _table_rows(key, res)
    if not table:
        print(f"  node {key} is not in the table; the new values are:")
        for r in rows:
            print(f"    {r[1]:<32} {r[2]:>12} {r[3]:>12}")
        return 0
    n_same = 0
    print(f"  {'quantity':<32} {'this run':>12} {'table':>12} {'model':>12} {'table model':>12}")
    for r in rows:
        ref = table.get(r[1])
        if ref is None:
            print(f"  {r[1]:<32} {r[2]:>12} {'absent':>12}")
            continue
        same = (r[2] == ref["mc"] and r[3] == ref["model"])
        n_same += same
        print(f"  {r[1]:<32} {r[2]:>12} {ref['mc']:>12} {r[3]:>12} {ref['model']:>12}  "
              f"{'agree' if same else 'differ'}")
    print(f"  {n_same} of {len(rows)} rows agree to the six printed digits (verdict {rows[0][5]}, "
          f"table {next(iter(table.values()))['verdict']})")
    return 0


def limit_check() -> int:
    """Check the two limits: with the collection window closed and a weak drive, the sampler
    returns the closed-form cusp.

    The tolerance is the sampler noise at 100000 atoms, so the check needs that many atoms.
    """
    r, d = run_node(44.0, 1.0, 0.94, 130.0, 25.0, n_atoms=100_000, half_window_m=0.0,
                    beam_kind="gaussian")      # the closed form is the cusp of a Gaussian beam
    dev = abs(r["transit_fwhm_rel"]["mc"] - r["transit_fwhm_rel"]["model"]) / r["transit_fwhm_rel"]["model"]
    print(f"  closed window, 25 mW: FWHM mc {r['transit_fwhm_rel']['mc']:.4f} against the closed form "
          f"{r['transit_fwhm_rel']['model']:.4f} ({dev:.2%}); shape {r['transit_shape_rel']['mc']:.3g}; "
          f"ramp mu2 {r['ramp_mu2_rel']['mc']:.4f} / {r['ramp_mu2_rel']['model']:.4f}, "
          f"mu3 {r['ramp_mu3_rel']['mc']:.5f} / {r['ramp_mu3_rel']['model']:.5f}")
    ok = (dev < 0.005 and r["transit_shape_rel"]["mc"] - 1.0 < 0.01
          and abs(r["ramp_mu2_rel"]["weak_field_mc"] / r["ramp_mu2_rel"]["model"] - 1) < 0.01)
    print("run_kernel_mc: limit check", "OK" if ok else "FAIL")
    return 0 if ok else 1


def _self_test() -> int:
    """Check the joint-line code against `volume_line.joint_spectrum` on the same atoms."""
    ok = True
    # `_joint_line` applies the per-atom recipe of `volume_line.joint_spectrum` to atoms from
    # `_sample`. Both samplers draw the same atoms on one Gaussian beam, and both build the same
    # line from them.
    from rb5s6s.volume_line import GaussianBeam, joint_spectrum, sample_atoms
    beam = GaussianBeam(44.0e-6, 1.0)
    aw, av, au, af = sample_atoms(np.random.default_rng(3), 500, beam, 130.0, 0.0)
    # `_sample` also returns the impact parameter and the axial position, which `sample_atoms`
    # does not, so the comparison reads its first four values. It uses the same Gaussian beam.
    bw, bv, bu, bf, *_ = _sample(np.random.default_rng(3), 500, 44.0e-6, 1.0, 130.0, 0.0,
                                 beam=_GaussianBeam(44.0e-6, 1.0))
    same_atoms = np.allclose(aw, bw) and np.allclose(av, bv) and np.allclose(au, bu) and np.allclose(af, bf)
    nu_plant = np.linspace(-20.0, 20.0, 801)
    ref = joint_spectrum(S0_mhz=0.3, gamma_hom_mhz=0.0, beam=beam, T_C=130.0, half_window_m=0.0,
                         n_path=500, seed=3, delta_mhz=nu_plant)
    ref_n = ref / ref.max()
    mine = _joint_line(nu_plant, 0.3, 0.0, bw, bv, bu, bf)
    joint_ok = bool(same_atoms and np.allclose(mine, ref_n, atol=1e-10))
    print(f"  joint line: _sample matches volume_line.sample_atoms {same_atoms}, "
          f"_joint_line matches joint_spectrum (same atoms and seed) {joint_ok}, "
          f"max abs diff {float(np.max(np.abs(mine - ref_n))):.2e}")
    ok = ok and joint_ok
    # Read through a Gaussian beam, the line follows the beam along the chord, which equals the
    # Gaussian chord of the default branch to floating-point precision.
    gb = _GaussianBeam(44.0e-6, 1.0)
    bw2, bv2, bu2, bf2, bb2, bz2 = _sample(np.random.default_rng(5), 300, 44.0e-6, 1.0, 130.0, 2.0e-3, beam=gb)
    g_chord = _joint_line(nu_plant, 0.3, 0.0, bw2, bv2, bu2, bf2)
    b_chord = _joint_line(nu_plant, 0.3, 0.0, bw2, bv2, bu2, bf2, beam=gb, b=bb2, z0=bz2)
    chord_ok = bool(np.allclose(b_chord, g_chord, rtol=0.0, atol=1e-9))
    print(f"  joint line through the beam: the chord of the Gaussian beam equals the Gaussian chord "
          f"{chord_ok}, max abs diff {float(np.max(np.abs(b_chord - g_chord))):.2e}")
    ok = ok and chord_ok
    print("run_kernel_mc: self-test", "OK" if ok else "FAIL")
    return 0 if ok else 1


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--self-test", action="store_true", help="check the joint-line code against volume_line")
    ap.add_argument("--limit-check", action="store_true",
                    help="check that the sampler returns the closed-form cusp with the window closed and a weak drive")
    ap.add_argument("--node", nargs=3, type=float, metavar=("W0_UM", "T_C", "P_MW"),
                    help="compute one node and compare it with the table; writes nothing")
    ap.add_argument("--workers", type=int, default=1, help="processes for the full table")
    ap.add_argument("--resume-dir", default=None,
                    help="directory where each finished node is saved; nodes already there are read back")
    ap.add_argument("--n-atoms", type=int, default=N_ATOMS, help="atoms per node (--node only)")
    ap.add_argument("--seed", type=int, default=0, help="seed of the sampler (--node only)")
    ap.add_argument("--beam", choices=("clipped", "gaussian"), default="clipped",
                    help="beam of the chord (--node only)")
    ap.add_argument("--m2", type=float, default=M2_TABLE, help="beam quality factor (--node only)")
    ap.add_argument("--rho", type=float, default=RHO_TABLE, help="retro-reflection ratio (--node only)")
    ap.add_argument("--window-mm", type=float, default=None,
                    help="collected half-window in mm; default z_ratio times the Rayleigh range (--node only)")
    ap.add_argument("--joint-n-path", type=int, default=JOINT_N_PATH,
                    help="atoms in the subsample and in the table of the joint-line reading (--node only)")
    return ap


def main(argv=None) -> int:
    ap = _parser()
    a = ap.parse_args(argv)
    if a.self_test:
        return _self_test()
    if a.limit_check:
        return limit_check()
    if a.node:
        return single_node(a)
    defaults = dict(n_atoms=N_ATOMS, seed=0, beam="clipped", m2=M2_TABLE, rho=RHO_TABLE, window_mm=None,
                    joint_n_path=JOINT_N_PATH)
    changed = [k for k, v in defaults.items() if getattr(a, k) != v]
    if changed:
        ap.error(f"the table is written only at the default values; {changed} differ. "
                 f"Use --node to run one node with other values.")
    return write_table(all_nodes(), a.workers, a.resume_dir)


if __name__ == "__main__":
    sys.exit(main())
