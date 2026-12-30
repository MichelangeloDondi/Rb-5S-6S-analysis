"""Chapter 18, measured lines. The asymmetry of the 2S-6P lines of hydrogen by the light force, from the shape alone.

The data set of L. Maisenbacher et al. is published (doi 10.5281/zenodo.15874385, CC BY 4.0). Unpack its inner archive
2026-01-03_condensed_dataset.zip and set RB5S6S_HYDROGEN to the folder.

python measured.py          results/measured_*.csv and an example in data/published, two minutes on five processors
python measured.py tests    results/measured_tests.csv: simulated scans, and the interference at the wrong angle

A scan holds 32 lines, recorded at the same time by 2 detectors in 16 groups of speeds. Each line gets a Voigt profile
of its own. All lines of a scan share the flux of the atoms, which changes by about one percent from point to point.
The residual is compared with the odd part of the lines that the authors calculated: once for the light force, once for
the interference of the two upper levels. The result is the measured over the calculated size of each. The authors show
the agreement of both without a number in Extended Data Fig. 1 of their paper (arXiv 2602.14980).
"""

import csv
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.special import wofz

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.report import write_rows  # noqa: E402

FOLDER = Path(os.environ.get("RB5S6S_HYDROGEN", "."))
EXAMPLE = HERE.parents[1] / "data" / "published" / "hydrogen_2s6p" / "example_line.csv"
#: Groups of scans with the beam at a right angle: line, angle of the polarization, power of one beam in µW
GROUPS = {
    **{g: ("6P1/2", 56.5, p) for g, p in (("G1A", 30), ("G1B", 30), ("G1C", 30), ("G2", 20), ("G3", 10))},
    **{g: ("6P1/2", 146.5, p) for g, p in (("G4", 30), ("G5", 20), ("G6", 10))},
    **{g: ("6P3/2", 56.5, p) for g, p in (("G7A", 15), ("G7B", 15), ("G8", 10), ("G9", 5))},
    **{g: ("6P3/2", 146.5, p) for g, p in (("G10", 15), ("G11", 10), ("G12", 5))},
}
KINDS = ("LFS", "BM")  # light force and interference, as the authors call their files
NAMES = ("light_force", "interference")
SPEED = np.tile((np.arange(1, 17) - 8.5) / 7.5, 2)  # from the fast to the slow groups of both detectors
WHITE, TILT = (0.0105, 0.0135, 0.0175), (0.003, 0.0055, 0.009)  # sizes of the noise of the flux that are tried
NEAR = 9.5  # MHz, window of the moments


def read(path):
    with open(path, encoding="utf-8") as f:
        return np.array(list(csv.reader(f))[1:], float)


def voigt(x, p):
    """Voigt profiles with height, center, Lorentzian and Gaussian width and background, and their derivatives."""
    height, center, lorentz, gauss, ground = (p[..., k, None] for k in range(5))
    root = np.sqrt(2.0) * gauss
    z, z0 = (x - center + 1j * lorentz) / root, 1j * lorentz / root
    w, w0 = wofz(z), wofz(z0)
    slope, slope0 = (2j / np.sqrt(np.pi) - 2 * a * b for a, b in ((z, w), (z0, w0)))
    line, top = w.real / w0.real, w0.real
    rows = [
        line,
        -height * (slope / root).real / top,
        height * ((1j * slope / root).real - line * (1j * slope0 / root).real) / top,
        -height * ((slope * z).real - line * (slope0 * z0).real) / gauss / top,
        np.ones_like(line),
    ]
    return ground + height * line, np.stack(rows, -1)


