"""The exponent of the transit kernel corresponds to two-photon excitation, checked numerically."""
from __future__ import annotations

import numpy as np


def _power_spectrum_exponent_coefficient(envelope, t, dt, w=1.0, v=1.0):
    """Fit C in |FT(envelope)|^2 ∝ exp(-(2 pi f)^2 w^2 / (C v^2))."""
    amp = np.fft.fftshift(np.fft.fft(envelope)) * dt
    freq = np.fft.fftshift(np.fft.fftfreq(len(envelope), dt))
    power = np.abs(amp) ** 2
    power = power / power.max()
    keep = (power > 1e-6) & (freq != 0)
    coeff = -((2 * np.pi * freq[keep]) ** 2 * w**2) / (v**2 * np.log(power[keep]))
    return float(np.median(coeff))


def _grid():
    t = np.linspace(-40.0, 40.0, 1 << 18)
    return t, float(t[1] - t[0])


def test_the_two_photon_lineshape_is_the_modules_exponent():
    """|FT(I)|^2 is proportional to exp(-(2 pi nu)^2 w^2 / 4 v^2), the form used in transit_mc.py."""
    t, dt = _grid()
    intensity = np.exp(-2.0 * t**2)          # I ∝ exp(-2 r^2 / w^2), w = v = 1
    c = _power_spectrum_exponent_coefficient(intensity, t, dt)
    assert abs(c - 4.0) < 0.02, (
        f"the two-photon per-atom lineshape has an exponent 1/{c:.3f} where the "
        f"module uses 1/4. If this changed, the physics description in transit_mc.py and "
        f"constants.transit_fwhm_from_w0 disagree with the transform.")


def test_the_one_photon_lineshape_is_narrower_not_wider():
    """The one-photon lineshape is narrower than the two-photon one, not wider."""
    t, dt = _grid()
    field = np.exp(-1.0 * t**2)              # E ∝ sqrt(I)
    c_one = _power_spectrum_exponent_coefficient(field, t, dt)
    assert abs(c_one - 2.0) < 0.02, f"one-photon coefficient {c_one:.3f}, expected 2"
    # A smaller coefficient is a faster fall-off and therefore a narrower line.
    assert c_one < 4.0, (
        "the one-photon lineshape must be narrower than the two-photon one. "
        "Using the one-photon envelope would give a wider line than the correct one.")


def test_the_amplitude_spectrum_is_not_the_lineshape():
    """The amplitude spectrum differs from the lineshape, which is the power spectrum."""
    t, dt = _grid()
    intensity = np.exp(-2.0 * t**2)
    amp = np.fft.fftshift(np.fft.fft(intensity)) * dt
    freq = np.fft.fftshift(np.fft.fftfreq(len(intensity), dt))
    a = np.abs(amp) / np.abs(amp).max()
    keep = (a > 1e-6) & (freq != 0)
    c_amp = float(np.median(-((2 * np.pi * freq[keep]) ** 2) / np.log(a[keep])))
    assert abs(c_amp - 8.0) < 0.05, f"amplitude coefficient {c_amp:.3f}, expected 8"
    # Squaring the amplitude spectrum gives the observable.
    c_power = _power_spectrum_exponent_coefficient(intensity, t, dt)
    assert abs(c_amp / c_power - 2.0) < 0.02, (
        "the amplitude spectrum is exp(-D^2 w^2 / 8 v^2) and the observable "
        "is its square, exp(-D^2 w^2 / 4 v^2). Using the first as the "
        "lineshape would change the transit width by a factor sqrt(2).")
