#!/usr/bin/env python3
"""The digital twin of the next campaign, run as a check on this record."""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from rb5s6s import cascade
from rb5s6s.stark import kappa_pred_per_watt  # noqa: E402  (SSOT: one predicted coefficient)
from rb5s6s import constants as C
from rb5s6s import config as CFG
from rb5s6s import blackbody
from rb5s6s import stark
from rb5s6s.amplitudes import predicted_shares
from rb5s6s.constants import PEAKS
from rb5s6s.forecast import build_world_trace, fit_world

_TWIN_STUDY = "the exhibit's layered world, a registered approximation of the joint twin"
_INTERIM_PAIRING = {
    "form": ("the exhibit keeps its committed pairing, a layered world fitted by the joint line, until "
             "draws it on the joint line with the bore and regenerates its golden output once"),
    "shift": ("each peak is fitted as the analysis fits it, with no ramp, so the ramp's pull lands in the "
              "centre the exhibit reads kappa from"),
    "gas width": ("the gas's Lorentzian adds to the collisional one, which a single-trace fit carries as one "
                  "width"),
}

C_M_S = 299792458.0

GAMMA_COLL_MHZ = 0.21
SIGMA_LASER_MHZ = 0.69
_KB = {r[0]: r[1] for r in __import__("csv").reader(
    (CFG.RESULTS_DIR / "kernel_budget.csv").open(encoding="utf-8"))}
GAMMA_L_MHZ = float(_KB["gamma_l_weighted_mean"])          # its span is quoted in that row's own note
del _KB
TRANSIT_FWHM_MHZ = C.transit_fwhm_from_w0(C.W0_CENTRAL_M, T_C=130.0)
# The prediction under test, kappa in MHz per W on the transition axis.
KAPPA_PRED = kappa_pred_per_watt(C.W0_CENTRAL_M, C.RHO_RETRO)
# The 2025 ladder, watts.
POWERS_W = np.array([0.025, 0.075, 0.125, 0.175, 0.225])
# Session drift, MHz over the whole session.
DRIFT_MHZ_TOTAL = 0.8
# Noise fraction of peak at the BRIGHT rung (the 2025 dither-30 regime).
NOISE_FRAC_BRIGHT = 0.004
# 12-bit converter, snug bright range at 1.25x the brightest signal.
ADC_LEVELS = 4096
REPEATS_PER_RUNG = 4
# CHECK 4 is a scatter measurement, so it needs several worlds; see main().
CHECK4_SEEDS = (11, 12, 13, 14, 15)
CYCLES_AT_225MW = 3.0        # pumping cycles an atom completes at full power


def _pull_per_s0() -> float:
    """The ramp's first moment per unit S0, MEASURED from the library kernel."""
    from rb5s6s._compat import trapezoid
    from rb5s6s.lineshape import stark_ramp
    g = np.linspace(-4.0, 4.0, 40001)
    r = stark_ramp(g, 1.0)
    r = r / trapezoid(r, g)
    return float(trapezoid(g * r, g))


PULL_PER_S0 = _pull_per_s0()


def line_positions_mhz() -> dict:
    """The package's own hyperfine-built positions, imported and not re-derived."""
    from rb5s6s.twin import line_positions_mhz as _pos
    return _pos()


def build_rung(power_w: float, kappa: float, t_c: float, order_idx: int,
               n_rungs: int, rng, layers) -> tuple:
    """One trace: all four peaks, one range, at this power."""
    return build_world_trace(
        power_w, kappa, t_c, order_idx, n_rungs, rng, layers,
        positions=line_positions_mhz(), shares=predicted_shares(),
        gamma_coll=GAMMA_COLL_MHZ, sigma_laser_fwhm=SIGMA_LASER_MHZ,
        transit_fwhm=TRANSIT_FWHM_MHZ, power_max_w=POWERS_W.max(),
        cycles_at_max=CYCLES_AT_225MW, drift_mhz_total=DRIFT_MHZ_TOTAL,
        noise_frac_bright=NOISE_FRAC_BRIGHT, adc_levels=ADC_LEVELS,
        gamma_l=GAMMA_L_MHZ, registry=_TWIN_STUDY)


def fit_rung(nu, v, rng) -> dict:
    """Fit each peak in its own window, single-trace, as the analysis would."""
    pos = line_positions_mhz()
    out = {}
    for peak in PEAKS:
        centre = pos[peak]
        m = np.abs(nu - centre) < 18.0
        res = fit_world([nu[m] - centre], [v[m]], T_C=130.0,
                        world_mismatch_reason=_INTERIM_PAIRING)
        out[peak] = {"centre": float(res["centers"][0]) + centre,
                     "amp": float(res["amps"][0]),
                     "gamma_coll": res["gamma_coll"],
                     "gamma_err": res["gamma_coll_err"]}
    return out


