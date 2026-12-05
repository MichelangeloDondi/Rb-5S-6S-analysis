"""Does atomic motion wash out the AC-Stark ramp?"""

from __future__ import annotations

import numpy as np

from .lineshape import RAMP_SIDE

TRIANGLE_MEAN_OVER_S0 = RAMP_SIDE * 2.0 / 3.0
TRIANGLE_EXCESS_VAR_OVER_MEAN_SQ = 0.125


def moving_atom_moments(s0: float, *, n_b: int = 501, n_t: int = 60001,
                        t_max: float = 10.0, b_max: float = 3.2,
                        nu_window: float | None = None,
                        fringe_per_transit: float = 0.0,
                        frozen_fringe_phases: int = 0,
                        speeds: "np.ndarray | None" = None) -> dict:
    """First two moments of the line from atoms CROSSING the beam, with the light shift
    integrated along each trajectory.
    """
    t = np.linspace(-t_max, t_max, n_t)
    dt = t[1] - t[0]
    nu = np.fft.fftshift(np.fft.fftfreq(n_t, dt))
    bs = np.linspace(0.0, b_max, n_b)

    vs = np.array([1.0]) if speeds is None else np.asarray(speeds, float)
    # frozen fringe: a static multiplier 2 cos^2(phi), phi uniform over the
    # standing-wave period -- the arcsine sampling of M15's fringe-RESOLVED tail
    phis = (np.array([0.0]) if frozen_fringe_phases <= 0 else
            (np.arange(frozen_fringe_phases) + 0.5) * np.pi / frozen_fringe_phases)

    def spectrum(shift: float) -> np.ndarray:
        """The fringe enters the SHIFT but not the COUPLING, and getting that backwards is the
        easy mistake (it was made once here, and showed up as a 5/3 inflation of the
        frozen-fringe pull).
        """
        tot = np.zeros(n_t)
        for v in vs:
            for phi in phis:
                for b in bs:
                    couple = np.exp(-2.0 * (b * b + (v * t) ** 2))
                    shift_env = couple
                    if frozen_fringe_phases > 0:
                        # atom parked at one fringe phase (small v_z): a static
                        # multiplier of unit mean over the arcsine
                        shift_env = shift_env * 2.0 * np.cos(phi) ** 2
                    if fringe_per_transit > 0.0:
                        # atom sweeping through fringes at the axial crossing
                        # rate: unit-mean modulation of the shift only
                        shift_env = shift_env * 2.0 * np.cos(
                            np.pi * fringe_per_transit * v * t) ** 2
                    phase = 2.0 * np.pi * np.cumsum(RAMP_SIDE * shift * shift_env) * dt
                    amp = np.fft.fftshift(
                        np.fft.fft(couple * np.exp(-1j * phase))) * dt
                    tot += np.abs(amp) ** 2
        return tot

    win = 4.0 + 3.0 * abs(s0) if nu_window is None else nu_window
    keep = np.abs(nu) < win

    def moments(tot: np.ndarray) -> tuple[float, float]:
        p = tot[keep] / tot[keep].sum()
        x = nu[keep]
        m1 = float((x * p).sum())
        return m1, float(((x - m1) ** 2 * p).sum())

    _, var_transit = moments(spectrum(0.0))
    m1, var = moments(spectrum(s0))
    # the simulation's nu axis runs opposite to the physical detuning (numpy's
    # forward FFT carries exp(-2 pi i nu t) against the exp(+i 2 pi nu t) of the
    # amplitude above), so the physical BLUE shift is -m1
    mean_over_s0 = -m1 / s0
    return {"mean_over_s0": mean_over_s0,
            "excess_var": var - var_transit,
            "excess_var_over_mean_sq": (var - var_transit) / (m1 * m1),
            "transit_fwhm": 2.3548 * np.sqrt(var_transit)}
