"""The platform layer: guided lengths, detection modes, and the rate ceiling."""
from __future__ import annotations

import numpy as np
import pytest

from rb5s6s import constants as C
from rb5s6s import platforms as PL
from rb5s6s import detection as D


def test_a_guided_mode_ignores_the_rayleigh_range():
    f = PL.PLATFORMS["hcpcf_warm"]
    assert PL.effective_length_m(f) == pytest.approx(f.length_m)
    # the negative half: z_R for this waist is far shorter, so a guided length
    # that happened to equal it would mean the branch never fired
    assert PL.rayleigh_range_m(f.w0_m) < f.length_m / 10.0


def test_a_free_beam_is_truncated_by_whichever_is_shortest():
    tight = PL.PLATFORMS["cell_130C_tight"]        # z_R = 0.81 mm < 50 mm cell
    assert PL.effective_length_m(tight) == pytest.approx(
        PL.rayleigh_range_m(tight.w0_m))
    mot = PL.PLATFORMS["mot"]                      # cloud 0.5 mm < z_R 0.81 mm
    assert PL.effective_length_m(mot) == pytest.approx(mot.length_m)


def test_the_guided_length_is_not_reachable_by_the_free_formula():
    """A fibre metres long must not be capped at its own z_R by a regression."""
    f = PL.PLATFORMS["hcpcf_warm"]
    free_would_give = min(PL.rayleigh_range_m(f.w0_m), f.length_m)
    assert PL.effective_length_m(f) > free_would_give * 10.0


def test_the_cascade_renormalises_the_saturation_and_lowers_every_rate():
    """The cascade is a saturation renormalisation, and both limits are pinned."""
    tau5 = D.mean_5p_lifetime_s()
    b12 = D.ir_branching_5p12()
    assert tau5 == pytest.approx(b12 * C.TAU_5P12_S + (1 - b12) * C.TAU_5P32_S)
    assert C.TAU_5P32_S < tau5 < C.TAU_5P12_S, (
        "the weighted lifetime must lie between the two legs it averages")
    assert PL.CASCADE_DEAD_TIME_S == pytest.approx(C.TAU_6S_S + tau5)

    # the renormalisation factor, from the lifetimes alone
    factor = 1.0 + tau5 / (2.0 * C.TAU_6S_S)
    assert PL.cascade_saturation_factor() == pytest.approx(factor)

    # STRONG DRIVE. The ceiling is below the two-level one, which is the whole
    # sign of the correction: a cascade properly modelled lowers every rate.
    ceiling = 1.0 / (2.0 * C.TAU_6S_S + tau5)
    assert PL.cascade_ceiling_per_s() == pytest.approx(ceiling)
    assert ceiling < PL.GAMMA_POP_PER_S * 0.5, (
        "the three-level ceiling must lie BELOW the two-level one; if it does "
        "not, the saturation factor has lost the 5P leg")
    for name, p in PL.PLATFORMS.items():
        got = PL.excitation_rate_per_atom(1e9, p)
        assert got == pytest.approx(ceiling, rel=1e-6), (
            f"{name}: the strong-drive rate is {got:.4e} against the "
            f"three-level ceiling {ceiling:.4e}. Deleting the cascade gives "
            f"{PL.GAMMA_POP_PER_S * 0.5:.4e}, which is what this catches")

    # WEAK DRIVE. The cascade is invisible at first order in s, so the two
    # forms must agree there; this is the limit the renormalisation must not
    # break, and it is what the old two-level expression got right.
    for name, p in PL.PLATFORMS.items():
        tiny = 1e-12
        s_tiny = 2.0 * (PL.two_photon_rabi_hz(tiny, p.w0_m, 0.94)
                        / C.GAMMA_NAT_HZ) ** 2
        assert PL.excitation_rate_per_atom(tiny, p) == pytest.approx(
            PL.GAMMA_POP_PER_S * 0.5 * s_tiny, rel=1e-6), (
            f"{name}: the weak-drive limit lost its first-order form")


def test_every_cascade_leg_descends():
    """A decay leg whose upper level lies below its lower one is not a leg."""
    e_6s = 2.0 / 993.4e-9 / 100.0          # cm^-1, two photons at the drive
    e_6p = 1.0 / 421.7e-9 / 100.0          # cm^-1, the 420 nm line from 5S
    assert e_6p > e_6s, "6P must lie above 6S for this test to mean anything"
    import csv
    from rb5s6s import config as _CFG
    with (_CFG.RESULTS_DIR / "blackbody_channels.csv").open() as _fh:
        bbr_6s_to_6p_per_s = next(
            float(r["value"]) for r in csv.DictReader(_fh)
            if r.get("quantity") == "bbr_transfer" and r.get("key") == "6S_to_6P")
    branch = bbr_6s_to_6p_per_s / (1.0 / C.TAU_6S_S + bbr_6s_to_6p_per_s)
    assert branch < 1e-5, f"the 6P branch is {branch:.2e}, no longer negligible"
    # so the dead time may not carry a 6P lifetime
    assert PL.CASCADE_DEAD_TIME_S < (C.TAU_6S_S + C.TAU_5P12_S) * 1.01, (
        "the dead time carries a leg longer than 6S plus 5P, which on this "
        "transition can only be a level the atom never visits")


