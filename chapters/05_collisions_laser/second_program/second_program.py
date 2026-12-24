"""Independent Monte Carlo of D1/D2 radiation trapping around a thin 6S excitation beam.
Units: micrometre, MHz (frequencies relative to the 85Rb line centre of gravity of each D line)."""

import argparse
import time

import numpy as np
from scipy.special import voigt_profile
from sympy import Rational as Q
from sympy.physics.wigner import wigner_6j

kB, amu = 1.380649e-23, 1.66053907e-27
ISO = [
    dict(name="85", I=Q(5, 2), ab=0.7217, m=84.911789738 * amu),
    dict(name="87", I=Q(3, 2), ab=0.2783, m=86.909180527 * amu),
]
DENS = {130: 35.6e18, 110: 11.2e18, 90: 3.1e18}  # m^-3, total Rb
LAM = [794.979e-9, 780.241e-9]  # D1, D2
GAM = [5.75, 6.07]  # natural FWHM, MHz
JE = [Q(1, 2), Q(3, 2)]
SHARE = [0.341, 0.659]  # 6S -> 5P1/2, 5P3/2
ISHIFT = 78.0  # 87 minus 85


def Eg(i, F):
    I = ISO[i]["I"]
    D = [3035.73, 6834.68][i]
    return D * float(I / (2 * I + 1)) if F == I + Q(1, 2) else -D * float((I + 1) / (2 * I + 1))


def Ee(i, line, F):
    if line == 0:
        I = ISO[i]["I"]
        D = [361.6, 816.7][i]
        return D * float(I / (2 * I + 1)) if F == I + Q(1, 2) else -D * float((I + 1) / (2 * I + 1))
    iv = [[29.4, 63.4, 120.6], [72.2, 156.9, 266.7]][i]
    Fs = excF(i, 1)
    lv = np.concatenate([[0], np.cumsum(iv)])
    g = np.array([float(2 * f + 1) for f in Fs])
    return float(lv[Fs.index(F)] - (g * lv).sum() / g.sum())


def gF(i):
    I = ISO[i]["I"]
    return [I - Q(1, 2), I + Q(1, 2)]


def excF(i, line):
    I, J = ISO[i]["I"], JE[line]
    return [abs(I - J) + k for k in range(int(I + J - abs(I - J)) + 1)]


def br(Ju, Fu, Jl, Fl, I):
    """branching ratio of (Ju,Fu) -> (Jl,Fl)"""
    if abs(Fu - Fl) > 1:
        return 0.0
    return float((2 * Fl + 1) * (2 * Ju + 1) * wigner_6j(Jl, Ju, 1, Fu, Fl, I) ** 2)


class Model:
    def __init__(self, T, ntot=None, dnu=1.0, span=16000.0):
        self.TK = T + 273.15
        ntot = DENS[T] if ntot is None else ntot
        self.sig = np.zeros((2, 2))
        for i in range(2):
            for L in range(2):
                self.sig[i, L] = np.sqrt(kB * self.TK / ISO[i]["m"]) / LAM[L] * 1e-6
        self.x0, self.dnu = -span, dnu
        x = np.arange(-span, span + dnu, dnu)
        self.x = x
        NG = len(x)
        K = 12
        self.cum = np.zeros((2, NG, K))
        self.mu = np.zeros((2, NG))
        self.mu32 = np.zeros((2, NG))
        self.mu23 = np.zeros((2, NG))
        self.nu0 = np.zeros((2, K))
        self.iso = np.zeros((2, K), int)
        self.Eg0 = np.zeros((2, K))
        self.p_up = np.zeros((2, K))
        self.lower3 = np.zeros((2, K), int)
        self.Eglo = np.array([Eg(i, gF(i)[0]) for i in range(2)])
        self.Eghi = np.array([Eg(i, gF(i)[1]) for i in range(2)])
        self.integ = np.zeros((2, K))  # integrated mu (1/um * MHz)
        for L in range(2):
            k = 0
            for i in range(2):
                I = ISO[i]["I"]
                for F in gF(i):
                    for Fp in excF(i, L):
                        if abs(F - Fp) > 1:
                            continue
                        b = br(JE[L], Fp, Q(1, 2), F, I)
                        n = ntot * ISO[i]["ab"]
                        S = (
                            n
                            * LAM[L] ** 2
                            / (8 * np.pi)
                            * (2 * np.pi * GAM[L] * 1e6)
                            * float(2 * Fp + 1)
                            * b
                            / float(2 * (2 * I + 1))
                        )  # m^-1 Hz
                        nu0 = Ee(i, L, Fp) - Eg(i, F) + (ISHIFT if i else 0.0)
                        prof = S * voigt_profile(x - nu0, self.sig[i, L], GAM[L] / 2) * 1e-6 * 1e-6  # um^-1
                        self.integ[L, k] = S * 1e-6 * 1e-6
                        self.nu0[L, k] = nu0
                        self.iso[L, k] = i
                        self.Eg0[L, k] = Eg(i, F)
                        self.p_up[L, k] = br(JE[L], Fp, Q(1, 2), gF(i)[1], I)  # P(final = upper ground level)
                        self.mu[L] += prof
                        self.cum[L, :, k] = self.mu[L]
                        if i == 0:
                            lo, hi = gF(0)
                            if F == hi:
                                self.mu32[L] += prof * br(JE[L], Fp, Q(1, 2), lo, I)
                            else:
                                self.mu23[L] += prof * br(JE[L], Fp, Q(1, 2), hi, I)
                        self.lower3[L, k] = 1 if i == 0 and F == gF(0)[1] else (-1 if i == 0 else 0)
                        k += 1
            for kk in range(k, K):
                self.cum[L, :, kk] = self.mu[L] * 2 + 1
                self.integ[L, kk] = 0
        # cascade table: 6S F=3 -> (line, F') -> 5S F
        self.casc = []  # (prob, line, nu0, Ffinal)
        I = ISO[0]["I"]
        for L in range(2):
            for Fp in excF(0, L):
                b1 = br(Q(1, 2), Q(3), JE[L], Fp, I)
                for F in gF(0):
                    p = SHARE[L] * b1 * br(JE[L], Fp, Q(1, 2), F, I)
                    if p > 0:
                        self.casc.append((p, L, Ee(0, L, Fp) - Eg(0, F), int(F)))
        self.casc = np.array(self.casc)

    def idx(self, nu):
        t = (nu - self.x0) / self.dnu
        j = np.clip(t.astype(np.int64), 0, len(self.x) - 2)
        return j, np.clip(t - j, 0, 1)

    def interp(self, tab, L, j, f):
        return tab[L, j] * (1 - f) + tab[L, j + 1] * f


