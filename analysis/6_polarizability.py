"""Step 6. Polarizabilities of 5S and 6S, the light shift of the line and the magic wavelengths.

Computes the dipole elements from 6S to 9P and above, then the sums over states, and varies every input within its
error. Writes results/matrix_elements.csv and results/polarizability.csv. Needs no measured data.
"""

import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rb5s6s.beam import GaussianBeam  # noqa: E402
from rb5s6s.constants import CM_PER_HARTREE, E_6S_CM  # noqa: E402
from rb5s6s.light_shift import shift  # noqa: E402
from rb5s6s.matrix_elements import IONIZATION_CM, continuum, coulomb_element, p_level  # noqa: E402
from rb5s6s.polarizability import ELEMENTS, P_LEVELS, WAVELENGTH_NM, alpha, delta_alpha, magic_wavelengths  # noqa: E402
from rb5s6s.tables import write_table  # noqa: E402

DRAWS = 1000
N_MAX = 40  # highest P level that is computed one by one
PAIR = (0.5, 1.5)


def high_levels():
    """Dipole elements from 6S to 9P and above, and the levels above 12P with the continuum as one line."""

    def ratio(n):  # literature value over computed value, mean of the two fine-structure levels
        return np.mean(
            [ELEMENTS["6S"][n][i][0] / coulomb_element(E_6S_CM, P_LEVELS[n][i], j) for i, j in enumerate(PAIR)]
        )

    factor, error = ratio(8), abs(ratio(7) - ratio(8)) / ratio(8)
    rows = []
    for n in range(9, N_MAX + 1):
        for j in PAIR:
            energy = p_level(n, j)
            element = factor * coulomb_element(E_6S_CM, energy, j)
            rows.append({"n": n, "j": j, "energy_cm": energy, "element_au": element, "error_au": error * element})

    photon = 0.5 * E_6S_CM / CM_PER_HARTREE

    def contribution(rows, omega):
        gap = np.array([(r["energy_cm"] - E_6S_CM) / CM_PER_HARTREE for r in rows])
        return float(np.sum(gap * np.array([r["element_au"] for r in rows]) ** 2 / (gap**2 - omega**2)) / 3.0)

    above = [r for r in rows if r["n"] > 12]
    # Above N_MAX the contributions of the levels fall as n^-3.
    top = [r for r in rows if r["n"] > N_MAX - 10]
    tail = contribution(top, 0.0) / ((N_MAX / (N_MAX - 10)) ** 2 - 1.0)
    limit = (IONIZATION_CM - E_6S_CM) / CM_PER_HARTREE
    static, dynamic = continuum(0.5 * E_6S_CM)
    rest_static = contribution(above, 0.0) + tail + static
    rest_dynamic = contribution(above, photon) + tail * limit**2 / (limit**2 - photon**2) + dynamic
    line = photon * CM_PER_HARTREE / math.sqrt(1.0 - rest_static / rest_dynamic)
    print(
        f"levels above 12P and continuum: static {rest_static:.2f} a.u., at 993 nm {rest_dynamic:.2f} a.u., "
        f"as one line at {line:.0f} cm^-1"
    )
    return rows


def one_draw(job):
    """The differential polarizability at 993 nm and the magic wavelengths for one draw of all inputs."""
    seed, together = job
    return [delta_alpha(seed=seed, pairs_together=together), *magic_wavelengths(seed, together)]


def main():
    write_table("matrix_elements", high_levels())

    jobs = [(seed, together) for together in (True, False) for seed in range(DRAWS)]
    with ProcessPoolExecutor() as pool:
        draws = np.array(list(pool.map(one_draw, jobs, chunksize=50))).reshape(2, DRAWS, -1)
    # The errors of a fine-structure pair may or may not move together. The larger of the two spreads is the error.
    low, high = np.percentile(draws, [16, 84], axis=1)
    errors = np.max(0.5 * (high - low), axis=0)
    center = [delta_alpha(), *magic_wavelengths()]

    per_au = -shift(0.8 * GaussianBeam(63e-6).peak_per_watt, 1.0)  # MHz per a.u. at 0.8 W and 63 um
    rows = [
        {
            "quantity": "alpha(5S), static",
            "value": alpha("5S", math.inf),
            "error": "",
            "unit": "a.u.",
            "literature": "318.79 +- 1.42, measured, Holmgren et al. 2010",
        },
        {
            "quantity": "tune-out wavelength of 5S",
            "value": brentq(lambda x: alpha("5S", x), 781.0, 794.0, xtol=1e-8),
            "error": "",
            "unit": "nm",
            "literature": "790.032326 +- 0.000032, measured, Leonard et al. 2015 and erratum 2017",
        },
        {"quantity": "alpha(5S) at 993 nm", "value": alpha("5S"), "error": "", "unit": "a.u.", "literature": ""},
        {"quantity": "alpha(6S) at 993 nm", "value": alpha("6S"), "error": "", "unit": "a.u.", "literature": ""},
        {
            "quantity": "alpha(6S) - alpha(5S) at 993 nm",
            "value": center[0],
            "error": errors[0],
            "unit": "a.u.",
            "literature": "+1093, calculated, Orson et al. 2021",
        },
    ]
    rows += [
        {"quantity": f"magic wavelength {i}", "value": center[i], "error": errors[i], "unit": "nm", "literature": ""}
        for i in (1, 2, 3)
    ]
    rows += [
        {
            "quantity": "light shift at 0.8 W and 63 um",
            "value": -center[0] * per_au,
            "error": errors[0] * per_au,
            "unit": "MHz",
            "literature": "-0.66, calculated, Orson et al. 2021",
        }
    ]
    write_table("polarizability", rows)
    print(f"drive wavelength {WAVELENGTH_NM:.3f} nm")
    for r in rows:
        print(
            f"{r['quantity']:<34}{r['value']:>12.4f}  {'+- %.4f' % r['error'] if r['error'] != '' else '':<12}"
            f"{r['unit']:<6}{r['literature']}"
        )


if __name__ == "__main__":
    main()
