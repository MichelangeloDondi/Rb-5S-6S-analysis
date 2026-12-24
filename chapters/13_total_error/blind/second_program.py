"""Two-photon line of a hot Rb vapor in a focused standing-wave beam (independent program).

Reduction used.  An atom (height z, impact parameter r, speed v) sees
u(t) = p exp(-2 s^2), with p = A(z) exp(-2 r^2/w^2), A = (w0/w)^2, s = v t / w.
So its excitation number N depends only on p and on the transit time T = w/v,
and on (nu, f).  Hence with the speed v_e = v w0 / w  (T = w0/v_e)
  L(nu) = int dv_e sum_i M_i(v_e) N(p_i, w0/v_e)/p_i^2,
where N/p^2 is interpolated in p on Chebyshev nodes p_i and the weights M_i carry
the whole z, r integral.  The equations of motion are stepped with the implicit
midpoint rule (stable for the slow atoms) and Richardson-extrapolated.

Standing wave.  The average over phi equals the zeroth harmonic of the Fourier
series y(t, theta) = sum_k y_k(t) exp(i k theta), theta = 2 pi f t + phi.  The
harmonics obey coupled equations whose time step need not resolve f.
  signal = narrow (m = 1) + sum over |f| < fc of (full - narrow - two side lines).
The flat background (the side lines of ALL atoms) is therefore left out.
"""

import numpy as np

LAM, U = 9.934181e-7, 280.98389
G, TAU, BR = 2 * np.pi * 3.4925377e6, 26.737745e-9, 0.7516812
TWOPI = 2 * np.pi * 1e6  # MHz -> rad/s
SIGF = np.sqrt(2) * U / LAM / 1e6  # rms of f = 2 v_z / lam, MHz

# numerical knobs: narrow line
NARROW = dict(nz=16, nr=40, npn=9, nv=48, vmax=5.0, nt=320, R=3.0, dnu=0.5, npt=10)
# numerical knobs: slow-atom correction (needs about 1e-2 of itself only)
SLOW = dict(
    nz=8, nr=18, npn=5, nv=16, vmax=4.5, nt=96, R=2.6, dnu=1.0, npt=10, K=3, sweeps=2, fc=100.0, fpanel=4.0, nf=3
)


def gauss(n, lo, hi):
    x, w = np.polynomial.legendre.leggauss(n)
    return (lo + hi) / 2 + (hi - lo) / 2 * x, (hi - lo) / 2 * w


def geometry(q, h, k):
    """Nodes p_i, speeds v_j and weights W[i, j] with L = sum W[i,j] N(p_i, w0/v_j)."""
    w0 = 43e-6 * q
    zR = np.pi * w0**2 / LAM
    x, wx = gauss(k["nv"], 0, 1)
    v = k["vmax"] * U * x**1.5  # nodes crowded at low speed
    wv = wx * 1.5 * k["vmax"] * U * x**0.5
    z, wz = gauss(k["nz"], 0, 3.375e-3 * h)
    rho, wr = gauss(k["nr"], 0, 3.5)
    ww = np.sqrt(1 + (z / zR) ** 2)  # w(z)/w0
    p = np.exp(-2 * rho**2)[None, :] / ww[:, None] ** 2  # [z, rho]
    nodes = (1 - np.cos(np.pi * (np.arange(k["npn"]) + 0.5) / k["npn"])) / 2
    ell = np.array([np.prod([(p - m) / (n - m) for m in nodes if m != n], axis=0) for n in nodes])
    Iz = np.einsum("izr,r->iz", ell * p**2, 2 * wr)  # integral over rho, both signs
    fz = 2 * wz * ww**4  # integral over z, both signs
    gv = np.exp(-(np.outer(ww, v / U) ** 2))  # [z, v]
    M = 2 * (v / U) ** 2 * w0 * np.einsum("iz,z,zv->iv", Iz, fz, gv)
    return nodes, v, M * wv / nodes[:, None] ** 2, w0