def fit(x, y, steps=40):
    """Voigt profiles for many lines at once. Every sample has the weight of its counts."""
    low, high, one = y.min(-1), y.max(-1), np.ones(y.shape[:-1])
    p = np.stack([high - low, 0 * one, 2.0 * one, 2.5 * one, np.maximum(low, 1e-9)], -1)
    (f, slopes), damp = voigt(x, p), 1e-3 * one
    for _ in range(steps):
        weight = 1.0 / np.maximum(f, 1e-3 * high[..., None])
        matrix = np.einsum("...na,...n,...nb->...ab", slopes, weight, slopes)
        size = np.einsum("...aa->...a", matrix) * damp[..., None] + 1e-12
        right = np.einsum("...na,...n->...a", slopes, weight * (y - f))
        q = p + np.linalg.solve(matrix + size[..., None] * np.eye(5), right[..., None])[..., 0]
        q[..., 2:4] = np.abs(q[..., 2:4]) + 1e-6
        f1, slopes1 = voigt(x, q)
        better = (weight * (y - f1) ** 2).sum(-1) <= (weight * (y - f) ** 2).sum(-1) * (1 + 1e-12)
        p, f = np.where(better[..., None], q, p), np.where(better[..., None], f1, f)
        slopes = np.where(better[..., None, None], slopes1, slopes)
        damp = damp * np.where(better, 0.2, 10.0)
    return p, f, slopes


def rests(group):
    """Residuals of a Voigt profile for the calculated lines, relative to their height, for both kinds and all 32
    lines."""
    out = []
    for kind in KINDS:
        (path,) = (FOLDER / group / "Sim").glob(f"*_{kind}_offset_sim.csv")
        data = read(path)
        x, y = 1e-6 * data[:, 0], 1e4 * data[:, 1:33].T / data[:, 1:33].max()
        p, f, _ = fit(np.broadcast_to(x, y.shape), y)
        _, keep = np.unique(x, return_index=True)
        out.append([CubicSpline(x[keep] - c[1], ((v - g) / c[0])[keep]) for c, v, g in zip(p, y, f)])
    return out


def halves(spline, u):
    """Odd and even part of a spline at the distances u."""
    low, high = spline.x[0], spline.x[-1]
    right, left = spline(np.clip(u, low, high)), spline(np.clip(-u, low, high))
    return 0.5 * (right - left), 0.5 * (right + left)


def load(group, counts_of=None, interference=None):
    """Complete scans of a group with the fits of their lines and the calculated parts for these heights and centers.

    `counts_of` replaces the measured counts by a function of them, and `interference` names the group whose calculated
    interference is used in place of its own.
    """
    data = [read(path) for path in sorted((FOLDER / group / "Exp").glob("*_exp.csv"))]
    counts = np.array([d[:, 4:36].T for d in data])
    valid = counts.min(2) >= 0
    keep = valid.sum(1) >= 16
    x = np.repeat(np.array([1e-6 * d[:, 0] for d in data])[keep, None], 32, 1)
    y, valid = np.where(valid[keep, :, None], counts[keep], 1.0), valid[keep]
    y = y if counts_of is None else counts_of(x, y)
    p, f, slopes = fit(x, y)
    parts = np.zeros((2, 2, *y.shape))  # kind, odd or even
    for k, splines in enumerate((rests(group)[0], rests(interference or group)[1])):
        for c, spline in enumerate(splines):
            parts[k, :, :, c] = p[:, c, 0, None] * np.array(halves(spline, x[:, c] - p[:, c, 1, None]))
    return {"x": x, "y": y, "valid": valid, "p": p, "f": f, "slopes": slopes, "odd": parts[:, 0], "even": parts[:, 1]}


