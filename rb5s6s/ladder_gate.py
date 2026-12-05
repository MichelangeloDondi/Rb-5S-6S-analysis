"""The real traces are reachable only after the synthetic ladder has passed."""
from __future__ import annotations

import contextlib
import json
import pathlib
import time
from typing import Any, Dict, List, Optional, Sequence

ROOT = pathlib.Path(__file__).resolve().parents[1]
PREDATES_THE_GATE = {
    "run_ultra_joint.py": ("analysis", "routed at the top through real_traces and NOT in its own `_load`, which the text scan cannot see and the loader can. Routing `_load` is blocked on the closure's noiseless rung, which reads FAIL at a 0.70 per cent recovery with no noise against a 0.1 tolerance; that rung is the paydown"),
    "_m25_norulers.py": ("instrument", "a manifest slice helper for the M25 set; selects rows and fits nothing"),
    "annotate_manifest_qc.py": ("instrument", "writes the manifest's own QC columns; curation, not analysis"),
    "make_fig0_spectrum.py": ("instrument", "renders one survey spectrum; a picture and not a parameter"),
    "make_figures.py": ("instrument", "draws every committed figure from the traces and the CSVs; it renders and estimates nothing"),
    "make_qc_gallery.py": ("instrument", "the QC contact sheet; it looks at traces and concludes nothing about the atom"),
    "run_amplitude_ratios.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_amplitude_trapping.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_band_excess.py": ("instrument", "a band-excess QC statistic over the raw traces; no parameter of the atom is estimated"),
    "run_beta_self.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_commit_sweep.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_cross_arm_ratios.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_digitiser_scale.py": ("instrument", "reads the vertical step out of the traces; an instrument fact"),
    "run_drift_settling.py": ("instrument", "the lock's settling from the timestamps; an apparatus fact"),
    "run_epoch_checks.py": ("instrument", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_far_wing_level.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_fit_window_scan.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_full_dataset_fit.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_global_dataset_fit.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_global_fit.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_identifiability.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_kernel_k4.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_kernel_k8.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_laser_kernel.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_lever_crosscheck.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_linefit.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_model_ladder.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_modelform.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_moment_admission.py": ("instrument", "reads data_raw/MANIFEST.csv for a trace COUNT and calls no loader; its measurement is on the twin's own world, so it already obeys the rule"),
    "run_morning_ruler.py": ("instrument", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_power_sweep.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_power_time_sign_test.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_qc.py": ("instrument", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_quantisation_check.py": ("instrument", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_ruler.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_saturation_probe.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_stark_joint.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
    "run_timestamp_audit.py": ("instrument", "reads acquisition times; touches no lineshape"),
    "run_tooth_scatter.py": ("analysis", "ladder CLIMBED and corrected: at archive noise it under-recovers the injected excursion by about 17 per cent, coverage 1.00 at every rung, so the bound holds; the noiseless point estimate is 9 per cent off against a 1e-3 tolerance, which is what still keeps it unrouted"),
    "run_twin_completeness.py": ("instrument", "grades the TWIN against the archive and estimates no parameter of the atom; the ladder's archive rung depends on this measurement, so gating it on the ladder is circular"),
    "run_wing_check.py": ("analysis", "a committed producer predating the gate; reads the archive through the package's own ingest and was invisible to this scan until the import spelling was widened"),
}

RUNGS = ("noiseless", "low", "archive")
NOISE_SCALE = {"noiseless": 0.0, "low": 0.3, "archive": 1.0}
PROFILES = {
    "default": RUNGS,
    "moments": ("noiseless", "n01", "n03", "n10", "low", "archive", "n300"),
    "waist": RUNGS + ("n300",),
    "moment_window_bias": ("noiseless", "n001", "n003", "n01", "n03", "n10", "low", "archive"),
}
NOISE_SCALE.update({"n01": 0.01, "n03": 0.03, "n10": 0.1, "n300": 3.0, "n001": 0.001, "n003": 0.003})
REAL_GATE_RUNG = "archive"     # the rung real traces wait for, in every profile
REQUIRED = {
    "default": RUNGS,
    "waist": RUNGS,                     # real traces open on the three; the 3.0 rung is read after, never required
    "moments": ("noiseless", "n10", "archive"),
    "moment_window_bias": ("noiseless", "n01", "n10", "archive"),
}
ANALYSIS_PROFILE = {
    "ultra_joint_waist": "waist",       # the three required rungs plus the optional 3.0 (D10)
    "moment_mle": "moments", "ultra_joint_moments": "moments", "ultra_joint_treatments": "moments",
    "twin_windows": "moments", "window_surface": "moments", "odd_channel": "moments",
    "plant_moments": "moments",   # the self-test's own id
    "moment_window_bias": "moment_window_bias",   # the bias surface over window and noise
    "plant_window_bias": "moment_window_bias",    # its plant's own id
}


def profile_of(analysis_id: str) -> str:
    """The profile of an analysis id."""
    return ANALYSIS_PROFILE.get(analysis_id.split("@", 1)[0], "default")


def rungs_of(analysis_id: str) -> tuple:
    return PROFILES[profile_of(analysis_id)]


def gating_rungs(analysis_id: str) -> tuple:
    """The rungs real traces wait for: the profile's REQUIRED chain up to and including the
    archive.
    """
    r = REQUIRED[profile_of(analysis_id)]
    return r[: r.index(REAL_GATE_RUNG) + 1]


NOISELESS_TOL = 1e-3          # a noiseless recovery is arithmetic: it closes or it does not
COVER_TOL = 0.10              # two-sided: over-coverage is an inflated bar, as bad as under
LEVEL_TOL = 1.30              # a rung's injected noise against the record's own: a FACTOR check
SPECTRUM_TOL = 1.60           # and its SHAPE: a rung at the right level may still be the wrong noise
CHI2_BAND = (0.8, 1.3)        # the gage's own band
MIN_REALISATIONS = 8          # the fewest realisations a coverage can be read on (halves of four)
RESOLVE_SE = 2.0              # a coverage is RESOLVED when this many binomial standard errors fit inside COVER_TOL


def coverage_resolved_n(nominal: float = 0.68, tol: float = COVER_TOL, k: float = RESOLVE_SE) -> int:
    """Coverage resolved n."""
    import math
    return int(math.ceil(k * k * nominal * (1.0 - nominal) / (tol * tol) - 1e-9))   # 19.000000000000004 is nineteen


def _need(detail, key, reasons):
    if key not in detail:
        reasons.append(f"the detail carries no {key!r}, which this rung is judged on")
        return None
    return detail[key]


def _judge(rung: str, detail: Dict[str, Any]) -> tuple:
    """(verdict, reasons)."""
    reasons: List[str] = []
    if rung == "noiseless":
        e = _need(detail, "max_abs_rel_error", reasons)
        if e is not None and float(e) > NOISELESS_TOL:
            reasons.append(f"noiseless recovery is off by {float(e):.3g}, over {NOISELESS_TOL:g}: "
                           "a noiseless failure is an arithmetic or convention error")
        n = _need(detail, "n_truths", reasons)
        if n is not None and int(n) < 1:
            reasons.append("no injected truth was tested")
    else:
        nominal = float(detail.get("nominal", 0.68))
        nr = _need(detail, "n_realisations", reasons)
        if nr is not None and int(nr) < MIN_REALISATIONS:
            reasons.append(f"{int(nr)} realisation(s) is under the floor of {MIN_REALISATIONS}: a coverage read on "
                           "fewer cannot be inside or outside any band")
        c = _need(detail, "coverage", reasons)
        if nr is not None and int(nr) >= MIN_REALISATIONS and int(nr) < coverage_resolved_n(nominal):
            se = (nominal * (1.0 - nominal) / int(nr)) ** 0.5
            reasons.append(f"coverage UNRESOLVED at {int(nr)} realisations: {RESOLVE_SE:g} binomial standard errors "
                           f"({RESOLVE_SE * se:.2f}) exceed the {COVER_TOL:g} band. {coverage_resolved_n(nominal)} realisations resolve it")
        if c is not None and not (nominal - COVER_TOL <= float(c) <= nominal + COVER_TOL):
            reasons.append(
                f"coverage {float(c):.3f} is outside [{nominal - COVER_TOL:.2f}, {nominal + COVER_TOL:.2f}] "
                "(TWO-SIDED: over-coverage is an inflated bar and fails as hard as under-coverage)")
        x = _need(detail, "chi2_red", reasons)
        if x is not None and not (CHI2_BAND[0] <= float(x) <= CHI2_BAND[1]):
            reasons.append(f"chi2_red {float(x):.3f} is outside {CHI2_BAND}")
        o = _need(detail, "odd_sign_agreement", reasons)
        if isinstance(o, str) and o.strip().lower() in ("n/a", "not applicable", "inapplicable"):
            why = str(detail.get("odd_sign_reason", "")).strip()
            if not why:
                reasons.append("odd_sign_agreement is declared inapplicable with no "
                               "`odd_sign_reason`: an inapplicable check states why, or it is "
                               "a pass nobody earned")
        elif o is not None and not bool(o):
            reasons.append("the odd orders disagree in sign with the twin's prediction")
        lv = _need(detail, "injected_over_record", reasons)
        if lv is not None:
            try:
                lvf = float(lv)
            except (TypeError, ValueError):
                reasons.append(f"injected_over_record is not a number: {lv!r}")
            else:
                if not (1.0 / LEVEL_TOL <= lvf <= LEVEL_TOL):
                    reasons.append(
                        f"the injected noise is {lvf:.3g} times what the record holds for this "
                        f"rung, outside [{1/LEVEL_TOL:.2f}, {LEVEL_TOL:.2f}]: a rung at the wrong "
                        f"LEVEL measures a different instrument, and the noiseless rung cannot see it")
        sp = _need(detail, "injected_tau_over_record", reasons)
        if sp is not None:
            try:
                spf = float(sp)
            except (TypeError, ValueError):
                reasons.append(f"injected_tau_over_record is not a number: {sp!r}")
            else:
                if not (1.0 / SPECTRUM_TOL <= spf <= SPECTRUM_TOL):
                    reasons.append(
                        f"the injected noise has {spf:.3g} times the record's correlation time "
                        f"for this rung, outside [{1/SPECTRUM_TOL:.2f}, {SPECTRUM_TOL:.2f}]: a rung "
                        f"at the right LEVEL with the wrong SHAPE is not at the archive's noise, "
                        f"and `injected_over_record` reads 1.000 throughout")
        b = _need(detail, "blame", reasons)
        if b is not None and not str(b).strip():
            reasons.append("the blame verdict is empty: say what the twin reproduces and what it does not")
        if "coverage_raw" in detail:
            bb, bse, mb = detail.get("bias"), detail.get("bias_se"), detail.get("median_bar")
            if bb is None or bse is None or mb is None:
                reasons.append("a corrected coverage was recorded without `bias`, `bias_se` and `median_bar` "
                               "beside it: the correction removes the bias from the coverage, so the bias "
                               "must be tested on its own")
            else:
                try:
                    if abs(float(bb)) > float(mb):
                        reasons.append(f"the bias {float(bb):+.4g} exceeds the median bar {float(mb):.4g}: the "
                                       f"estimator's own uncertainty does not cover its systematic, and a "
                                       f"corrected coverage cannot see that")
                except (TypeError, ValueError):
                    reasons.append(f"bias, bias_se or median_bar is not a number: {bb!r}, {bse!r}, {mb!r}")
        if rung == "archive":
            for k in ("bias_subtracted", "spread_validated"):
                v = _need(detail, k, reasons)
                if v is not None and not bool(v):
                    sc = detail.get("spread_check") if isinstance(detail.get("spread_check"), dict) else None
                    if k == "spread_validated" and sc is not None and int(sc.get("n_compared", 1) or 0) == 0:
                        reasons.append("spread_validated is false because the spread check compared NOTHING: "
                                       f"the repeats' reference is ABSENT ({sc.get('reason', 'no reason recorded')}); "
                                       "this is a missing reference, not a ratio outside the band")
                    else:
                        reasons.append(f"{k} is false: the archive rung needs the twin's bias removed "
                                       "and its spread checked against the repeats")
    return ("PASS" if not reasons else "FAIL"), reasons


def level_ratio(injected_sigma, record_sigma) -> float:
    """The ratio a noisy rung must report: injected sigma over the record's own."""
    import numpy as _np
    a = _np.asarray(injected_sigma, dtype=float).ravel()
    b = _np.asarray(record_sigma, dtype=float).ravel()
    if a.size == 0 or b.size == 0:
        raise ValueError("level_ratio needs both sigmas; an empty one cannot be checked")
    ra = float(_np.sqrt(_np.mean(a ** 2)))
    rb = float(_np.sqrt(_np.mean(b ** 2)))
    if not (rb > 0):
        raise ValueError("the record's sigma is zero: there is nothing to compare the rung against")
    return ra / rb


def spectrum_ratio(injected_noise, record_tau: float) -> float:
    """The second ratio a noisy rung must report: the correlation time of the noise it actually
    injected, over the record's own, both as truncated ACF times.
    """
    import numpy as _np
    try:                                   # `python rb5s6s/ladder_gate.py --self-test` runs this
        from . import config as _C         # file as a script, where a relative import has no
    except ImportError:                    # parent package and the plant cannot run at all
        from rb5s6s import config as _C
    arrs = [_np.asarray(w, dtype=float).ravel() for w in injected_noise]
    arrs = [w for w in arrs if w.size >= 100]
    if not arrs:
        raise ValueError("spectrum_ratio needs the injected noise; no draw was long enough to read")
    rt = float(record_tau)
    if not (rt > 0):
        raise ValueError("the record's noise correlation time is not positive: there is nothing "
                         "to compare the rung's shape against")
    times = []
    for w in arrs:
        w = w - w.mean()
        d = float(_np.dot(w, w))
        if not (d > 0):
            continue
        t = 1.0
        for k in range(1, min(_C.NOISE_MAX_LAG, w.size // 4)):
            c = float(_np.dot(w[:-k], w[k:]) / d)
            if c < _C.NOISE_ACF_TRUNC:
                break
            t += 2.0 * c
        times.append(t)
    if not times:
        raise ValueError("no injected draw had any variance: there is no spectrum to read")
    return float(_np.mean(times)) / rt


def _predecessor(rung: str, analysis_id: str = ""):
    r = rungs_of(analysis_id) if analysis_id else RUNGS
    i = r.index(rung)
    return r[i - 1] if i else None


class LadderRefused(RuntimeError):
    """Raised when real traces are asked for before the synthetic ladder has passed."""


def _cache() -> pathlib.Path:
    """The session's current cache, from the pointer the instruments share."""
    p = ROOT / "local" / "cache" / "CURRENT_CACHE"
    if p.is_file():
        lines = [l.strip() for l in p.read_text().splitlines() if l.strip()]
        if lines:
            return (ROOT / lines[0]).resolve()
    return ROOT / "local" / "cache"


def ladder_dir(analysis_id: str, cache: Optional[pathlib.Path] = None) -> pathlib.Path:
    return (cache or _cache()) / ".ladder" / analysis_id


def _private_results_dir() -> Optional[pathlib.Path]:
    """The private results directory a re-run was pointed at, or None for the live tree."""
    import os
    v = os.environ.get("RB5S6S_RESULTS_DIR")
    if not v:
        return None
    try:
        if pathlib.Path(v).resolve() == (ROOT / "results").resolve():
            return None
    except OSError:
        pass
    return pathlib.Path(v)


def record_dir(analysis_id: str, cache: Optional[pathlib.Path] = None) -> pathlib.Path:
    """Where `record` writes."""
    if cache is None:
        priv = _private_results_dir()
        if priv is not None:
            return priv / ".ladder_private" / analysis_id
    return ladder_dir(analysis_id, cache)


def climbable(analysis_id: str, rung: str, cache: Optional[pathlib.Path] = None) -> None:
    """Climbable."""
    if rung not in rungs_of(analysis_id):
        raise ValueError(f"rung must be one of {rungs_of(analysis_id)} for {analysis_id!r} "
                         f"(profile {profile_of(analysis_id)}), got {rung!r}")
    allr = rungs_of(analysis_id); i = allr.index(rung)
    req = REQUIRED[profile_of(analysis_id)]
    d = ladder_dir(analysis_id, cache)
    for r in allr[:i]:
        if r in req:                               # every required rung below must read PASS
            f = d / f"{r}.json"
            if not f.is_file():
                raise LadderRefused(f"cannot record '{rung}' for '{analysis_id}': the required rung "
                                    f"'{r}' below it has no artefact. The ladder is climbed in order.")
            if json.loads(f.read_text()).get("verdict") != "PASS":
                raise LadderRefused(f"cannot record '{rung}' for '{analysis_id}': the required rung "
                                    f"'{r}' below it does not read PASS.")
    below = [r for r in allr[:i] if (d / f"{r}.json").is_file()]
    if below and json.loads((d / f"{below[-1]}.json").read_text()).get("verdict") != "PASS":
        raise LadderRefused(f"cannot record '{rung}' for '{analysis_id}': the nearest recorded rung "
                            f"below it, '{below[-1]}', does not read PASS.")
    if i > 0 and not below:
        raise LadderRefused(f"cannot record '{rung}' for '{analysis_id}': no rung below it has an "
                            f"artefact. The ladder is climbed in order.")


CANONICAL_REQUIRED = {"ultra_joint_waist"}


def _canonical_check(analysis_id: str, rung: str, canonical: Optional[Dict[str, Any]],
                     d: pathlib.Path) -> None:
    """Refuse a rung whose canonical key differs from the one the ladder FROZE at its first rung."""
    if canonical is None:
        if analysis_id in CANONICAL_REQUIRED:
            raise LadderRefused(
                f"{analysis_id} certifies one estimator at one canonical truth, so its rung {rung!r} must "
                f"declare it (record(..., canonical={{...}})); a rung without a key could have been measured "
                f"anywhere")
        return
    key = json.loads(json.dumps(canonical, sort_keys=True))
    f = d / "canonical.json"
    if f.is_file():
        frozen = json.loads(f.read_text())
        if frozen != key:
            raise LadderRefused(
                f"{analysis_id}: rung {rung!r} declares canonical {key}, but the ladder froze {frozen} at "
                f"its first rung; a different truth is a different ladder")
    else:
        d.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(key, sort_keys=True, indent=1))


def record(analysis_id: str, rung: str, *, detail: Dict[str, Any],
           cache: Optional[pathlib.Path] = None,
           canonical: Optional[Dict[str, Any]] = None) -> pathlib.Path:
    """Write one rung's artefact, with the verdict COMPUTED from `detail`."""
    climbable(analysis_id, rung, cache=cache)
    verdict, reasons = _judge(rung, detail)
    d = record_dir(analysis_id, cache)
    _canonical_check(analysis_id, rung, canonical, ladder_dir(analysis_id, cache))
    d.mkdir(parents=True, exist_ok=True)
    out = d / f"{rung}.json"
    out.write_text(json.dumps({
        "analysis_id": analysis_id, "rung": rung, "noise_scale": NOISE_SCALE[rung],
        "verdict": verdict, "reasons": reasons,
        "when": time.strftime("%Y-%m-%dT%H:%M:%S"), "detail": detail,
    }, indent=1))
    return out


def status(analysis_id: str, harness: Optional[str] = None,
           cache: Optional[pathlib.Path] = None) -> List[str]:
    """Empty when every rung admits; otherwise one line per rung that does not."""
    d = ladder_dir(analysis_id, cache)
    h_mtime = pathlib.Path(harness).resolve().stat().st_mtime if harness else None
    bad = []
    for rung in gating_rungs(analysis_id):
        f = d / f"{rung}.json"
        if not f.is_file():
            bad.append(f"the {rung} rung has no artefact ({f}): run it before the real traces")
            continue
        try:
            row = json.loads(f.read_text())
        except ValueError as e:
            bad.append(f"the {rung} rung's artefact is unreadable: {e}")
            continue
        if row.get("verdict") != "PASS":
            bad.append(f"the {rung} rung reads {row.get('verdict')}: " + json.dumps(row.get("detail", {}))[:200])
            continue
        again, why = _judge(rung, row.get("detail", {}))
        if again != "PASS":
            bad.append(f"the {rung} rung was recorded PASS under an earlier gate and does not "
                       f"pass the current one: {'; '.join(why)}. Re-run it -- the artefact is "
                       f"evidence and the rules that grade it have moved")
            continue
        if h_mtime is not None and f.stat().st_mtime < h_mtime:
            bad.append(f"the {rung} rung is OLDER than the analysis that would use it: re-run it")
    return bad


def real_traces(analysis_id: str, harness: Optional[str] = None, *,
                rows: Optional[List[Dict[str, str]]] = None,
                cache: Optional[pathlib.Path] = None, with_info: bool = False):
    """The archive's own traces, refused until the ladder passes."""
    bad = status(analysis_id, harness, cache)
    if bad:
        raise LadderRefused(
            f"real traces refused for '{analysis_id}': " + "; ".join(bad)
            + ". The synthetic ladder comes first: noiseless, then 0.3 of the archive's law, then 1.0.")
    from . import ingest
    with _clearance():
        manifest = rows if rows is not None else ingest.load_manifest()
        out = []
        for r in manifest:
            loaded = ingest.load_trace(ingest.trace_path(r), with_info=with_info)
            out.append((r, loaded))
    return out


SIZE_AXES = ("conditions", "windows", "orders", "free", "realisations", "forms", "truths")
SIZE_GROWTH = 4.0


def busy_workers() -> int:
    """Pool workers running on this machine now, counted from the process table by the spawn
    entry point every `ProcessPoolExecutor` child carries (this record kills a pool by
    matching `spawn_main`, never the script name).
    """
    import subprocess
    try:
        out = subprocess.run(["ps", "-A", "-o", "command="], capture_output=True,
                             text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return 0
    return sum(1 for line in out.splitlines() if "spawn_main" in line)


def cores() -> int:
    """This machine's physical cores, performance and efficiency together."""
    import subprocess
    try:
        out = subprocess.run(["sysctl", "-n", "hw.physicalcpu"], capture_output=True,
                             text=True, timeout=10).stdout
        return max(int(out.strip()), 1)
    except (OSError, ValueError, subprocess.SubprocessError):
        return 10
SIZE_BUDGET_S = {0: 120.0, 1: 480.0, 2: 1800.0, 3: 3600.0, 4: 8 * 3600.0}
SIZE_STAGE0_CAP = {"conditions": 1, "windows": 3, "orders": 3, "free": 8, "realisations": 1,
                   "forms": 1, "truths": 1}


COST_REFUTED_FACTOR = 2.0


class SizeRefused(RuntimeError):
    """Raised when an MLE attempt asks for a size no passing smaller rung licenses."""


def size_dir(analysis_id: str, cache: Optional[pathlib.Path] = None) -> pathlib.Path:
    return ladder_dir(analysis_id, cache) / "size"


def _size_cells(size: Dict[str, Any], axes: Optional[Sequence[str]] = None) -> float:
    """The product of the size over `axes` (every axis by default): the cells a stage runs, or,
    over the axes that cost compute, the cells it PAYS for.
    """
    out = 1.0
    for ax in (SIZE_AXES if axes is None else axes):
        out *= float(size.get(ax, 1))
    return out


def _size_judge(evidence: Dict[str, Any]) -> tuple:
    """PASS on the same tolerances the noise ladder uses: a noiseless recovery inside
    NOISELESS_TOL, or a coverage inside COVER_TOL of its nominal.
    """
    why = []
    if "max_abs_rel_error" in evidence:
        if float(evidence["max_abs_rel_error"]) > NOISELESS_TOL:
            why.append(f"recovery off by {float(evidence['max_abs_rel_error']):.3g}, over {NOISELESS_TOL}")
    elif "coverage" in evidence:
        nom = float(evidence.get("nominal", 0.68))
        nr = evidence.get("n_realisations")
        if nr is not None and int(nr) < coverage_resolved_n(nom):
            b, sd = evidence.get("bias_um"), evidence.get("scatter_um")
            if b is None or sd is None:
                why.append(f"coverage unresolved at {int(nr)} realisations and no bias_um/scatter_um to judge instead")
            elif abs(float(b)) > 3.0 * float(sd) / max(int(nr), 1) ** 0.5:
                why.append(f"bias {float(b):.3g} um is over three standard errors of the realised scatter at {int(nr)} realisations")
        elif abs(float(evidence["coverage"]) - nom) > COVER_TOL:
            why.append(f"coverage {float(evidence['coverage']):.2f} outside {nom} +- {COVER_TOL}")
    else:
        why.append("no evidence: a size rung carries max_abs_rel_error or coverage")
    return ("PASS" if not why else "FAIL"), why


def size_rung(analysis_id: str, stage: int, size: Dict[str, Any], cost_s: float,
              evidence: Dict[str, Any], cache: Optional[pathlib.Path] = None) -> pathlib.Path:
    """Record one stage of the size ladder; the verdict is COMPUTED from `evidence`."""
    bad = [ax for ax in size if ax not in SIZE_AXES]
    if bad:
        raise ValueError(f"unknown size axes {bad}; the axes are {SIZE_AXES}")
    verdict, reasons = _size_judge(evidence)
    d = size_dir(analysis_id, cache)
    d.mkdir(parents=True, exist_ok=True)
    out = d / f"S{int(stage)}.json"
    # the admission this stage ran under, written by launch(): its declared cost axes are graded here, by the cost
    admission, refuted = None, False
    pend = d / f"A{int(stage)}.json"
    if pend.is_file():
        adm = json.loads(pend.read_text())
        if adm.get("size") == dict(size):
            admission = {k: adm.get(k) for k in ("predicted_s", "cost_axes", "licensed_by")}
            p = admission.get("predicted_s")
            refuted = bool(admission.get("cost_axes") and p and float(cost_s) > COST_REFUTED_FACTOR * float(p))
    out.write_text(json.dumps({"analysis_id": analysis_id, "stage": int(stage), "size": dict(size),
                               "cells": _size_cells(size), "cost_s": float(cost_s),
                               "verdict": verdict, "reasons": reasons, "evidence": evidence,
                               "admission": admission, "cost_refuted": refuted,
                               "when": time.strftime("%Y-%m-%dT%H:%M:%S")}, indent=1))
    return out


def launch(analysis_id: str, stage: int, size: Dict[str, Any], *, pool_speedup: float = 1.0,
           cache: Optional[pathlib.Path] = None, reason: str = "", workers: int = 0,
           cost_axes: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    """The refusal."""
    if workers:
        _busy, _cores = busy_workers(), cores()
        if int(workers) + _busy > _cores and not reason:
            raise SizeRefused(
                f"stage {stage} of '{analysis_id}' refused: {int(workers)} workers on top of "
                f"{_busy} already running exceeds this machine's {_cores} cores, so every pool "
                f"runs at part speed and the wall clock is longer than serialising. Wait for the "
                f"cores, ask for fewer, or pass reason= naming the trade.")
    stage = int(stage)
    bad = [ax for ax in size if ax not in SIZE_AXES]
    if bad:
        raise ValueError(f"unknown size axes {bad}; the axes are {SIZE_AXES}")
    if cost_axes is not None:
        cost_axes = tuple(cost_axes)
        bad = [ax for ax in cost_axes if ax not in SIZE_AXES]
        if bad or not cost_axes:
            raise ValueError(f"cost_axes {list(cost_axes)} must name at least one of {SIZE_AXES}")
    if stage == 0:
        over = {ax: (size.get(ax, 1), SIZE_STAGE0_CAP[ax]) for ax in SIZE_AXES
                if float(size.get(ax, 1)) > SIZE_STAGE0_CAP[ax]}
        if over:
            raise SizeRefused(f"stage 0 of '{analysis_id}' is not small: {over} (axis: (asked, cap)). "
                              f"Start in the smallest world the question can be asked in.")
        return dict({"stage": 0, "cells": _size_cells(size), "predicted_s": None, "licensed_by": None}, reason=reason)
    d = size_dir(analysis_id, cache)
    prev = None
    for f in sorted(d.glob("S*.json")):
        row = json.loads(f.read_text())
        psize = row.get("size", {})
        if row.get("verdict") == "PASS" and all(float(psize.get(ax, 1)) >= float(size.get(ax, 1)) for ax in SIZE_AXES):
            return dict({"stage": stage, "cells": _size_cells(size), "predicted_s": None,
                         "licensed_by": row.get("stage"), "per_cell_s": None, "superset": True}, reason=reason)
    for st in range(stage, -1, -1):
        f = d / f"S{st}.json"
        if f.is_file():
            row = json.loads(f.read_text())
            if st == stage:
                psize = row.get("size", {})
                smaller = any(float(psize.get(ax, 1)) < float(size.get(ax, 1)) for ax in SIZE_AXES)
                larger = any(float(psize.get(ax, 1)) > float(size.get(ax, 1)) for ax in SIZE_AXES)
                if not smaller or larger or row.get("verdict") != "PASS":
                    continue
            if row.get("verdict") == "PASS":
                prev = row
                break
            raise SizeRefused(f"stage {stage} of '{analysis_id}' refused: stage {st} reads "
                              f"{row.get('verdict')} ({'; '.join(row.get('reasons', []))}). "
                              f"A failed smaller world licenses nothing larger.")
    if prev is None:
        raise SizeRefused(f"stage {stage} of '{analysis_id}' refused: no smaller stage has been "
                          f"recorded PASS. Start small: record stage 0 first.")
    if cost_axes is not None and prev.get("cost_refuted"):
        a = prev.get("admission") or {}
        raise SizeRefused(f"stage {stage} of '{analysis_id}' refused: stage {prev['stage']} was admitted counting only "
                          f"{'+'.join(a.get('cost_axes') or [])} as compute and predicted {float(a.get('predicted_s') or 0):.0f} s, "
                          f"and it cost {float(prev['cost_s']):.0f} s, over {COST_REFUTED_FACTOR:g} times the prediction: "
                          f"an axis declared a readout costs compute. Launch with every axis counted (no cost_axes), "
                          f"or name the axis that costs.")
    jumps = {ax: (float(size.get(ax, 1)), float(prev["size"].get(ax, 1))) for ax in SIZE_AXES
             if float(size.get(ax, 1)) > SIZE_GROWTH * float(prev["size"].get(ax, 1))}
    if jumps:
        raise SizeRefused(f"stage {stage} of '{analysis_id}' refused: it grows more than "
                          f"{SIZE_GROWTH:g}x on {jumps} (axis: (asked, licensed)) over stage "
                          f"{prev['stage']}. Grow one axis at a time.")
    speed = max(float(pool_speedup), 1.0)
    per_cell = float(prev["cost_s"]) / max(_size_cells(prev["size"], cost_axes), 1.0)
    predicted = per_cell * _size_cells(size, cost_axes) / speed
    table = SIZE_BUDGET_S.get(stage, SIZE_BUDGET_S[max(SIZE_BUDGET_S)])
    grown = SIZE_GROWTH * float(prev["cost_s"]) / speed
    budget = max(table, grown)
    if predicted > budget * (1.0 + 1e-9):
        raise SizeRefused(f"stage {stage} of '{analysis_id}' refused: predicted {predicted:.0f} s "
                          f"from stage {prev['stage']}'s {per_cell:.2f} s per cell"
                          f"{' over ' + '+'.join(cost_axes) if cost_axes else ''}, over the {budget:.0f} s "
                          f"ceiling of this stage (the larger of its table's {table:.0f} s and its licensing "
                          f"stage grown {SIZE_GROWTH:g}x, {grown:.0f} s). Grow one axis at a time.")
    adm = {"stage": stage, "cells": _size_cells(size), "predicted_s": predicted,
           "licensed_by": prev["stage"], "per_cell_s": per_cell,
           "cost_axes": list(cost_axes) if cost_axes else None, "budget_s": budget}
    try:
        d.mkdir(parents=True, exist_ok=True)
        (d / f"A{stage}.json").write_text(json.dumps(dict(adm, size=dict(size)), indent=1))
    except OSError:
        pass
    return adm


def _self_test() -> List[str]:
    """GUARD noise-ladder, planted BOTH ways on every refusal it owns."""
    import tempfile
    OK_N = {"max_abs_rel_error": 1e-6, "n_truths": 8}
    OK_C = {"coverage": 0.68, "chi2_red": 1.02, "odd_sign_agreement": True, "n_realisations": 100,
            "injected_over_record": 1.0, "injected_tau_over_record": 1.0,
            "blame": "twin reproduces mu2 and k4; mu3 open"}
    OK_A = dict(OK_C, bias_subtracted=True, spread_validated=True)
    bad = []
    if profile_of("moment_window_bias@volume") != "moment_window_bias" or profile_of("ultra_joint_waist@E") != "waist":
        bad.append("suffix: a suffixed id fell to the default profile instead of its base's")
    if profile_of("no_such_analysis@volume") != "default":
        bad.append("suffix: an unknown base was given a profile it does not have")
    _v8, _why8 = _judge("low", dict(OK_C, n_realisations=8))
    if _v8 == "PASS" or not any("UNRESOLVED" in w for w in _why8):
        bad.append("resolution: a coverage on eight realisations was admitted as a statement")
    if _judge("low", dict(OK_C, n_realisations=coverage_resolved_n()))[0] != "PASS":
        bad.append("resolution: a coverage at the resolving count was refused")
    if coverage_resolved_n(0.68, 0.10, 2.0) != 88 or coverage_resolved_n(0.95, 0.10, 2.0) != 19:
        bad.append("resolution: the resolving count is not the binomial arithmetic (88 at 0.68, 19 at 0.95)")
    _v6, _why6 = _judge("low", dict(OK_C, n_realisations=6))
    if _v6 == "PASS" or not any("floor" in w for w in _why6):
        bad.append("floor: a coverage on six realisations was admitted")
    with tempfile.TemporaryDirectory() as td:
        cache = pathlib.Path(td)
        harness = cache / "h.py"
        harness.write_text("# plant\n")

        try:
            record("ultra_joint_waist", "noiseless", detail=OK_N, cache=cache)
            bad.append("canonical: a required ladder recorded a rung without a canonical key")
        except LadderRefused:
            pass
        record("ultra_joint_waist", "noiseless", detail=OK_N, cache=cache, canonical={"truth_um": 42.0})
        try:
            record("ultra_joint_waist", "low", detail=OK_C, cache=cache, canonical={"truth_um": 52.0})
            bad.append("canonical: a rung at a different truth than the frozen one was recorded")
        except LadderRefused:
            pass
        try:
            record("ultra_joint_waist", "low", detail=OK_C, cache=cache, canonical={"truth_um": 42.0})
        except LadderRefused as exc:
            bad.append(f"canonical: the frozen truth itself was refused at the next rung: {exc}")
        record("plant_free", "noiseless", detail=OK_N, cache=cache)      # an unlisted ladder needs no key

        # 1. nothing recorded at all -> refused, and real_traces raises
        if not status("plant", str(harness), cache):
            bad.append("noise-ladder: an analysis with no rungs was admitted")
        try:
            real_traces("plant", str(harness), cache=cache)
            bad.append("noise-ladder: real_traces returned without any ladder")
        except LadderRefused:
            pass

        # 2. THE REPAIR: a verdict cannot be handed in any more
        try:
            record("plant", "noiseless", passed=True, detail={}, cache=cache)  # type: ignore[call-arg]
            bad.append("noise-ladder: `passed=` was accepted -- the rubber stamp is back")
        except TypeError:
            pass

        # 3. THE REPAIR: an EMPTY detail is judged FAIL, not PASS
        r = json.loads(record("plant", "noiseless", detail={}, cache=cache).read_text())
        if r["verdict"] != "FAIL" or not r["reasons"]:
            bad.append("noise-ladder: an empty detail was not judged FAIL with reasons")

        # 4. the ladder cannot be climbed out of order
        try:
            record("plant", "archive", detail=OK_A, cache=cache)
            bad.append("noise-ladder: 'archive' was recorded while 'noiseless' reads FAIL")
        except LadderRefused:
            pass

        # 5. good evidence passes, rung by rung
        for rung, det in (("noiseless", OK_N), ("low", OK_C), ("archive", OK_A)):
            r = json.loads(record("plant", rung, detail=det, cache=cache).read_text())
            if r["verdict"] != "PASS":
                bad.append(f"noise-ladder: sound evidence for {rung} was refused: {r['reasons']}")
        if status("plant", str(harness), cache):
            bad.append("noise-ladder: three passing rungs were still refused")

        try:
            launch("plant_cores", 0, {"conditions": 1, "forms": 1}, cache=cache, workers=10_000)
            bad.append("cores: a pool of ten thousand workers was admitted")
        except SizeRefused as _e:
            if "cores" not in str(_e):
                bad.append(f"cores: the refusal did not name the cores: {_e}")
        try:
            launch("plant_cores", 0, {"conditions": 1, "forms": 1}, cache=cache, workers=10_000,
                   reason="the trade is named: this pool runs alone overnight")
        except SizeRefused:
            bad.append("cores: a reason naming the trade did not admit the pool")
        if busy_workers() < 0 or cores() < 1:
            bad.append("cores: the counters returned a value no machine can have")
        sup_id = "plant_superset"
        size_rung(sup_id, 4, {"conditions": 32, "forms": 6}, 100.0, {"max_abs_rel_error": 0.0}, cache=cache)
        try:
            adm_sub = launch(sup_id, 3, {"conditions": 32, "forms": 2}, cache=cache)
            if not adm_sub.get("superset"):
                bad.append("size-ladder: a subset of a passed world was admitted without the superset licence")
        except SizeRefused:
            bad.append("size-ladder: a subset of a passed larger world was refused")
        try:
            launch(sup_id, 4, {"conditions": 32, "forms": 40}, cache=cache)   # 40/6 is over the 4x growth, and no superset holds it
            bad.append("size-ladder: a world growing past the rule on one axis with no superset was admitted")
        except SizeRefused:
            pass
        # 6. TWO-SIDED coverage: probe just outside the catch region in EACH direction
        for cov, side in ((0.55, "under"), (0.81, "over")):
            r = json.loads(record("plant", "low", detail=dict(OK_C, coverage=cov),
                                  cache=cache).read_text())
            if r["verdict"] != "FAIL":
                bad.append(f"noise-ladder: {side}-coverage {cov} was admitted; "
                           "over-coverage is an inflated bar and must fail as hard as under")
        # and just INSIDE, both directions, so the band is not simply always-refusing
        for cov in (0.59, 0.77):
            r = json.loads(record("plant", "low", detail=dict(OK_C, coverage=cov),
                                  cache=cache).read_text())
            if r["verdict"] != "PASS":
                bad.append(f"noise-ladder: in-band coverage {cov} was refused")

        # 7. each remaining judged field, planted once
        for det, what in ((dict(OK_C, chi2_red=4.0), "chi2 4.0"),
                          (dict(OK_C, odd_sign_agreement=False), "odd-sign disagreement"),
                          (dict(OK_C, blame="  "), "an empty blame verdict")):
            r = json.loads(record("plant", "low", detail=det, cache=cache).read_text())
            if r["verdict"] != "FAIL":
                bad.append(f"noise-ladder: {what} was admitted")

        for sp, side in ((1.0 / SPECTRUM_TOL * 0.95, "under"), (SPECTRUM_TOL * 1.05, "over")):
            r = json.loads(record("plant", "low", detail=dict(OK_C, injected_tau_over_record=sp),
                                  cache=cache).read_text())
            if r["verdict"] != "FAIL":
                bad.append(f"noise-ladder: a rung {side} the spectrum band at {sp:.3g} was admitted")
        for sp in (1.0 / SPECTRUM_TOL * 1.05, SPECTRUM_TOL * 0.95):
            r = json.loads(record("plant", "low", detail=dict(OK_C, injected_tau_over_record=sp),
                                  cache=cache).read_text())
            if r["verdict"] != "PASS":
                bad.append(f"noise-ladder: an in-band spectrum ratio {sp:.3g} was refused")
        d = dict(OK_C)
        d.pop("injected_tau_over_record")
        r = json.loads(record("plant", "low", detail=d, cache=cache).read_text())
        if r["verdict"] != "FAIL":
            bad.append("noise-ladder: a noisy rung with no spectrum field was admitted")

        # 7c. THE INSTRUMENT, on the discriminating case. `level_ratio` reports 1.000 for
        #     both of these -- they differ only in their spectrum -- and `spectrum_ratio`
        #     must not, or the field is decoration.
        import numpy as _np
        _r = _np.random.default_rng(7)
        _n = 4000
        _white = [_r.standard_normal(_n) for _ in range(4)]
        _a = 0.6                                    # AR(1): tau_int = (1+a)/(1-a) = 4 exactly
        _corr = []
        for _ in range(4):
            w = _r.standard_normal(_n)
            x = _np.empty(_n)
            x[0] = w[0]
            for i in range(1, _n):
                x[i] = _a * x[i - 1] + _np.sqrt(1 - _a * _a) * w[i]
            _corr.append(x)
        if abs(level_ratio(_np.concatenate(_corr), _np.concatenate(_white)) - 1.0) > 0.05:
            bad.append("noise-ladder: the plant's correlated and white arms differ in LEVEL, so "
                       "they do not isolate the spectrum and prove nothing about it")
        sw, sc = spectrum_ratio(_white, 1.0), spectrum_ratio(_corr, 1.0)
        if not (1.0 / SPECTRUM_TOL <= sw <= SPECTRUM_TOL):
            bad.append(f"noise-ladder: spectrum_ratio reads {sw:.3g} on independent samples against "
                       "a record time of 1, so a CORRECT rung would be refused")
        if sc <= SPECTRUM_TOL:
            bad.append(f"noise-ladder: spectrum_ratio reads only {sc:.3g} on AR(1) noise at 0.6, "
                       "whose time is 4 by construction: the check cannot see a spectrum")
        for arg, why in ((([], 1.0), "no draw"), ((_white, 0.0), "a zero record time"),
                         (([_np.zeros(_n)], 1.0), "a draw with no variance")):
            try:
                spectrum_ratio(*arg)
                bad.append(f"noise-ladder: spectrum_ratio accepted {why} instead of refusing")
            except ValueError:
                pass
        record("plant", "low", detail=OK_C, cache=cache)
        for det, what in ((dict(OK_A, bias_subtracted=False), "an unsubtracted twin bias"),
                          (dict(OK_A, spread_validated=False), "an unvalidated spread"),
                          (dict(OK_A, spread_validated=False, spread_check={"n_compared": 0, "reason": "no rows"}),
                           "a spread check that compared nothing")):
            r = json.loads(record("plant", "archive", detail=det, cache=cache).read_text())
            if r["verdict"] != "FAIL":
                bad.append(f"noise-ladder: {what} was admitted at the archive rung")
        record("plant", "archive", detail=OK_A, cache=cache)

        art = ladder_dir("plant", cache) / "low.json"
        keep = art.read_text()
        row = json.loads(keep)
        assert row["verdict"] == "PASS", "the plant needs a stored PASS to weaken"
        row["detail"].pop("injected_tau_over_record", None)
        art.write_text(json.dumps(row))
        if not status("plant", None, cache):
            bad.append("noise-ladder: a rung whose stored verdict says PASS but whose detail no "
                       "longer passes the current gate was admitted -- strengthening the gate is "
                       "not retroactive and the ladder is not a ratchet")
        art.write_text(keep)
        if status("plant", None, cache):
            bad.append(f"noise-ladder: restoring the plant's artefact left the ladder refusing: "
                       f"{status('plant', None, cache)}")

        okc = dict(OK_C, coverage_raw=0.2, bias=0.05, bias_se=0.01, median_bar=0.3)
        if _judge("low", okc)[0] != "PASS":
            bad.append("noise-ladder: a corrected rung with a bias inside its bar was refused: " + str(_judge("low", okc)[1]))
        badb = dict(okc, bias=0.5)
        if _judge("low", badb)[0] == "PASS":
            bad.append("noise-ladder: a corrected rung whose bias exceeds its bar passed")
        nob = dict(OK_C, coverage_raw=0.2)
        if _judge("low", nob)[0] == "PASS":
            bad.append("noise-ladder: a corrected rung with no bias recorded passed")
        # 8. a harness edited after its ladder no longer has it
        time.sleep(0.01)
        harness.write_text("# plant, edited after the ladder\n")
        if not status("plant", str(harness), cache):
            bad.append("noise-ladder: a harness edited after its ladder kept it")
    import tempfile as _tf
    with _tf.TemporaryDirectory() as _td:
        _c = pathlib.Path(_td)
        _ok = lambda fn, *a, **k: (fn(*a, **k) or True) and True
        def _refused(fn, *a, **k):
            try:
                fn(*a, **k)
            except SizeRefused:
                return True
            return False
        if not _refused(launch, "sz", 1, {"conditions": 32}, cache=_c):
            bad.append("size-ladder: a stage with no smaller PASS was admitted")
        if not _refused(launch, "sz", 0, {"conditions": 32}, cache=_c):
            bad.append("size-ladder: a large stage 0 was admitted")
        launch("sz", 0, {"conditions": 1, "windows": 3, "orders": 3}, cache=_c)
        size_rung("sz", 0, {"conditions": 1, "windows": 3, "orders": 3}, 30.0,
                  {"max_abs_rel_error": 5e-2}, cache=_c)
        if not _refused(launch, "sz", 1, {"conditions": 1, "windows": 6, "orders": 6}, cache=_c):
            bad.append("size-ladder: a stage over a FAILED smaller rung was admitted")
        size_rung("sz", 0, {"conditions": 1, "windows": 3, "orders": 3}, 30.0,
                  {"max_abs_rel_error": 1e-6}, cache=_c)
        adm = launch("sz", 1, {"conditions": 1, "windows": 6, "orders": 6}, cache=_c)
        if adm.get("licensed_by") != 0 or not (adm["predicted_s"] > 0):
            bad.append("size-ladder: a licensed stage was not admitted with its prediction")
        if not _refused(launch, "sz", 1, {"conditions": 32, "windows": 6, "orders": 6}, cache=_c):
            bad.append("size-ladder: a 32x jump on one axis was admitted")
        size_rung("sz", 1, {"conditions": 1, "windows": 6, "orders": 6}, 240.0,
                  {"max_abs_rel_error": 1e-6}, cache=_c)
        if not _refused(launch, "sz", 2, {"conditions": 4, "windows": 6, "orders": 6,
                                          "realisations": 4, "forms": 3}, cache=_c):
            bad.append("size-ladder: a stage predicted over its budget was admitted")
        if (size_dir("sz", _c) / "S1.json").is_file() is False:
            bad.append("size-ladder: the rung artefact was not written")

        size_rung("sz_heavy", 0, {"conditions": 1, "windows": 3, "orders": 3}, 10_000.0,
                  {"max_abs_rel_error": 1e-6}, cache=_c)
        four_lines = {"conditions": 4, "windows": 3, "orders": 4}
        try:
            adm_h = launch("sz_heavy", 1, four_lines, cache=_c, cost_axes=("conditions",))
            if adm_h.get("licensed_by") != 0 or abs(adm_h["predicted_s"] - 40_000.0) > 1e-6:
                bad.append(f"size-ladder: the heavy stage 1 was admitted with the wrong prediction {adm_h}")
        except SizeRefused as exc:
            bad.append(f"size-ladder: one axis grown fourfold over an expensive stage 0 was refused: {exc}")
        if not _refused(launch, "sz_heavy", 1, dict(four_lines, realisations=4), cache=_c,
                        cost_axes=("conditions", "realisations")):
            bad.append("size-ladder: two axes grown fourfold each (16x in cost) were admitted")
        if not _refused(launch, "sz_heavy", 1, four_lines, cache=_c):
            bad.append("size-ladder: a readout axis cost nothing without being DECLARED a readout "
                       "(4 x 3 x 4 against 1 x 3 x 3 is 5.3x in cost when every axis costs)")
        try:
            launch("sz_heavy", 1, four_lines, cache=_c, cost_axes=("lines",))
            bad.append("size-ladder: a cost axis outside SIZE_AXES was accepted")
        except ValueError:
            pass
        launch("sz_heavy", 1, four_lines, cache=_c, cost_axes=("conditions",))
        size_rung("sz_heavy", 1, four_lines, 160_000.0, {"max_abs_rel_error": 1e-6}, cache=_c)
        s1 = json.loads((size_dir("sz_heavy", _c) / "S1.json").read_text())
        if not s1.get("cost_refuted"):
            bad.append(f"size-ladder: a stage costing four times its readout prediction was not marked refuted: {s1}")
        if not _refused(launch, "sz_heavy", 2, dict(four_lines, conditions=16), cache=_c, cost_axes=("conditions",)):
            bad.append("size-ladder: readouts were declared again over a stage whose cost refuted them")
        # and the other way: a stage costing what its declaration predicted licenses the next declaration
        launch("sz_honest", 0, {"conditions": 1, "windows": 3, "orders": 3}, cache=_c)
        size_rung("sz_honest", 0, {"conditions": 1, "windows": 3, "orders": 3}, 10_000.0,
                  {"max_abs_rel_error": 1e-6}, cache=_c)
        launch("sz_honest", 1, four_lines, cache=_c, cost_axes=("conditions",))
        size_rung("sz_honest", 1, four_lines, 41_000.0, {"max_abs_rel_error": 1e-6}, cache=_c)
        try:
            launch("sz_honest", 2, dict(four_lines, conditions=16), cache=_c, cost_axes=("conditions",))
        except SizeRefused as exc:
            bad.append(f"size-ladder: a stage that cost its prediction did not license the next declaration: {exc}")

        # a smaller world at the SAME stage number licenses a larger one (reals 4 -> 8 on the L)
        size_rung("plant_size", 4, {"conditions": 32, "realisations": 4}, 400.0, {"max_abs_rel_error": 1e-5}, cache=_c)
        try:
            adm8 = launch("plant_size", 4, {"conditions": 32, "realisations": 8}, cache=_c)
            if adm8.get("licensed_by") != 4:
                bad.append("size-ladder: eight realisations at stage 4 were not licensed by the four at stage 4")
        except SizeRefused as exc:
            bad.append(f"size-ladder: a same-stage smaller PASS licensed nothing: {exc}")
    with _tf.TemporaryDirectory() as _td:
        _c = pathlib.Path(_td)
        OKN = {"max_abs_rel_error": 1e-6, "n_truths": 8}
        record("plant_moments", "noiseless", detail=OKN, cache=_c)
        record("plant_moments", "n03", detail=OK_C, cache=_c)     # a REFINEMENT, admitted on the noiseless alone
        try:
            record("plant_moments", "archive", detail=OK_C, cache=_c)
            bad.append("profiles: the archive rung was recorded before the required n10 on a moments analysis")
        except LadderRefused:
            pass
        try:
            record("plant_moments", "low", detail=OK_C, cache=_c)
            bad.append("profiles: the default three-rung climb was accepted on a moments analysis")
        except LadderRefused:
            pass
        for r in ("n01", "n03", "n10"):
            record("plant_moments", r, detail=OK_C, cache=_c)
        if status("plant_moments", cache=_c) == []:
            bad.append("profiles: a moments analysis short of the archive rung was admitted")
        record("plant_moments", "low", detail=OK_C, cache=_c)
        record("plant_moments", "archive", detail=OK_A, cache=_c)
        if status("plant_moments", cache=_c):
            bad.append("profiles: a moments analysis with its chain through the archive was refused: "
                       + "; ".join(status("plant_moments", cache=_c))[:200])
        if rungs_of("no_such_analysis") != RUNGS:
            bad.append("profiles: an unregistered analysis did not get the default rungs")

        want = ("noiseless", "n001", "n003", "n01", "n03", "n10", "low", "archive")
        if rungs_of("moment_window_bias") != want:
            bad.append(f"window-bias: the profile is {rungs_of('moment_window_bias')}, not the experimenter's grid")
        if "n300" in rungs_of("moment_window_bias"):
            bad.append("window-bias: a 3.0 rung entered a surface that is a bias table and not a death curve")
        for r, v in (("n001", 0.001), ("n003", 0.003)):
            if NOISE_SCALE.get(r) != v:
                bad.append(f"window-bias: rung {r} scales {NOISE_SCALE.get(r)}, not {v}")
        record("plant_window_bias", "noiseless", detail=OKN, cache=_c)
        try:
            record("plant_window_bias", "n10", detail=OK_C, cache=_c)
            bad.append("window-bias: 0.1 was recorded with 0.01 absent, so the required chain is not read")
        except LadderRefused:
            pass
        record("plant_window_bias", "n01", detail=OK_C, cache=_c)
        record("plant_window_bias", "n10", detail=OK_C, cache=_c)
        if status("plant_window_bias", cache=_c) == []:
            bad.append("window-bias: a surface short of the archive rung was admitted")
        record("plant_window_bias", "archive", detail=OK_A, cache=_c)
        if status("plant_window_bias", cache=_c):
            bad.append("window-bias: the full required chain was refused: "
                       + "; ".join(status("plant_window_bias", cache=_c))[:200])
    return bad


if __name__ == "__main__":
    import sys
    if "--self-test" in sys.argv:
        b = _self_test()
        for x in b:
            print(x)
        print(f"ladder_gate: self-test {'OK' if not b else 'FAILED'}")
        sys.exit(1 if b else 0)
    print(__doc__)


_IN_REAL_TRACES = False


@contextlib.contextmanager
def _clearance():
    global _IN_REAL_TRACES
    was, _IN_REAL_TRACES = _IN_REAL_TRACES, True
    try:
        yield
    finally:
        _IN_REAL_TRACES = was


def check_caller(loader: str) -> None:
    """Refuse a caller that reaches the archive without climbing the ladder."""
    import sys
    if _IN_REAL_TRACES:
        return
    f = sys._getframe(1)
    while f is not None:
        name = f.f_code.co_filename
        if "/rb5s6s/" in name:
            f = f.f_back
            continue
        base = pathlib.Path(name).name
        parts = pathlib.Path(name).parts
        if "tests" in parts or base.startswith("test_") or base == "conftest.py":
            return
        if base in PREDATES_THE_GATE:
            return
        raise LadderRefused(
            f"{base} called {loader} without climbing the ladder. Call "
            f"rb5s6s.ladder_gate.real_traces(<analysis id>, __file__) instead: it refuses "
            f"until the noiseless, low and archive rungs are recorded and read PASS. A new "
            f"harness cannot be born with a direct route to the archive, and PREDATES_THE_GATE "
            f"carries the ones that came before the gate and may only shrink.")
    return