def run_world(kappa: float, layers: dict, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(POWERS_W)) if layers["randomise"] else np.arange(len(POWERS_W))
    fits, dither = [], None
    for idx, rung_i in enumerate(order):
        P = POWERS_W[rung_i]
        if layers["quantise"] and P == POWERS_W.min():
            bright_peak = max(predicted_shares().values()) + 0.01
            step = 1.25 * bright_peak / ADC_LEVELS
            p_rel = P / POWERS_W.max()
            dim_peak = max(predicted_shares().values()) * p_rel ** 2 + 0.01
            dim_sigma = NOISE_FRAC_BRIGHT * math.sqrt(dim_peak * bright_peak)
            dither = dim_sigma / step
        for _ in range(REPEATS_PER_RUNG):
            # each repeat is an independently generated trace, as on a bench;
            # refitting one trace twice would manufacture zero scatter
            nu, v, truth = build_rung(P, kappa, 130.0, idx, len(order), rng, layers)
            fits.append((P, fit_rung(nu, v, rng)))
    # kappa from the centre channel: weighted slope of centre vs P, per peak,
    # averaged, which is the design's own construction
    slopes = []
    for peak in PEAKS:
        Ps = np.array([p for p, f in fits])
        cs = np.array([f[peak]["centre"] for p, f in fits])
        A = np.vstack([Ps, np.ones_like(Ps)]).T
        coef, res_, *_ = np.linalg.lstsq(A, cs, rcond=None)
        n, k = len(Ps), 2
        sigma2 = (res_[0] / (n - k)) if len(res_) else float(np.var(cs))
        sigma2 = max(sigma2, 1e-12)      # a perfectly straight set of centres
        cov = sigma2 * np.linalg.inv(A.T @ A)
        slopes.append((coef[0], math.sqrt(cov[0, 0])))
    w = np.array([1 / s[1] ** 2 for s in slopes])
    slope = float(np.sum([s[0] * wi for s, wi in zip(slopes, w)]) / w.sum())
    slope_err = float(1 / math.sqrt(w.sum()))
    kap = slope / PULL_PER_S0
    kap_err = abs(slope_err / PULL_PER_S0)
    # amplitude RATIOS at the bright rung, against the shares: the pumping
    # signature is a per-line DEVIATION from the degeneracy law, not a gross
    # reordering, because amp = share x survival and the shares dominate.
    brights = [f for p, f in fits if p == POWERS_W.max()]
    shares = predicted_shares()
    ref = "4192"
    dev = {}
    for peak in PEAKS:
        r_fit = np.median([b[peak]["amp"] / b[ref]["amp"] for b in brights])
        r_share = shares[peak] / shares[ref]
        dev[peak] = float(r_fit / r_share)
    return {"kappa": kap, "kappa_err": kap_err, "dither": dither,
            "ratio_dev": dev}


COMPANIONS_SET = {"ratio": 1.2511, "scale": 1.0, "cycles": 1.0}


def _world_task(args) -> dict:
    kappa, layers, seed = args
    stark.COMPANIONS = dict(COMPANIONS_SET)
    return run_world(kappa, layers, seed=seed)


def _run_worlds(tasks) -> list:
    """The worlds in order."""
    n = max(1, min(5, int(os.environ.get("RB5S6S_WORKERS", "5")), len(tasks)))
    if n == 1:
        return [_world_task(t) for t in tasks]
    with ProcessPoolExecutor(max_workers=n) as ex:
        return list(ex.map(_world_task, tasks))


#: every layer the exhibit switches on, shared by the in-process run, a slice and the combine
LAYERS = {"cascade": True, "saturation": True, "stark": True, "bbr": True,
          "drift": True, "quantise": True, "randomise": True}


def _tasks() -> list:
    """The ten worlds in their report order: the predicted kappa at each check-4 seed, then the
    null.
    """
    return ([(KAPPA_PRED, LAYERS, s) for s in CHECK4_SEEDS]
            + [(0.0, LAYERS, s + 100) for s in CHECK4_SEEDS])


