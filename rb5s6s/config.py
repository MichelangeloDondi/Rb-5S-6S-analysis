"""Tunable analysis parameters and file paths."""

import os
from pathlib import Path

from .constants import (  # noqa: F401
    RHO_RETRO, RHO_RETRO_ERR, W0_BAND_M, W0_CENTRAL_M, transit_fwhm_from_w0)

# --------------------------------------------------------------------------
# Paths
# --------------------------------------------------------------------------
REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_RAW_DIR = REPO_ROOT / "data_raw"        # fixed dataset, tracked in git
MANIFEST_CSV = DATA_RAW_DIR / "MANIFEST.csv" # one row per unique trace
RESULTS_DIR = Path(os.environ.get("RB5S6S_RESULTS_DIR") or (REPO_ROOT / "results"))


class RepoDataMissing(RuntimeError):
    """Raised when a data-reading function is called without the repository data directory."""


def require_repo_data(what: str = "data_raw") -> Path:
    """Return the named repository data directory, or raise RepoDataMissing."""
    target = {"data_raw": DATA_RAW_DIR, "results": RESULTS_DIR}[what]
    if target.is_dir():
        return target
    raise RepoDataMissing(
        f"rb5s6s needs the repository's {what}/ directory, and it is not at "
        f"{target}. The pure-physics functions re-exported from `rb5s6s` work "
        f"without it, but anything that reads committed traces or results needs "
        f"the repository itself: clone "
        f"https://github.com/MichelangeloDondi/Rb-5S-6S-analysis and run from "
        f"inside it, or set RB5S6S_SOURCE_DATA_DIR if you are re-importing "
        f"the original dataset."
    )

SOURCE_DATA_DIR = Path(os.environ.get(
    "RB5S6S_SOURCE_DATA_DIR", "~/rb-2025-archive/data")).expanduser()
"""Machine-specific location of the original 2025 dataset."""


def results_fingerprint(results_dir=None):
    """Return a deterministic short hash over the git-tracked results CSVs.

    The figures are drawn from these tables.
    """
    import hashlib
    import subprocess
    d = Path(results_dir) if results_dir else RESULTS_DIR
    try:
        out = subprocess.run(["git", "-C", str(REPO_ROOT), "ls-files", "results/*.csv"],
                             capture_output=True, text=True, check=True).stdout
        rels = sorted(out.split())
    except Exception:                                   # no git available (for example a tarball): use the files on disk
        rels = sorted(str(p.relative_to(REPO_ROOT)) for p in d.glob("*.csv"))
    h = hashlib.sha256()
    for rel in rels:
        p = REPO_ROOT / rel
        if p.exists():
            h.update(rel.encode())
            h.update(p.read_bytes())
    return h.hexdigest()[:16]

# --------------------------------------------------------------------------
# Data ingest and quality control
# --------------------------------------------------------------------------
CSV_HEADER_LINES = 2
"""Agilent/Keysight InfiniiVision export format: 2 header lines ('x-axis,N' / 'second,Volt'),
then time,volts rows.
"""

QC_BASELINE_LOW_FRACTION = 0.20
"""Fraction of the lowest-voltage samples used for the robust baseline estimate in QC summaries
(the physics fits use a fitted background instead, so this only feeds quality metrics, not
results).
"""

TRACE_MIN_VALID_POINTS = 100
"""Loader minimum: a file with fewer valid samples is rejected with an error."""

QC_MIN_VALID_POINTS = 1990
"""Traces with fewer valid samples than this are flagged as defective.

The benign InfiniiVision edge dropout costs at most about 4 rows; more indicates truncation.
"""

QC_MAX_INTERIOR_DROPOUTS = 5
"""More interior (non-edge) empty-voltage rows than this flag the trace as a defective export.

This occurred once, in 4192nm_eom_070c3, with about 950 interior rows.
"""

QC_SMOOTH_W = 21
"""Boxcar width (samples; 10.5 ms) for peak/baseline QC metrics."""

QC_STRUCT_SMOOTH_W = 41
"""Stronger boxcar (20.5 ms) for the bump-counting metric."""

QC_WING_FRACTION = 0.10
"""Samples whose smoothed signal is below this fraction of the peak height count as 'wings'
(baseline/noise territory).
"""

QC_MAJOR_PEAK_FRAC = 0.50
"""A bump counts as 'major' when the strongly-smoothed trace rises above this fraction of the
peak (hysteresis high threshold).
"""

QC_MAJOR_VALLEY_FRAC = 0.25
"""The bump counter re-arms only after the trace falls below this fraction (hysteresis low
threshold).
"""

QC_PROVISIONAL_NOISE_GAIN = 5.0
"""Provisional signal-dependent noise scale used only by the glitch detector.

sigma(V) ~ sigma_wing * (1 + gain * V/height).
"""

QC_SPIKE_Z = 10.0
"""Point-glitch threshold, in units of the provisional sigma."""