def test_the_excited_fraction_saturates_at_one_half_and_not_at_one():
    p = PL.PLATFORMS["cell_130C_tight"]
    assert PL.excited_fraction(1e6, p) < 0.5 + 1e-9
    assert PL.excited_fraction(1e6, p) > 0.49


def test_the_saturation_parameter_reproduces_the_published_value():
    """0.173 at the calculated focus (K.W0_BORE_CALC_M, 42.38 um), computed elsewhere by another
    route.
    """
    from rb5s6s.hyperpolarizability import two_photon_rabi_hz
    om = two_photon_rabi_hz(0.225, C.W0_BORE_CALC_M, 0.94)
    assert 2.0 * (om / C.GAMMA_NAT_HZ) ** 2 == pytest.approx(0.173, abs=0.003)


def test_transit_width_is_computed_in_celsius_not_kelvin():
    """The units trap, with a number that separates the two readings."""
    mot = PL.PLATFORMS["mot"]
    assert mot.temperature_k == pytest.approx(150e-6)
    got = PL.transit_fwhm_mhz(mot)
    assert got < 0.01, f"transit {got} MHz is a warm-cell width, not a cold one"
    assert got > 1e-5


def test_absorption_and_fluorescence_are_different_observables():
    fib = PL.PLATFORMS["hcpcf_warm"]
    cell = PL.PLATFORMS["cell_130C"]
    a = PL.signal_and_noise(0.020, fib, 1.0)
    f = PL.signal_and_noise(0.225, cell, 1.0)
    assert 0.0 < a["absorbed_fraction"] < 1.0
    assert np.isnan(f["absorbed_fraction"])


def test_an_unknown_detection_mode_is_refused():
    bad = PL.Platform("x", "cell", 400.0, 1e13, C.W0_CENTRAL_M, 0.05, 1.0,
                      "telepathy", False)
    with pytest.raises(ValueError, match="detection"):
        PL.signal_and_noise(0.225, bad, 1.0)


def test_every_catalogued_platform_is_self_consistent():
    for key, p in PL.PLATFORMS.items():
        assert p.detection in ("fluorescence", "absorption"), key
        assert p.temperature_k > 0 and p.density_cm3 > 0, key
        assert 0.0 < p.duty_cycle <= 1.0, key
        assert PL.atoms_in_probe(p) > 0, key
        assert p.guided == (p.kind in ("hcpcf", "onf")), key


def test_the_cell_rows_read_the_central_density_law_not_a_typed_nesmeyanov_copy():
    """The rows now read `density.number_density_cm3(130)` and move if the law ever does again."""
    from rb5s6s import density as D
    expected = D.number_density_cm3(130.0)
    assert expected == pytest.approx(3.559e13, rel=2e-3), "the central law is Alcock, not Nesmeyanov"
    for key in ("cell_130C", "cell_130C_tight", "hcpcf_warm"):
        p = PL.PLATFORMS[key]
        assert p.density_cm3 == pytest.approx(expected, rel=1e-9), key
        assert p.density_cm3 == pytest.approx(PL.CELL_130C_DENSITY_CM3, rel=1e-9), key
        # the retired typed literal must be gone, not merely outnumbered by a coincidence
        assert abs(p.density_cm3 - 2.94e13) / 2.94e13 > 0.15, (
            key, "still reads close to the stale Nesmeyanov literal")


def test_drive_absorbed_fraction_per_pass_licenses_the_fixed_drive_at_the_record_corner():
    """Drive absorbed fraction per pass licenses the fixed drive at the record corner."""
    p = PL.PLATFORMS["cell_130C"]
    got = PL.drive_absorbed_fraction_per_pass(0.225, p, rho=0.94)
    assert 1.15e-3 < got < 1.35e-3, got
    assert got == pytest.approx(1.24e-3, rel=0.03), "the own reading at this corner"
    # ONE photon per event, not two: half of signal_and_noise's absorption-mode fraction at the
    # SAME platform and power, since that branch is built for a single-beam guided probe where
    # both photons of the pair leave the one beam it models
    hcpcf = PL.PLATFORMS["hcpcf_warm"]
    got_guided = PL.drive_absorbed_fraction_per_pass(0.020, hcpcf, rho=0.94)
    sn_guided = PL.signal_and_noise(0.020, hcpcf, 1.0, rho=0.94)
    assert got_guided == pytest.approx(0.5 * sn_guided["absorbed_fraction"], rel=1e-9)
    # every platform is evaluated on the same convention, never only the cell's
    for key, plat in PL.PLATFORMS.items():
        pw = 0.225 if plat.kind == "cell" else 0.020
        val = PL.drive_absorbed_fraction_per_pass(pw, plat, rho=0.94)
        assert 0.0 < val < 1.0, key