def reduced(lines, s, flux, spread):
    """Equations of one scan for the sizes of the two odd parts, when all other parameters are fitted.

    These are for every line the profile and the size of the two even parts, and at every frequency the flux of the
    atoms and its slope with the speed, whose changes have the sizes `flux`. `spread` is the variance of the counts of
    each line over that of independent counts. Returns the matrix, the right side, minus twice the logarithm of the
    likelihood, and the variances for the next `spread`.
    """
    v = lines["valid"][s]
    f, odd = lines["f"][s][v], lines["odd"][:, s][:, v]
    rest, weight = lines["y"][s][v] - f, 1.0 / (np.maximum(f, 1.0) * spread[v, None])
    own = np.concatenate([lines["slopes"][s][v], np.moveaxis(lines["even"][:, s][:, v], 0, -1)], -1)
    count, n, m = own.shape
    common = np.stack([f, f * SPEED[v, None]])
    a, size = count * m, count * m + 2 * n
    matrix, right = np.zeros((size, size)), np.zeros((size, 3))
    signals = np.stack([*odd, rest], -1)
    blocks = np.einsum("cna,cn,cnb->cab", own, weight, own)
    for i, block in enumerate(blocks):
        matrix[i * m : (i + 1) * m, i * m : (i + 1) * m] = block
    matrix[:a, a:] = np.einsum("cna,cn,kcn->cakn", own, weight, common).reshape(a, 2 * n)
    matrix[a:, :a] = matrix[:a, a:].T
    for j in range(2):
        for k in range(2):
            here = (weight * common[j] * common[k]).sum(0) + (j == k) / flux[j] ** 2
            matrix[a + j * n : a + (j + 1) * n, a + k * n : a + (k + 1) * n] = np.diag(here)
    right[:a] = np.einsum("cna,cn,cnq->caq", own, weight, signals).reshape(a, 3)
    right[a:] = np.einsum("kcn,cn,cnq->knq", common, weight, signals).reshape(2 * n, 3)
    scale = np.sqrt(np.diag(matrix))
    root = np.linalg.cholesky(matrix / np.outer(scale, scale) + 1e-10 * np.eye(size))
    half = np.linalg.solve(root, right / scale[:, None])
    left = np.einsum("cnp,cn,cnq->pq", signals, weight, signals) - half.T @ half
    solved = np.linalg.solve(root.T, half[:, 2]) / scale
    logarithm = left[2, 2] + 2 * np.log(np.diag(root) * scale).sum() + 2 * n * np.log(np.prod(flux))
    logarithm -= np.log(weight).sum()
    still = rest - np.einsum("cna,ca->cn", own, solved[:a].reshape(count, m))
    still -= np.einsum("kcn,kn->cn", common, solved[a:].reshape(2, n))
    variances = np.full(32, np.nan)
    variances[v] = (still**2 * weight).sum(1) * spread[v] / (n - m)
    return left[:2, :2], left[:2, 2], logarithm, variances


def hermite(u, order, width=3.0):
    values = [np.ones_like(u), 2 * u / width]
    for k in range(2, order + 1):
        values.append(2 * u / width * values[-1] - 2 * (k - 1) * values[-2])
    return values[order] * np.exp(-0.5 * (u / width) ** 2)


def powers(*orders):
    return lambda u: [np.where(np.abs(u) < NEAR, np.sign(u) * np.abs(u / NEAR) ** k, 0.0) for k in orders]


BANDS = ((0.5, 2.5), (2.5, 4.0), (4.0, 6.2), (6.2, 10.0))  # MHz
FAMILIES = {
    "third moment": powers(3),
    "moments 3, 5 and 7": powers(3, 5, 7),
    "moments 0.5, 1.5 and 2.5": powers(0.5, 1.5, 2.5),
    "four windows": lambda u: [np.sign(u) * ((np.abs(u) > a) & (np.abs(u) <= b)) for a, b in BANDS],
    "three sine functions": lambda u: [np.where(np.abs(u) < NEAR, np.sin(k * np.pi * u / 12), 0.0) for k in (1, 2, 3)],
    "Hermite 3, 5 and 7": lambda u: [hermite(u, k) for k in (3, 5, 7)],
}


def by_moments(lines, s, flux, spread):
    """The same equations from odd moments of the residuals of every line, for each family."""
    v = lines["valid"][s]
    f, odd = lines["f"][s][v], lines["odd"][:, s][:, v]
    rest, weight = lines["y"][s][v] - f, 1.0 / (np.maximum(f, 1.0) * spread[v, None])
    own = np.concatenate([lines["slopes"][s][v], np.moveaxis(lines["even"][:, s][:, v], 0, -1)], -1)
    matrix = np.einsum("cna,cn,cnb->cab", own, weight, own)
    scale = np.sqrt(np.einsum("caa->ca", matrix))
    matrix = matrix / scale[:, :, None] / scale[:, None] + 1e-10 * np.eye(own.shape[2])
    own = own / scale[:, None]
    n = f.shape[1]
    after = np.eye(n) - np.einsum("cna,cam->cnm", own, np.linalg.solve(matrix, np.einsum("cna,cn->can", own, weight)))
    u, out = lines["x"][s][v] - lines["p"][s][v][:, 1, None], {}
    for name, family in FAMILIES.items():
        rule = np.einsum("kcn,cnm->ckm", np.array(family(u)), after) / f.max(1)[:, None, None]
        k = rule.shape[1]
        values = np.einsum("ckn,cn->ck", rule, rest).ravel()
        expected = np.einsum("ckn,qcn->ckq", rule, odd).reshape(-1, 2)
        covariance = np.zeros((values.size, values.size))
        for i, block in enumerate(np.einsum("ckn,cn,cln->ckl", rule, 1.0 / weight, rule)):
            covariance[i * k : (i + 1) * k, i * k : (i + 1) * k] = block
        for common, size in zip((f, f * SPEED[v, None]), flux):
            response = np.einsum("ckn,cn->ckn", rule, common).reshape(-1, n)
            covariance += size**2 * response @ response.T
        covariance += 1e-9 * np.trace(covariance) / values.size * np.eye(values.size)
        weights = np.linalg.solve(covariance, expected)
        out[name] = weights.T @ expected, weights.T @ values
    return out