QC_STEP_WING_NSIGMA = 3.0
"""Step detection runs only where the smoothed signal is below this many wing sigmas above
baseline, that is, where the trace is free of signal.
"""

QC_STEP_CHUNK_SAMPLES = 40
QC_STEP_Z = 7.0
"""Contiguous signal-free wing segments are linearly detrended, then chunked
(QC_STEP_CHUNK_SAMPLES each); a level step shows as an adjacent-chunk median jump above
QC_STEP_Z times its standard error.
"""

QC_CLIP_RUN_MAX = 4
"""Consecutive samples at the global maximum that count as ADC clipping.

A noisy unclipped peak reaches the maximum in 1-2 samples; a flat top reaches it in many.
"""

QC_EDGE_MARGIN_MS = 25.0
"""Minimum distance of the half-max edge from the window end; below this the line is considered
cut off by the acquisition window.
"""

QC_MIN_SNR = 8.0
"""Minimum signal-to-noise ratio for reporting a trace."""

QC_LF_RATIO_MAX = 1.5
"""Flag when the direct (detrended) wing sd exceeds the difference-based wing sd by this factor.

White noise gives about 1. Pickup at 50/100 Hz, oscillations and drift raise it, since they
are nearly invisible to sample-to-sample differences.
"""

QC_SLOPE_FRAC_MAX = 0.05
"""Flag when |baseline slope| x window exceeds this fraction of the line height.

A linear fitted background absorbs small slopes; a slope of 5% or more needs inspection.
"""

QC_SIBLING_MAD_FLOOR_FRAC = 0.02
"""Lower bound of the group MAD as a fraction of the median metric value (see
qc.sibling_zscores).
"""

QC_COMB_LAG_MS = (110.0, 190.0)
"""Autocorrelation lag window (ms) where the comb periodicity (about 147 ms tooth spacing)
must appear for RF-on frequency rulers.
"""

QC_COMB_SCORE_RFON_MIN = 0.15
"""An RF-on ruler must show at least this autocorrelation peak in the comb-lag window;
otherwise the comb is unusable.
"""

QC_COMB_SCORE_RFOFF_MAX = 0.35
"""An RF-off trace with more comb periodicity than this is suspect (possible error in the
RF-state label).
"""

# --------------------------------------------------------------------------
# Noise model
# --------------------------------------------------------------------------
NOISE_NBINS = 10
"""Signal-level quantile bins for the sigma(V) curve."""

NOISE_MIN_BIN_SAMPLES = 40
"""Bins with fewer second-difference samples than this are dropped.

Their MAD estimate of sigma is too unstable to constrain the noise law.
"""

NOISE_BIC_MARGIN = 6.0
"""The quadratic (multiplicative-noise) term c*V^2 enters only when it improves the BIC by at
least this margin, which is strong evidence on the Kass-Raftery scale. Below the margin the
two-parameter shot-noise law is used.
"""

NOISE_MAX_LAG = 50
NOISE_ACF_TRUNC = 0.05
"""Wing-ACF integration for tau_int stops at NOISE_MAX_LAG samples or when the autocorrelation
drops below NOISE_ACF_TRUNC (standard truncated estimator, which avoids summing pure noise
tails).
"""

# --------------------------------------------------------------------------
# Frequency-axis (ruler) fits
# --------------------------------------------------------------------------
RULER_DELTA_RANGE_MS = (130.0, 165.0)
"""Search window for the comb tooth spacing."""

RULER_DELTA_FALLBACK_MS = 147.0
"""Initial spacing used when the autocorrelation of a trace is too weak to seed it."""

RULER_ACF_MIN_SCORE = 0.10
"""Minimum autocorrelation peak in the search window for the autocorrelation seed to be used."""

RULER_TOOTH_WIDTH_INIT_MS = 55.0
"""Initial shared tooth width. The teeth are the spectral line, about 50-65 ms wide at the
campaign conditions.
"""

RULER_FREE_MIN_HEIGHT_FRAC = 0.15
"""In the free-center diagnostic, a tooth is freed only if its constrained height exceeds this
fraction of the block's tallest tooth. This keeps the nonlinearity map from fitting spurious outer
teeth to noise.
"""

RULER_NLMAP_NBINS = 12
"""Window-position bins for the pooled sweep-nonlinearity map nu(t)."""

RULER_FOLD_SEED = "proximity"
"""Rule that numbers the teeth of a comb fit: `amplitude` or `proximity`."""

RULER_MOD_DEPTH_2BETA = 1.569
"""Modulation depth of the drive, expressed as 2 beta."""

RULER_TOP3_GATED = False
"""Whether the top-three amplitude verdict is applied to the calibration (True) or only
recorded (False).
"""

RULER_TOP3_TIE_SIGMA = 1.0
"""Tie allowance for the top-three tooth-amplitude rule, in units of the residual RMS of the fit."""

