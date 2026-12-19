"""Rule for the grid step: the narrowest smooth kernel divided by the steps per kernel, with
the shift included among the candidates only when resolve_shift is set, and not below the
module floor.
"""
import numpy as np

from rb5s6s import lineshape as L


KW = dict(gamma_coll=0.5, sigma_laser_fwhm=2.0, transit_fwhm=1.0, gamma_nat_mhz=3.49)


def test_the_step_is_the_narrowest_kernel_over_the_module_steps():
    dnu = L.model_grid_step_mhz(s0=0.0, **KW)
    assert abs(dnu - 1.0 / L.GRID_STEPS_PER_KERNEL) < 1e-12, dnu


def test_the_shift_joins_the_candidates_only_under_resolve_shift():
    off = L.model_grid_step_mhz(s0=0.3, **KW)
    on = L.model_grid_step_mhz(s0=0.3, resolve_shift=True, **KW)
    assert abs(off - 1.0 / L.GRID_STEPS_PER_KERNEL) < 1e-12, "a shift below the narrowest kernel leaves the grid alone unless asked"
    assert abs(on - 0.3 / L.GRID_STEPS_PER_KERNEL) < 1e-12, "with resolve_shift the shift sets the step"
    wide = L.model_grid_step_mhz(s0=3.0, resolve_shift=True, **KW)
    assert abs(wide - 1.0 / L.GRID_STEPS_PER_KERNEL) < 1e-12, "a shift wider than the narrowest kernel does not"


def test_grid_steps_per_kernel_overrides_the_module_constant_and_the_floor_holds():
    fine = L.model_grid_step_mhz(s0=0.0, grid_steps_per_kernel=96, **KW)
    assert abs(fine - 1.0 / 96) < 1e-12
    floored = L.model_grid_step_mhz(gamma_coll=0.0, sigma_laser_fwhm=1e-9, transit_fwhm=1e-9, gamma_nat_mhz=1e-9, s0=0.0)
    assert floored >= L.GRID_STEP_FLOOR_MHZ
    # the limiting case of the 1e-9 widths: every width zero. The docstring states that the
    # floor always applies.
    assert L.model_grid_step_mhz(gamma_coll=0.0, sigma_laser_fwhm=0.0, transit_fwhm=0.0,
                                 gamma_nat_mhz=0.0, s0=0.0) == L.GRID_STEP_FLOOR_MHZ


def test_resolving_the_shift_keeps_the_profile_area_and_its_ramp_on_at_least_the_steps():
    nu = np.linspace(-30.0, 30.0, 30001)
    off = L.model_profile(nu, gamma_coll=0.5, sigma_laser_fwhm=2.0, transit_fwhm=1.0, s0=0.3)
    on = L.model_profile(nu, gamma_coll=0.5, sigma_laser_fwhm=2.0, transit_fwhm=1.0, s0=0.3, resolve_shift=True)
    peak = float(np.max(off))
    assert float(np.max(np.abs(on - off))) < 1e-3 * peak, "resolving the shift is a grid choice, not a physics change"
    cells = 0.3 / L.model_grid_step_mhz(gamma_coll=0.5, sigma_laser_fwhm=2.0, transit_fwhm=1.0, gamma_nat_mhz=3.49, s0=0.3, resolve_shift=True)
    assert cells >= L.GRID_STEPS_PER_KERNEL - 1e-9, "the ramp spans at least the steps per kernel once resolved"