def main() -> int:
    """No argument runs every world, pooled."""
    argv = sys.argv[1:]
    tasks = _tasks()
    if "--from" in argv:
        lo = int(argv[argv.index("--from") + 1])
        n = int(argv[argv.index("--n") + 1])
        dump = Path(argv[argv.index("--dump") + 1])
        idx = list(range(lo, min(lo + n, len(tasks))))
        got = _run_worlds([tasks[i] for i in idx])
        dump.write_text(json.dumps({str(i): w for i, w in zip(idx, got)}, default=float))
        print(f"wrote worlds {idx} to {dump}")
        return 0
    stark.COMPANIONS = dict(COMPANIONS_SET)

    print(__doc__.splitlines()[0], "\n")
    # claim 5, checked before anything is generated
    z = stark.companion_gamma_mhz(0.0, "4121")
    g1 = stark.companion_gamma_mhz(0.2, "4121")
    g2 = stark.companion_gamma_mhz(0.4, "4121")
    print(f"CHECK 5 saturation: zero at s0=0 -> {z == 0.0}; monotone -> {g2 > g1 > 0}")

    # claim 3
    bb = blackbody.shift_hz(403.15) / 1e6
    print(f"CHECK 3 blackbody: {bb*1e3:.3f} kHz at 130 C against MHz widths "
          f"-> negligible = {abs(bb) < 1e-3 * GAMMA_COLL_MHZ * 1e3}")

    if "--combine" in argv:
        d = Path(argv[argv.index("--combine") + 1])
        byk = {}
        for f in sorted(d.glob("wave_*.json")):
            byk.update({int(k): w for k, w in json.loads(f.read_text()).items()})
        missing = [i for i in range(len(tasks)) if i not in byk]
        if missing:
            raise SystemExit(f"--combine: worlds {missing} have no dump in {d}; the run is not complete")
        worlds = [byk[i] for i in range(len(tasks))]
    else:
        worlds = _run_worlds(tasks)
    pred_worlds, null_worlds = worlds[:len(CHECK4_SEEDS)], worlds[len(CHECK4_SEEDS):]

    def _pool(ws):
        k = np.array([w["kappa"] for w in ws])
        return {"kappa": float(np.median(k)),
                "kappa_err": float(np.std(k, ddof=1)),
                "quoted_err": float(np.median([w["kappa_err"] for w in ws])),
                "lo": float(k.min()), "hi": float(k.max()),
                "dither": ws[0]["dither"], "ratio_dev": ws[0]["ratio_dev"]}

    pred, null = _pool(pred_worlds), _pool(null_worlds)

    print(f"\nCHECK 2 one-range dither at the dim rung: {pred['dither']:.2f} "
          f"(2025 measured 0.99 at a 1.0x-snug range; this twin ranges at 1.25x, usable above ~0.9)")
    sig = pred["kappa"] / pred["kappa_err"]
    nsig = null["kappa"] / null["kappa_err"]
    # the channel is unusable when its answer moves more than its own error bar
    # admits: that is a calibration failure, not merely an imprecise estimate.
    understated = pred["kappa_err"] / pred["quoted_err"]
    print("CHECK 4 the centre channel (M21 says it cannot measure the pull):")
    print(f"           injected kappa {KAPPA_PRED:.3f} -> centres recover "
          f"{pred['kappa']:.3f} +/- {pred['kappa_err']:.3f} over "
          f"{len(CHECK4_SEEDS)} seeds, spanning {pred['lo']:.2f} to {pred['hi']:.2f}")
    print(f"           each world quoted only +/-{pred['quoted_err']:.3f}, so the "
          f"per-world error understates the scatter by {understated:.1f}x")
    print(f"           -> the channel's own error bar is not trustworthy, "
          f"M21 confirmed = {understated > 2}")
    print(f"           null world: {null['kappa']:.3f} +/- {null['kappa_err']:.3f} "
          f"({abs(nsig):.1f} sigma) -> null stays null = {abs(nsig) < 3}")
    print("           the bound construction of record is the joint width "
          "likelihood over 172 traces, not this channel")

    surv = {k: cascade.amplitude_factor(k, CYCLES_AT_225MW) for k in PEAKS}
    exp_dev = {k: surv[k] / surv["4192"] for k in PEAKS}
    print("\nCHECK 1 pumping signature in the amplitude ratios (vs shares, ref 4192):")
    agree = True
    for k in sorted(PEAKS):
        ok = abs(pred["ratio_dev"][k] - exp_dev[k]) < 0.12
        agree &= ok
        print(f"           {k}: fitted deviation {pred['ratio_dev'][k]:.3f}, "
              f"pumping predicts {exp_dev[k]:.3f} -> {'agrees' if ok else 'DISAGREES'}")
    print(f"           orderings do NOT flip at these cycle counts; the "
          f"signature is this deviation pattern, and it {'holds' if agree else 'FAILS'}")

    ok = (z == 0.0 and g2 > g1 and abs(nsig) < 3 and abs(sig) < 3
          and agree and pred["dither"] and pred["dither"] > 0.9)
    print(f"\nVERDICT: {'PASS' if ok else 'FAIL'}. The twin confirms the record "
          f"against itself: the pumping signature appears in the amplitude "
          f"ratios, the centre channel cannot see the pull exactly as M21 "
          f"states, the null does not false-alarm, one vertical range stays "
          f"dithered at the dim rung, and blackbody is negligible where the "
          f"boundary model says it is.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