RULER_REINDEX_CHI2_TOL = 1e-3
"""How much a re-indexed comb fit may worsen chi2_red and still be accepted, as a fraction of the
chi2_red of the failing fit.
"""

RULER_REINDEX_MAX_TRIALS = 5
"""Maximum number of refits per trace in the re-indexing sequence: four comb-phase shifts
(j = -2, -1, +1, +2) plus one refit with excision.
"""

# --- residual-tail trimmer (rb5s6s/trim.py) ---
TRIM_SMOOTH_W = 21
"""Boxcar width (samples) the trimmer smooths residuals with."""

TRIM_CUSUM_DRIFT = 0.5


TRIM_CUSUM_H = 8.0
"""Cumulative-sum threshold, in accumulated sample sigmas."""

TRIM_MIN_RUN = 40
"""Samples the cumulative sum must keep rising after an onset before the excursion counts as
sustained. 40 samples is 20 ms at the campaign sampling interval, below the narrowest feature
the apparatus can produce, so a run shorter than this never removes physical signal.
"""

TRIM_CORE_GUARD_FWHM_MULT = 1.0
"""Fitted full widths on each side of the fitted structure that the trimmer never enters."""

# --- group outlier rule, with thresholds calibrated against the null distribution ---
OUTLIER_ALPHA = 0.05
"""Two-sided significance of the group outlier test, before the Bonferroni correction over the
n members of the group and the m statistics tested on each.
"""

OUTLIER_THRESHOLDS = {
    "group": {
        (4, 1): 6.909, (5, 1): 7.926, (6, 1): 5.530, (7, 1): 5.854, (8, 1): 4.915,
        (4, 2): 9.902, (5, 2): 11.411, (6, 2): 7.163, (7, 2): 7.611, (8, 2): 6.072,
    },
    "sibling": {
        (4, 1): 61.520, (5, 1): 13.847, (6, 1): 13.004, (7, 1): 8.252, (8, 1): 8.102,
        (4, 2): 122.507, (5, 2): 19.884, (6, 2): 18.771, (7, 2): 10.677, (8, 2): 10.506,
    },
}
"""Deviation above which the most deviant of n group members is removed, keyed by the scaling the
deviation carries, then by the group size n and the number of statistics m tested on each
member.
"""

OUTLIER_MIN_GROUP = 4
"""Smallest group size to which the outlier rule is applied."""

OUTLIER_MAD_FLOOR_FRAC = 1e-3
"""Lower bound of the scaled median absolute deviation of the ruler spacing, as a fraction of
the group median. It prevents a group in close agreement from dividing by nearly zero and
creating a spurious outlier.
"""

FIT_HALFWIDTH_FWHM_MULT = 3.5
"""Fit half-width = this multiple of the trace's measured FWHM. At 3.5 FWHM the Lorentzian
wings are truncated at about 1%.
"""

FIT_HALFWIDTH_MIN_MHZ = 9.0
"""Lower bound of the fit half-width (transition axis), so that a noisy FWHM estimate of a
weak line does not shrink the window below a few core widths.
"""

FIT_HALFWIDTH_MAX_MHZ = 25.0
"""Upper bound of the fit half-width (transition axis). It stays well below the mirror
separation of about 40 MHz, so the window excludes the mirror even for an anomalously broad
line.
"""

TRANSIT_FWHM_ASSUMED_MHZ = transit_fwhm_from_w0(W0_CENTRAL_M, 110.0)
"""Central transit FWHM at 110 C (transition axis, bare kernel); it scales as sqrt(T) at other
temperatures.
"""

RAMP_GEOMETRY_CONFIGS_UM = {
    "L (60 um, config)": 60.0,
    # the M entry follows the adopted waist, so it stays consistent with the prior
    f"M ({W0_CENTRAL_M * 1e6:.0f} um, recorded)": W0_CENTRAL_M * 1e6,
    "S (16 um, config)": 16.0,
}
"""Beam-waist configurations for the ramp-geometry predictions (run_ramp_geometry.py)."""

RAMP_COLLECTION_HALFLENGTH_MM_ENVELOPE = (1.0, 2.0, 4.0)
"""Z_c is a derived quantity: for a lens imaging the beam onto the detector it is the axial
field of view L_par/(2M), M = v/u with 1/u + 1/v = 1/f, where L_par is the detector's active
extent ALONG the beam image.
"""

RAMP_PMT_CATHODE_MM = (3.0, 12.0)
"""R636-10 photocathode rectangle (short, long axis), datasheet TPMS1016E."""

RAMP_RELAY_MAGNIFICATION_ENVELOPE = (1.9, 2.8)
"""M = f2/f1 for the proposed two-lens relay, with f1 = 18 mm and f2 = 35-50 mm."""

# --------------------------------------------------------------------------
# Reproducibility
# --------------------------------------------------------------------------
RNG_SEED = 20260711
"""Seed used for every stochastic step (synthetic data, Monte Carlo error propagation)."""