def narrow_N(nu, S0, W0, y, p, T, nt, R):
    """Excitations per atom for m(t) = 1.  nu, p, T: arrays of one common 1-D shape."""
    h = 2 * R * T / nt
    a = h / 2
    gam = G / 2 + TWOPI * y / 2
    u1 = a / (1 + a * G)
    k2 = 1 / (1 + a / TAU)
    l1 = -a + a * BR / TAU * a * G * u1 * k2
    low = np.ones_like(h)
    up, btw, N = np.zeros_like(h), np.zeros_like(h), np.zeros_like(h)
    c = np.zeros(h.shape, complex)
    for n in range(nt):
        s = -R + (n + 0.5) * 2 * R / nt
        env = p * np.exp(-2 * s * s)
        Om = TWOPI * W0 * env
        e = 1 / (1 + a * gam - 1j * a * TWOPI * (nu - S0 * env))
        u0 = up / (1 + a * G)
        b0 = (btw + a * G * u0) * k2
        l0 = low + a * BR / TAU * b0
        beta = Om * Om * a * e.real / 2
        rate = (Om * (e * c).imag + beta * (l0 - u0)) / (1 - beta * (l1 - u1))
        um = u0 + u1 * rate
        bm = b0 + a * G * u1 * k2 * rate
        lm = l0 + l1 * rate
        cm = e * (c + 0.5j * a * Om * (lm - um))
        low, up, btw, c = 2 * lm - low, 2 * um - up, 2 * bm - btw, 2 * cm - c
        N += h * rate
    return N


def wave_N(nu, f, S0, W0, y, p, T, nt, R, K, sweeps):
    """As narrow_N with m(t) = 1 + cos(2 pi f t + phi), averaged over phi (harmonics -K..K)."""
    h = 2 * R * T / nt
    a = h / 2
    gam = G / 2 + TWOPI * y / 2
    n_, om = h.size, TWOPI * f
    j = np.arange(K + 1)[:, None]
    k = np.arange(-K, K + 1)[:, None]
    d_up = 1 / (1 + a * G + 1j * a * j * om)
    d_bt = 1 / (1 + a / TAU + 1j * a * j * om)
    d_lo = 1 / (1 + 1j * a * j * om)
    u1 = a * d_up
    l1 = (-a + a * BR / TAU * a * G * u1 * d_bt) * d_lo
    # harmonics c_k (k=-K..K, padded by one zero at each end); populations and J (k=0..K)
    c = np.zeros((2 * K + 3, n_), complex)
    cm = c.copy()
    low, up, btw, Dm, Jm = (np.zeros((K + 2, n_), complex) for _ in range(5))
    low[0] = 1
    Dm[0] = 1
    Um, Bm, Lm = up.copy(), btw.copy(), low.copy()
    N = np.zeros(n_)
    O = K + 1  # index of k = 0 in c
    for n in range(nt):
        s = -R + (n + 0.5) * 2 * R / nt
        env = p * np.exp(-2 * s * s)
        Om, sg = TWOPI * W0 * env, TWOPI * S0 * env
        e = 1 / (1 + a * gam + 1j * a * (k * om + sg - TWOPI * nu))  # [2K+1, n]
        u0 = up[: K + 1] * d_up
        b0 = (btw[: K + 1] + a * G * u0) * d_bt
        l0 = (low[: K + 1] + a * BR / TAU * b0) * d_lo
        iaO4, ias2 = 0.25j * a * Om, 0.5j * a * sg
        for _ in range(sweeps):
            for m in range(K + 1):
                D_below = Dm[m - 1] if m else np.conj(Dm[1])  # D_{-1} = conj D_1
                Dp = D_below + Dm[m + 1]  # D_{m-1} + D_{m+1}
                Xp = c[O + m] + iaO4 * Dp - ias2 * (cm[O + m - 1] + cm[O + m + 1])
                Xn = (c[O - m] + iaO4 * np.conj(Dp) - ias2 * (cm[O - m - 1] + cm[O - m + 1])) if m else Xp
                ep, en = e[K + m], e[K - m]
                alpha = (ep * Xp - np.conj(en * Xn)) / 2j
                beta = a * Om / 4 * (ep + np.conj(en))
                Jbelow = Jm[m - 1] if m else np.conj(Jm[1])
                al = Om * (alpha + 0.5 * (Jbelow + Jm[m + 1]))
                be = Om * beta
                rate = (al + be * (l0[m] - u0[m])) / (1 - be * (l1[m] - u1[m]))
                Um[m] = u0[m] + u1[m] * rate
                Bm[m] = b0[m] + a * G * u1[m] * d_bt[m] * rate
                Lm[m] = l0[m] + l1[m] * rate
                Dm[m] = Lm[m] - Um[m]
                Jm[m] = alpha + beta * Dm[m]
                cm[O + m] = ep * (Xp + 0.5j * a * Om * Dm[m])
                if m:
                    cm[O - m] = en * (Xn + 0.5j * a * Om * np.conj(Dm[m]))
        rate0 = Om * (Jm[0] + 0.5 * (Jm[1] + np.conj(Jm[1]))).real
        c, low, up, btw = 2 * cm - c, 2 * Lm - low, 2 * Um - up, 2 * Bm - btw
        N += h * rate0
    return N


