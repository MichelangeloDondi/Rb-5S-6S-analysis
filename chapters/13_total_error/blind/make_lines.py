"""Draw the hidden parameter sets (once) and write lines.csv.  Prints no hidden value."""

import json
import os
import secrets
import time
from multiprocessing import Pool

import numpy as np
import second_program as sp

POWERS = [0.025, 0.075, 0.125, 0.175, 0.225]
X = np.round(-25.0 + 0.2 * np.arange(250), 1)
RANGES = dict(
    a=(0.7, 1.4), g=(0.85, 1.15), q=(0.92, 1.10), h=(0.85, 1.15), y=(0.05, 0.40), s2=(0.05, 0.25), nu0=(-0.3, 0.3)
)


def hidden():
    if not os.path.exists("hidden.json"):
        seed = secrets.randbits(63)
        rng = np.random.default_rng(seed)
        data = {f"set{i}": {k: float(rng.uniform(*v)) for k, v in RANGES.items()} for i in range(1, 5)}
        data["seed"] = seed
        with open("hidden.json", "w") as f:
            json.dump(data, f, indent=1)
    with open("hidden.json") as f:
        return json.load(f)


def narrow_task(args):
    P, p = args
    return sp.line(P, p["a"], p["g"], p["q"], p["h"], p["y"], p["s2"], X - p["nu0"], standing_wave=False)


if __name__ == "__main__":
    t0 = time.time()
    H = hidden()
    rows = ["set,standing_wave,power_W,detuning_MHz,signal"]
    with Pool(4) as pool:
        tasks = [(P, H[f"set{i}"]) for i in range(1, 5) for P in POWERS]
        narrow = pool.map(narrow_task, tasks, chunksize=1)
        print(f"narrow lines done, {time.time() - t0:.0f} s", flush=True)
        p = H["set4"]
        for j, P in enumerate(POWERS):
            gs, C = sp.slow_table(P, p["a"], p["g"], p["q"], p["h"], p["y"], sp.SLOW, pool)
            narrow[15 + j] = narrow[15 + j] + sp.smooth(gs, C, p["s2"], X - p["nu0"], sp.SLOW["npt"])
            print(f"slow part, power {P} done, {time.time() - t0:.0f} s", flush=True)
    for n, ((P, _), sig) in enumerate(zip(tasks, narrow)):
        i = n // 5 + 1
        rows += [f"set{i},{i == 4},{P},{x:.1f},{v:.11e}" for x, v in zip(X, sig)]
    with open("lines.csv", "w") as f:
        f.write("\n".join(rows) + "\n")
    print(f"lines.csv written, {len(rows) - 1} rows, total {time.time() - t0:.0f} s")