def test_the_profile_integral_is_not_the_on_axis_rate_times_a_cylinder():
    """The saturated rate must be integrated over the mode, not sampled on axis."""
    import math

    tiny = 1e-9  # far below saturation everywhere
    for name, p in PL.PLATFORMS.items():
        prof = PL.events_per_s_profile(tiny, p)
        conv = PL.events_per_s_on_axis(tiny, p)
        if p.guided:
            want = 0.25
        else:
            z_r = PL.rayleigh_range_m(p.w0_m)
            want = (z_r * math.atan(p.length_m / (2.0 * z_r))
                    / (2.0 * PL.effective_length_m(p)))
        assert prof / conv == pytest.approx(want, rel=2e-3), (
            f"{name}: weak-drive ratio {prof / conv:.4f} against the analytic "
            f"{want:.4f}; the profile integral has stopped being one")

    tight = PL.PLATFORMS["cell_130C_tight"]
    ratio = (PL.events_per_s_profile(0.225, tight)
             / PL.events_per_s_on_axis(0.225, tight))
    assert ratio > 4.0, (
        f"the saturated row's profile integral is only {ratio:.2f} times the "
        "on-axis convention; at a saturation parameter near eight it must be "
        "several, and a ratio near one means the on-axis rate came back")

    for name, p in PL.PLATFORMS.items():
        out = PL.signal_and_noise(0.225, p, 1.0)
        assert out["events_per_s"] == pytest.approx(
            PL.events_per_s_profile(0.225, p), rel=1e-12), (
            f"{name}: signal_and_noise is not reporting the profile integral")


def test_every_fluorescence_row_carries_the_branch_it_collects():
    """795 nm is one leg of two, and the detected rate must say so."""
    b12 = D.ir_branching_5p12()
    assert 0.3 < b12 < 0.4, f"the 5P1/2 branching reads {b12}, not near 0.341"
    seen = 0
    for name, p in PL.PLATFORMS.items():
        if p.detection != "fluorescence":
            continue
        seen += 1
        out = PL.signal_and_noise(1e-3, p, 1.0)
        # `detected` is a COUNT over the effective integration time, so the
        # duty cycle rides with it
        want = (out["events_per_s"] * b12 * p.collection_eff * p.detector_qe
                * 1.0 * p.duty_cycle)
        assert out["detected"] == pytest.approx(want, rel=1e-9), (
            f"{name}: the detected rate is not the events times the branching, "
            "the solid angle and the quantum efficiency")
    assert seen >= 3, (
        f"only {seen} fluorescence platforms found; this guard is grading an "
        "almost empty population")


def test_the_trap_depth_owns_its_intensity_convention():
    """The trap depth owns its intensity convention."""
    import pytest
    from rb5s6s.platforms import trap_depth_uk, trap_eta

    # the three readings of one standing wave, at the record's own convention
    running = trap_depth_uk(0.225, 19e-6)
    averaged = trap_depth_uk(0.225, 19e-6, rho=1.0)
    antinode = trap_depth_uk(0.225, 19e-6, at_antinode=True)
    assert running == pytest.approx(74.30, rel=1e-3)
    assert averaged == pytest.approx(2.0 * running, rel=1e-12)
    assert antinode == pytest.approx(4.0 * running, rel=1e-12)
    # THE POINT: the antinode is four times the TRAVELLING wave, not four
    # times the average. 8x the travelling wave is the shipped error.
    assert antinode != pytest.approx(4.0 * averaged, rel=0.1)

    # and the compound is refused rather than merely discouraged
    with pytest.raises(ValueError, match="never both"):
        trap_depth_uk(0.225, 19e-6, rho=1.0, at_antinode=True)

    # the depth scales as power and as the inverse square of the RADIUS
    assert trap_depth_uk(0.450, 19e-6) == pytest.approx(2.0 * running, rel=1e-12)
    assert trap_depth_uk(0.225, 38e-6) == pytest.approx(running / 4.0, rel=1e-12)

    # eta is the depth over the RADIAL temperature, and the guided row's own
    # power does not trap a radially warm sample at all
    assert trap_eta(0.020, 19e-6, 150e-6, at_antinode=True) < 1.0


def test_the_trap_depth_tracks_the_polarizability_it_is_built_on():
    """The depth follows alpha_5s, so a wavelength where the ground state is repulsive returns a
    negative depth rather than a silently positive one.
    """
    from rb5s6s.platforms import trap_depth_uk
    from rb5s6s.polarizability import alpha_5s
    # 821 nm traps, and the near-790 crossing does not
    assert alpha_5s(821.0) > 0 and trap_depth_uk(0.5, 19e-6, lam_nm=821.0) > 0
    assert alpha_5s(790.25) < 0 and trap_depth_uk(0.5, 19e-6, lam_nm=790.25) < 0
    # the ratio of depths is the ratio of polarizabilities at fixed geometry
    import pytest
    r = trap_depth_uk(0.5, 19e-6, lam_nm=821.0) / trap_depth_uk(0.5, 19e-6, lam_nm=1297.5)
    assert r == pytest.approx(alpha_5s(821.0) / alpha_5s(1297.5), rel=1e-12)