def analyze(group):
    """All scans of a group, with the noise of the flux and of the counts that has the largest likelihood."""
    lines, spread, flux = load(group), np.ones(32), (WHITE[1], TILT[1])
    scans = range(len(lines["x"]))
    for _ in range(2):
        spread = np.nanmean([reduced(lines, s, flux, spread)[3] for s in scans[:150]], 0)
        chance = {(a, b): sum(reduced(lines, s, (a, b), spread)[2] for s in scans[:80]) for a in WHITE for b in TILT}
        flux = min(chance, key=chance.get)
    size = [max(np.abs(halves(spline, np.linspace(0, 15, 301))[0]).max() for spline in kind) for kind in rests(group)]
    full = [reduced(lines, s, flux, spread)[:2] for s in scans]
    return group, full, [by_moments(lines, s, flux, spread) for s in scans], size, flux


def combined(equations):
    """Sizes of both odd parts over the calculated ones, and their errors."""
    covariance = np.linalg.inv(sum(m for m, _ in equations))
    return covariance @ sum(r for _, r in equations), np.sqrt(np.diag(covariance))


def random_signs(equations, draws=20000):
    """Share of random signs of the scans that give a light force as large as the measured one."""
    covariance = np.linalg.inv(sum(m for m, _ in equations))
    each = np.array([covariance[0] @ r for _, r in equations])
    signs = np.random.default_rng(5).choice([-1.0, 1.0], size=(draws, each.size))
    return np.mean(np.abs(signs @ each) >= abs(each.sum())), (signs @ each).std()


def simulated(arguments):
    """Equations of scans that follow the calculated lines of one kind, with the noise of the flux and of the counts."""
    group, kind, seed = arguments
    rng, flux = np.random.default_rng(seed), (WHITE[1], TILT[1])
    (path,) = (FOLDER / group / "Sim").glob(f"*_{KINDS[kind]}_offset_sim.csv")
    data = read(path)
    grid, lines = 1e-6 * data[:, 0], data[:, 1:33].T
    p, _, _ = fit(np.broadcast_to(grid, lines.shape), 1e4 * lines / lines.max())
    splines = rests(group)[kind]

    def counts(x, y):
        clean = voigt(x, np.broadcast_to(p, (*y.shape[:2], 5)))[0]
        for c, spline in enumerate(splines):
            u = np.clip(x[:, c] - p[c, 1], spline.x[0], spline.x[-1])
            clean[:, c] += p[c, 0] * spline(u)
        clean *= y.max(2, keepdims=True) / clean.max(2, keepdims=True)
        noise = [size * rng.normal(size=(len(y), 1, y.shape[2])) for size in flux]
        return rng.poisson(clean * (1.0 + noise[0] + noise[1] * SPEED[:, None])).astype(float)

    scans = load(group, counts)
    return [reduced(scans, s, flux, np.ones(32))[:2] for s in range(len(scans["x"]))]


def wrong_angle(arguments):
    """Equations of the scans of a group with the interference that is calculated for another angle."""
    group, other = arguments
    lines, spread, flux = load(group, interference=other), np.ones(32), (WHITE[1], TILT[1])
    scans = range(len(lines["x"]))
    for _ in range(2):
        spread = np.nanmean([reduced(lines, s, flux, spread)[3] for s in scans[:150]], 0)
    return [reduced(lines, s, flux, spread)[:2] for s in scans]


