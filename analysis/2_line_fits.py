"""Step 2. Widths of the line in each of the 32 conditions.

The sweeps of a condition are fitted together with the trajectory-resolved line at the assumed waist. Writes
results/line_fits.csv. Needs the raw traces and step 1.
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rb5s6s.campaign import fit_campaign, load_campaign  # noqa: E402
from rb5s6s.constants import PEAKS  # noqa: E402
from rb5s6s.density import density  # noqa: E402
from rb5s6s.line import Lines, fwhm  # noqa: E402
from rb5s6s.noise import correlation_time  # noqa: E402
from rb5s6s.tables import write_table  # noqa: E402


def main():
    lines = Lines()
    rows = []
    for r in load_campaign():
        peak, temperature, power = r.key
        isotope = PEAKS[peak]["isotope"]
        fit, exact = fit_campaign([r], lines), fit_campaign([r], lines, exact_axis=True)
        a, b = ("collisional", r.key), ("laser2", r.key)
        width, laser2 = fit[a], fit[b]

        def profile(collisional, laser_squared):
            return lines(temperature, isotope).profile(collisional, np.sqrt(laser_squared))

        def total(collisional, laser_squared):
            return fwhm(profile(collisional, laser_squared))

        slope = np.array(
            [
                (total(width + 0.01, laser2) - total(width, laser2)) / 0.01,
                (total(width, laser2 + 0.05) - total(width, laser2)) / 0.05,
            ]
        )
        pair = [fit.names.index(a), fit.names.index(b)]
        covariance = fit.covariance[np.ix_(pair, pair)] * max(fit.chi2 / fit.dof, 1.0)
        rows.append(
            {
                "series": r.block[0],
                "peak": peak,
                "isotope": isotope,
                "F": PEAKS[peak]["F"],
                "temperature_C": temperature,
                "power_mW": power,
                "density_1e12_cm3": density(temperature),
                "traces": len(r.traces),
                "height_V": np.median([t["height"] for t in fit.traces.values()]) * profile(width, laser2).max(),
                "noise_a2": r.noise[0],
                "noise_b": r.noise[1],
                "total_mhz": total(width, laser2),
                "total_err_mhz": np.sqrt(slope @ covariance @ slope),
                "collisional_mhz": width,
                "collisional_err_mhz": fit.error(a),
                "collisional_err_noise_mhz": exact.error(a),  # the part of the noise, with an exact frequency axis
                "laser_mhz": np.sqrt(laser2),
                "laser_err_mhz": fit.error(b) / (2.0 * np.sqrt(laser2)) if laser2 > 0.01 else "",
                "chi2_red": exact.chi2 / exact.dof,
                "residual_correlation_samples": np.median(
                    [correlation_time(t["residuals"]) for t in fit.traces.values()]
                ),
            }
        )
    write_table("line_fits", rows)


if __name__ == "__main__":
    main()