def grid(dnu, npt):
    n = int(np.ceil(29.5 / dnu)) + npt // 2
    return dnu * np.arange(-n, n + 1)


def smooth(nu, L, s2, x, npt):
    """Gaussian average of variance s2 of the tabulated line, read at x (Lagrange npt points)."""
    t, w = np.polynomial.hermite_e.hermegauss(24)
    pts = np.asarray(x, float)[:, None] - np.sqrt(s2) * t[None, :]
    pos = (pts - nu[0]) / (nu[1] - nu[0])
    i0 = np.floor(pos).astype(int) - npt // 2 + 1
    assert i0.min() >= 0 and i0.max() + npt <= nu.size, "detuning grid too short"
    d, val = pos - i0, 0.0
    for m in range(npt):
        lag = np.prod([(d - n) / (m - n) for n in range(npt) if n != m], axis=0)
        val = val + lag * L[i0 + m]
    return val @ (w / w.sum())


def richardson(fun, nt):
    return (4 * fun(2 * nt) - fun(nt)) / 3


def narrow_table(P, a, g, q, h, y, nu, k):
    """L(nu) with m = 1 on the detunings nu."""
    S0, W0 = 3.5436912081 * P * a * g / q**2, 4.4287356985 * P * g / q**2
    pn, v, M, w0 = geometry(q, h, k)
    I, J, F = np.meshgrid(pn, w0 / v, nu, indexing="ij")
    Nn = richardson(lambda nt: narrow_N(F.ravel(), S0, W0, y, I.ravel(), J.ravel(), nt, k["R"]), k["nt"])
    return np.einsum("ij,ijl->l", M, Nn.reshape(I.shape))


def f_nodes(k):
    """Nodes and weights in |f| (MHz), density of |f| included: fine up to 32 MHz, coarse beyond."""
    edges = list(np.arange(0, 32, k["fpanel"])) + [32.0]
    edges += [e for e in (44, 60, 80, 100, 130, 170, 230) if e < k["fc"]] + [k["fc"]]
    f, w = map(np.concatenate, zip(*[gauss(k["nf"], lo, hi) for lo, hi in zip(edges[:-1], edges[1:])]))
    return f, w * 2 * np.exp(-(f**2) / (2 * SIGF**2)) / (np.sqrt(2 * np.pi) * SIGF)


def slow_one_f(args):
    """Contribution (full - narrow - side lines) of one |f|, on the slow-atom detuning grid."""
    f, P, a, g, q, h, y, k = args
    S0, W0 = 3.5436912081 * P * a * g / q**2, 4.4287356985 * P * g / q**2
    pn, v, M, w0 = geometry(q, h, k)
    nu = grid(k["dnu"], k["npt"])
    I, J, F = np.meshgrid(pn, w0 / v, nu, indexing="ij")
    F, p, T = F.ravel(), I.ravel(), J.ravel()

    def diff(nt):
        full = wave_N(F, f, S0, W0, y, p, T, nt, k["R"], k["K"], k["sweeps"])
        sides = sum(narrow_N(F + s * f, S0, W0 / 2, y, p, T, nt, k["R"]) for s in (-1, 1))
        return full - narrow_N(F, S0, W0, y, p, T, nt, k["R"]) - sides

    return np.einsum("ij,ijl->l", M, richardson(diff, k["nt"]).reshape(I.shape))


def slow_table(P, a, g, q, h, y, k, pool=None):
    f, w = f_nodes(k)
    jobs = [(fi, P, a, g, q, h, y, k) for fi in f]
    parts = pool.map(slow_one_f, jobs, chunksize=1) if pool else list(map(slow_one_f, jobs))
    return grid(k["dnu"], k["npt"]), np.asarray(w) @ np.array(parts)


def line(P, a, g, q, h, y, s2, nu, standing_wave=True, narrow=NARROW, slow=SLOW, pool=None):
    """The line at detunings nu (MHz, |nu| <= 26); P in watt, the rest as in the text."""
    gn = grid(narrow["dnu"], narrow["npt"])
    out = smooth(gn, narrow_table(P, a, g, q, h, y, gn, narrow), s2, nu, narrow["npt"])
    if standing_wave:
        gs, C = slow_table(P, a, g, q, h, y, slow, pool)
        out = out + smooth(gs, C, s2, nu, slow["npt"])
    return out