def tests():
    made = [[("G7B", k, seed) for seed in range(20)] for k in range(2)]
    jobs = {f"simulated, {name}": (simulated, some) for name, some in zip(NAMES, made)}
    pairs = (("G1A", "G4"), ("G1B", "G4"), ("G1C", "G4"), ("G2", "G5"), ("G3", "G6"))
    jobs["56.5 degrees with the interference of 146.5 degrees"] = wrong_angle, pairs
    rows = []
    with ProcessPoolExecutor(5) as pool:
        for name, (task, arguments) in jobs.items():
            equations = [e for part in pool.map(task, arguments) for e in part]
            value, error = combined(equations)
            each = np.array([[r[k] / m[k, k] for k in range(2)] for m, r in equations])
            weight = np.array([np.diag(m) for m, _ in equations])
            middle = (weight * each).sum(0) / weight.sum(0)
            wider = np.sqrt((weight * (each - middle) ** 2).sum(0) / (len(each) - 1))
            row = {"test": name, "scans": len(each)}
            for k, kind in enumerate(NAMES):
                row |= {kind: f"{value[k]:.4g}", f"{kind}_error": f"{error[k] * max(1.0, wider[k]):.4g}"}
            rows.append(row)
            print(row, flush=True)
    write_rows(HERE / "results" / "measured_tests.csv", rows)


def example(group="G7B", scan=0, line=0):
    """One published line, its Voigt profile, and the calculated odd part by the light force in thousandths."""
    lines = load(group)
    x, y, p = lines["x"][scan, line], lines["y"][scan, line], lines["p"][scan, line]
    EXAMPLE.parent.mkdir(parents=True, exist_ok=True)
    write_rows(EXAMPLE, [{"detuning_MHz": f"{x[i]:.4f}", "counts": f"{y[i]:.0f}"} for i in np.argsort(x)])
    fine = np.linspace(-20, 20, 161)
    curve, odd = voigt(fine, p)[0], halves(rests(group)[0][line], fine - p[1])[0]
    rows = [{"detuning_MHz": f"{u:g}", "counts": f"{v:.1f}"} for u, v in zip(fine, curve)]
    rows = [row | {"light_force_permille": f"{1e3 * v:.4f}"} for row, v in zip(rows, odd)]
    write_rows(HERE / "results" / "measured_example.csv", rows)


def main():
    example()
    with ProcessPoolExecutor(5) as pool:
        found = {group: rest for group, *rest in pool.map(analyze, GROUPS)}
    rows = []
    for group, (line, angle, power) in GROUPS.items():
        full, _, size, flux = found[group]
        value, error = combined(full)
        row = {"group": group, "line": line, "angle_deg": angle, "power_uW": power, "scans": len(full)}
        for k, name in enumerate(NAMES):
            row |= {name: f"{value[k]:.4g}", f"{name}_error": f"{error[k]:.4g}"}
            row |= {f"{name}_permille": f"{1e3 * size[k]:.4g}"}
        rows.append(row | {"flux_noise": flux[0]})
        print(row, flush=True)
    write_rows(HERE / "results" / "measured_groups.csv", rows)
    full = [e for group in GROUPS for e in found[group][0]]
    moments = {name: [e[name] for group in GROUPS for e in found[group][1]] for name in FAMILIES}
    rows = []
    for name, equations in {"every sample": full, **moments}.items():
        value, error = combined(equations)
        rows.append({"family": name, "light_force": f"{value[0]:.4g}", "light_force_error": f"{error[0]:.4g}"})
        rows[-1] |= {"interference": f"{value[1]:.4g}", "interference_error": f"{error[1]:.4g}"}
        print(rows[-1], flush=True)
    write_rows(HERE / "results" / "measured_families.csv", rows)
    share, spread = random_signs(full)
    write_rows(HERE / "results" / "measured_signs.csv", [{"share": f"{share:.2g}", "spread": f"{spread:.4g}"}])
    print("random signs", share, spread)


if __name__ == "__main__":
    if not (FOLDER / "G4" / "Exp").exists():
        sys.exit("Set RB5S6S_HYDROGEN to the unpacked folder of doi 10.5281/zenodo.15874385")
    tests() if "tests" in sys.argv else main()