def sample_par(x, a, rng):
    """t from exp(-t^2)/((t-x)^2+a^2), Lee-type rejection, vectorised."""
    s = np.where(x < 0, -1.0, 1.0)
    x = np.abs(x)
    u0 = np.where(x < 0.8, 0.0, np.minimum(x - 0.5 / np.maximum(x, 0.8), 4.0))
    th0 = np.arctan((u0 - x) / a)
    e = np.exp(-u0 * u0)
    wl = th0 + np.pi / 2
    p = wl / (wl + e * (np.pi / 2 - th0))
    out = np.empty_like(x)
    todo = np.arange(len(x))
    while todo.size:
        n = todo.size
        r1, r2, r3 = rng.random(n), rng.random(n), rng.random(n)
        left = r1 < p[todo]
        t0 = th0[todo]
        th = np.where(left, -np.pi / 2 + r2 * (t0 + np.pi / 2), t0 + r2 * (np.pi / 2 - t0))
        t = x[todo] + a[todo] * np.tan(th)
        acc = r3 < np.exp(-t * t + np.where(left, 0.0, u0[todo] ** 2))
        out[todo[acc]] = t[acc]
        todo = todo[~acc]
    return out * s


def iso_dir(n, rng):
    c = 2 * rng.random(n) - 1
    ph = 2 * np.pi * rng.random(n)
    s = np.sqrt(1 - c * c)
    return s * np.cos(ph), s * np.sin(ph), c


def scatter(m, L, j, f, nu, mu, rng, crd=False):
    """absorb photon (line L, lab frequency nu); returns transition k, finalupper flag, atom-frame out freq,
    parallel Doppler shift, width of perpendicular shift"""
    n = nu.size
    cum = m.cum[L, j] * (1 - f)[:, None] + m.cum[L, j + 1] * f[:, None]
    k = (cum < (rng.random(n) * mu)[:, None]).sum(1)
    k = np.minimum(k, np.where(L == 1, 11, 7))
    i = m.iso[L, k]
    sg = m.sig[i, L] * np.sqrt(2)
    a = np.array(GAM)[L] / 2 / sg
    t = sample_par((nu - m.nu0[L, k]) / sg, a, rng)
    dpar = t * sg
    up = rng.random(n) < m.p_up[L, k]
    Egf = np.where(up, m.Eghi[i], m.Eglo[i])
    if crd:  # alternative: redistribution over the natural width in the atom frame
        nat = m.nu0[L, k] + np.array(GAM)[L] / 2 * np.tan(np.pi * (rng.random(n) - 0.5)) + m.Eg0[L, k] - Egf
    else:  # collisionless: energy conserved in the atom frame
        nat = nu - dpar + m.Eg0[L, k] - Egf
    return k, up, nat, dpar, m.sig[i, L]


def cascade(m, n, rng):
    c = m.casc
    p = np.cumsum(c[:, 0])
    row = np.searchsorted(p, rng.random(n) * p[-1])
    L = c[row, 1].astype(int)
    nu = c[row, 2] + np.array(GAM)[L] / 2 * np.tan(np.pi * (rng.random(n) - 0.5)) + m.sig[0, L] * rng.standard_normal(n)
    return L, nu


RAD = np.array([5, 10, 20, 30, 50, 75, 100, 150, 200.0])
HW = np.clip(0.1 * RAD, 1.0, 5.0)
EDGE = np.stack([RAD - HW, RAD + HW], 1).ravel()
AREA = np.pi * ((RAD + HW) ** 2 - (RAD - HW) ** 2)


