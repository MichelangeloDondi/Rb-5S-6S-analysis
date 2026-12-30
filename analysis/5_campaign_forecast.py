"""Step 5. Uncertainty of the self-broadening coefficient that a new campaign would reach.

Two forecasts with the digital twin, without random numbers: the covariance of a fit to noise-free spectra is the
uncertainty that a measurement reaches on average.

1. One sweep with the modulator always on. The sidebands give the frequency scale of this sweep, and the question is how
   much the collisional width suffers. Writes results/sideband_sweeps.csv.
2. The 32 conditions of 2025 with more sweeps in each and with better calibrations. The fit gives the part of the noise
   and of the frequency axis, and its change with the assumed waist gives the part of the waist. The relative
   uncertainty of the vapor density applies to the coefficient itself. Writes results/campaign_forecast.csv.

Needs steps 1 and 2 and no raw traces.
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
from scipy.special import jv

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rb5s6s.campaign import HALF_WINDOW, fit_campaign  # noqa: E402
from rb5s6s.constants import MODULATION_MHZ, PEAKS, WAIST  # noqa: E402
from rb5s6s.density import density, relative_error  # noqa: E402
from rb5s6s.line import Lines, interpolate  # noqa: E402
from rb5s6s.noise import noise  # noqa: E402
from rb5s6s.tables import write_table  # noqa: E402
from rb5s6s.twin import SAMPLE_MHZ, Truth, settings_2025, simulate  # noqa: E402

SWEEPS = (5, 10, 20, 50, 100, 200, 500)  # per condition. The campaign of 2025 recorded five
INDEX = 1.0  # modulation index of the two photons together
SIDEBAND_COST = 1.1  # increase of the statistical error with sidebands, from forecast 1
SIDEBAND_SCALE = 2e-3  # error of the frequency scale of one sweep, the median of the 32 conditions in forecast 1

#: Relative errors of the frequency axis (from sweep to sweep, and common to a block) and of the vapor density, the
#: error of the waist in um, and a factor for the statistical error
DESIGNS = {
    "as in 2025": (None, None, relative_error(), 1.0, 1.0),
    "frequency scale in every sweep and measured waist": (SIDEBAND_SCALE, 2e-4, relative_error(), 0.4, SIDEBAND_COST),
    "and thermometer calibrated to 0.5 C": (
        SIDEBAND_SCALE,
        2e-4,
        relative_error(thermometer_C=0.5),
        0.4,
        SIDEBAND_COST,
    ),
    "and vapor density from absorption": (SIDEBAND_SCALE, 2e-4, 0.02, 0.4, SIDEBAND_COST),
}


def one_sweep(setting, truth, sidebands: bool) -> tuple[float, float]:
    """Standard errors of the collisional width in MHz and of the frequency scale for a single sweep.

    With sidebands the frequency scale and the height of every replica of the line are free, and the whole sweep over
    85 MHz is used. Without them the scale is known exactly and one line is fitted in the window of the 2025 analysis.
    """
    peak, temperature, _ = setting.key
    line = truth.lines(temperature, PEAKS[peak]["isotope"])
    profile, d_collisional, d_laser2, d_nu = line.derivatives(truth.beta * density(temperature), truth.laser**2)
    orders = np.arange(-3, 4) if sidebands else np.array([0])
    weights = jv(orders, INDEX) ** 2 if sidebands else np.array([1.0])
    reach = 42.5 if sidebands else HALF_WINDOW
    nu = np.arange(-reach, reach, SAMPLE_MHZ)

    def copies(curve):
        return [setting.height / profile.max() * interpolate(curve, nu - MODULATION_MHZ * k) for k in orders]

    lines = copies(profile)
    slope = weights @ copies(d_nu)
    columns = [weights @ copies(d_collisional), weights @ copies(d_laser2), slope, np.ones_like(nu), nu, *lines]
    columns += [slope * nu] if sidebands else []
    design = np.column_stack(columns) / noise(weights @ lines, setting.noise)[:, None]
    scale = np.linalg.norm(design, axis=0)
    errors = np.sqrt(np.diag(np.linalg.inv((design / scale).T @ (design / scale)))) / scale
    return float(errors[0]), float(errors[-1]) if sidebands else 0.0


def uncertainty(job):
    """Standard error of beta and beta itself, in kHz per 1e12 cm^-3, for one design and number of sweeps."""
    design, sweeps, exact = job
    scatter, block, _, _, cost = DESIGNS[design]
    # Five simulated sweeps stand for many. Their noise and the scatter of their axes are reduced instead.
    gain = sweeps / 5
    settings = [
        replace(
            s,
            sweeps=5,
            noise=tuple(cost**2 * n / gain for n in s.noise),
            axis_error=block or s.axis_error,
            sweep_scatter=(scatter or s.sweep_scatter) / np.sqrt(gain),
        )
        for s in settings_2025()
    ]
    truth = Truth()
    fit = fit_campaign(simulate(settings, truth, None), truth.lines, density_law=True, exact_axis=exact)
    return 1e3 * fit.error("beta"), 1e3 * fit["beta"]


def change_with_waist() -> float:
    """Change of beta in kHz per 1e12 cm^-3 when the fit assumes a waist that is 1 um too large."""
    truth = Truth()
    records = simulate(settings_2025(), truth, None)
    found = [fit_campaign(records, lines, density_law=True)["beta"] for lines in (truth.lines, Lines(WAIST + 1e-6))]
    return 1e3 * (found[1] - found[0])


def main():
    truth, rows = Truth(), []
    for s in settings_2025():
        known, (free, scale) = one_sweep(s, truth, False)[0], one_sweep(s, truth, True)
        rows.append(
            {
                "peak": s.key[0],
                "temperature_C": s.key[1],
                "power_mW": s.key[2],
                "width_err_known_scale_khz": 1e3 * known,
                "width_err_sidebands_khz": 1e3 * free,
                "scale_err_sidebands_percent": 100.0 * scale,
            }
        )
        if s.key == ("4192", 130, 225):
            print(
                f"one sweep at 130 C, 225 mW: error of the collisional width {1e3 * known:.0f} kHz with a known scale, "
                f"{1e3 * free:.0f} kHz with sidebands, which give the scale to {100 * scale:.2f} percent"
            )
    write_table("sideband_sweeps", rows)
    print(f"median error of the scale: {np.median([r['scale_err_sidebands_percent'] for r in rows]):.2f} percent")

    slope = change_with_waist()
    jobs = [(design, n, exact) for design in DESIGNS for n in SWEEPS for exact in (True, False)]
    with ProcessPoolExecutor() as pool:
        found = dict(zip(jobs, pool.map(uncertainty, jobs)))
    rows = []
    for design, (_, _, vapor, waist, _) in DESIGNS.items():
        for n in SWEEPS:
            statistics, (both, beta) = found[design, n, True][0], found[design, n, False]
            parts = {
                "noise_khz": statistics,
                "frequency_axis_khz": np.sqrt(max(both**2 - statistics**2, 0.0)),
                "vapor_density_khz": vapor * beta,
                "waist_khz": abs(slope) * waist,
            }
            rows.append(
                {
                    "design": design,
                    "sweeps_per_condition": n,
                    **parts,
                    "total_khz": np.sqrt(sum(p**2 for p in parts.values())),
                }
            )
    write_table("campaign_forecast", rows)
    print(f"change of beta for a waist that is 1 um too large: {slope:+.2f} kHz per 1e12 cm^-3")
    for r in rows:
        print("  ".join(f"{k} {v:.3f}" if isinstance(v, float) else f"{k} {v}" for k, v in r.items()))


if __name__ == "__main__":
    main()
