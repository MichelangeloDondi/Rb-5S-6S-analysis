"""Guards for `scripts/run_moment_power_map.py`, the moment-power map."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np

_TWIN_STUDY = "a unit test of the generator's own arithmetic, not a quoted number"

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_moment_power_map.py"


def _load():
    spec = importlib.util.spec_from_file_location("_mpm", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_default_generator_path_is_unchanged_by_the_new_switch():
    """The opt-in must be a true no-op at its default, and NOT a no-op when on."""
    from rb5s6s.forecast import build_world_trace
    layers = {"cascade": True, "saturation": True, "stark": True, "bbr": True,
              "drift": False, "quantise": True, "randomise": False}
    kw = dict(positions={"4192": 0.0}, shares={"4192": 1.0}, gamma_coll=0.55,
              sigma_laser_fwhm=1.6, transit_fwhm=0.9575, power_max_w=1.0,
              cycles_at_max=1.0, drift_mhz_total=0.0, noise_frac_bright=0.004,
              adc_levels=4096)

    def trace(**extra):
        return build_world_trace(1.0, 0.364, 130.0, 0, 1,
                                 np.random.default_rng(7), layers,
                                 **kw, **extra, registry=_TWIN_STUDY)[1]

    assert np.array_equal(trace(), trace(resolve_shift=False))
    assert not np.array_equal(trace(), trace(resolve_shift=True))