def run_chunk(m, w, n, rng, rdrop=1500.0, crd=False, nmax=None):
    """returns track-length scores [9,2], collision scores [9,2] (events per unit area, per excitation) and totals"""
    tl = np.zeros((9, 2))
    col = np.zeros((9, 2))
    tot = np.zeros(4)  # N32,N23,Nabs,unused
    sw = w / np.sqrt(8)
    x, y = sw * rng.standard_normal(n), sw * rng.standard_normal(n)
    L, nu = cascade(m, n, rng)
    nx, ny, nz = iso_dir(n, rng)
    emax2 = EDGE[-1] ** 2
    step = 0
    while nu.size and (nmax is None or step < nmax):
        step += 1
        j, f = m.idx(nu)
        mu = m.interp(m.mu, L, j, f)
        s = rng.exponential(size=nu.size) / mu
        a = nx * nx + ny * ny + 1e-300
        b = x * nx + y * ny
        r2 = x * x + y * y
        sexit = (-b + np.sqrt(np.maximum(b * b - a * (r2 - rdrop**2), 0))) / a
        alive = s < sexit
        seg = np.where(alive, s, sexit)
        near = np.nonzero(b * b - a * (r2 - emax2) > 0)[0]
        if near.size:
            an, bn = a[near][:, None], b[near][:, None]
            D = bn * bn - an * (r2[near][:, None] - EDGE**2)
            sq = np.sqrt(np.maximum(D, 0))
            sn = seg[near][:, None]
            ln = np.clip((-bn + sq) / an, 0, sn) - np.clip((-bn - sq) / an, 0, sn)
            ann = ln[:, 1::2] - ln[:, 0::2]
            jn, fn, Ln = j[near], f[near], L[near]
            tl[:, 0] += m.interp(m.mu32, Ln, jn, fn) @ ann
            tl[:, 1] += m.interp(m.mu23, Ln, jn, fn) @ ann
        keep = np.nonzero(alive)[0]
        x = x[keep] + s[keep] * nx[keep]
        y = y[keep] + s[keep] * ny[keep]
        L, nu, mu, j, f = L[keep], nu[keep], mu[keep], j[keep], f[keep]
        nx, ny, nz = nx[keep], ny[keep], nz[keep]
        if not nu.size:
            break
        k, up, nat, dpar, sgp = scatter(m, L, j, f, nu, mu, rng, crd)
        low = m.lower3[L, k]
        e32 = (low == 1) & ~up
        e23 = (low == -1) & up
        tot[0] += e32.sum()
        tot[1] += e23.sum()
        tot[2] += nu.size
        rho = np.sqrt(x * x + y * y)
        for c, ev in enumerate((e32, e23)):
            h = np.searchsorted(EDGE, rho[ev])
            cnt = np.bincount(h, minlength=19)
            col[:, c] += cnt[1:18:2]
        ox, oy, oz = iso_dir(nu.size, rng)
        cth = np.clip(nx * ox + ny * oy + nz * oz, -1, 1)
        nu = nat + dpar * cth + sgp * np.sqrt(1 - cth * cth) * rng.standard_normal(nu.size)
        nx, ny, nz = ox, oy, oz
    return tl / AREA[:, None] / n, col / AREA[:, None] / n, tot / n


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("T", type=int)
    ap.add_argument("w", type=float)
    ap.add_argument("--sec", type=float, default=200)
    ap.add_argument("--chunk", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--crd", action="store_true")
    ap.add_argument("--out")
    A = ap.parse_args()
    m = Model(A.T)
    rng = np.random.default_rng([A.seed, A.T, int(A.w), int(A.crd)])
    t0 = time.time()
    TL, CO, TT = [], [], []
    while time.time() - t0 < A.sec or len(TL) < 4:
        tl, co, tt = run_chunk(m, A.w, A.chunk, rng, crd=A.crd)
        TL.append(tl)
        CO.append(co)
        TT.append(tt)
    np.savez(A.out, TL=np.array(TL), CO=np.array(CO), TT=np.array(TT), T=A.T, w=A.w, chunk=A.chunk)
    M = len(TL)
    norm = np.pi * A.w**2 / 4
    TL = np.array(TL) * norm
    CO = np.array(CO) * norm
    print(f"T={A.T} w={A.w} crd={A.crd} chunks={M} photons={M * A.chunk} per-photon N32,N23,Nabs=", np.mean(TT, 0)[:3])
    print(" r    G32     err     G23     err     G       err     | G(collision) err")
    for q, r in enumerate(RAD):
        cols = [TL[:, q, 0], TL[:, q, 1], TL[:, q, 0] - TL[:, q, 1], CO[:, q, 0] - CO[:, q, 1]]
        v = [(c.mean(), c.std(ddof=1) / np.sqrt(M)) for c in cols]
        print(f"{r:4.0f} " + " ".join(f"{a:.4f} {b:.4f}" for a, b in v))
