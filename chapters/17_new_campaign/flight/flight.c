/* Line of atoms that fly in three dimensions through the complete field of two focused beams.

   Everything is written from the equations, and nothing is taken from the library rb5s6s. An atom has the driven ground
   level, the upper level 6S and K hyperfine levels of 5P with their own lifetimes. What ends in the other ground level
   is lost. The light field is the sum of two Gaussian beams that run against each other, with the phase of the plane
   wave, the curvature of the wave fronts and the Gouy phase. It may carry a phase modulation. The coupling follows the
   square of the complex field and the light shift the square of its modulus, at the place of the atom and at every time
   step (Runge-Kutta of fourth order). Paths, speeds and phases come from a sequence of low discrepancy with a random
   start.

   input:  waist wavelength retro speed length  shift coupling width  index frequency  from to  atoms seed simple
           K, then K lines: share of the decays of 6S, share of its own decays that returns, lifetime in s
           M, then M detunings in MHz
   Lengths in m, the most probable speed in m/s, shift, coupling (at the center of the focus) and width in MHz. "from"
   and "to" limit 2 v_z / wavelength in MHz. "simple" is 1 for the mean field at a fixed place along the beam.
   output: M lines with the detuning and the excitations in the unit n u w per length of the beam. */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define MAXM 128
#define MAXK 8
static double w0, lam, rho, u, L, S0, Om0, Gam, idx, fm, fmin_, fmax_;
static int K, M, simple;
static double sh[MAXK], home[MAXK], tau[MAXK], nu[MAXM];
static const double PI = 3.14159265358979323846;

static double erfinv_(double y) {
  double a = 0.147, s = y < 0 ? -1 : 1, l = log(1 - y * y), t = 2 / (PI * a) + l / 2;
  double x = s * sqrt(sqrt(t * t - l / a) - t);
  for (int i = 0; i < 3; i++) x -= (erf(x) - y) / (2 / sqrt(PI) * exp(-x * x));
  return x;
}

typedef struct { double cr[MAXM], ci[MAXM], a[MAXM], e[MAXM], n[MAXM], p[MAXK][MAXM]; } State;

static void rhs(const State *restrict y, double shift, double wr, double wi, State *restrict d) {
  /* shift and coupling in rad/s. dc/dt = [i (2 pi nu - shift) - G/2] c + i W/2 (a - e),  rate = Im(conj(W) c) */
  double g = 2e6 * PI * Gam;
  for (int j = 0; j < M; j++) {
    double del = 2e6 * PI * nu[j] - shift, inv = 0.5 * (y->a[j] - y->e[j]);
    d->cr[j] = -del * y->ci[j] - 0.5 * g * y->cr[j] - wi * inv;
    d->ci[j] = del * y->cr[j] - 0.5 * g * y->ci[j] + wr * inv;
    double rate = wr * y->ci[j] - wi * y->cr[j];
    d->n[j] = rate;
    d->e[j] = rate - g * y->e[j];
    d->a[j] = -rate;
  }
  for (int k = 0; k < K; k++) {
    double in = g * sh[k], out = 1.0 / tau[k], back = home[k] / tau[k];
    for (int j = 0; j < M; j++) {
      d->p[k][j] = in * y->e[j] - out * y->p[k][j];
      d->a[j] += back * y->p[k][j];
    }
  }
}

static void field(double t, double b, double v, double z0, double vz, double chi0, double mod0, double *s, double *wr,
                  double *wi) {
  double zr = PI * w0 * w0 / lam, k = 2 * PI / lam;
  double z = simple ? z0 : z0 + vz * t, r2 = b * b + v * v * t * t;
  double q = 1 + z * z / (zr * zr), g2 = exp(-2 * r2 / (w0 * w0 * q)) / q;
  double as = 2e6 * PI * S0 * g2, aw = 2e6 * PI * Om0 * g2, re, im;
  if (simple) {
    *s = as; re = aw; im = 0;
  } else {
    double chi = 2 * (chi0 + k * vz * t + 0.5 * k * r2 * z / (z * z + zr * zr) - atan2(z, zr));
    double c = cos(chi), si = sin(chi), m = 2 * sqrt(rho);
    *s = as * (1 + rho + m * c) / (1 + rho);
    re = aw * (m + (1 + rho) * c) / m;
    im = aw * (1 - rho) * si / m;
  }
  if (idx != 0) {
    double th = idx * sin(2e6 * PI * fm * t + mod0), ct = cos(th), st = sin(th), x = re * ct - im * st;
    im = re * st + im * ct; re = x;
  }
  *wr = re; *wi = im;
}

int main(void) {
  long N; unsigned long seed;
  if (scanf("%lf %lf %lf %lf %lf %lf %lf %lf %lf %lf %lf %lf %ld %lu %d", &w0, &lam, &rho, &u, &L, &S0, &Om0, &Gam, &idx, &fm,
            &fmin_, &fmax_, &N, &seed, &simple) != 15) return 1;
  if (scanf("%d", &K) != 1) return 1;
  for (int k = 0; k < K; k++) if (scanf("%lf %lf %lf", sh + k, home + k, tau + k) != 3) return 1;
  if (scanf("%d", &M) != 1) return 1;
  double top = 0;
  for (int j = 0; j < M; j++) { if (scanf("%lf", nu + j) != 1) return 1; if (fabs(nu[j]) > top) top = fabs(nu[j]); }
  /* generalized golden ratio in six dimensions */
  double ph = 1.5, al[6], sf[6];
  for (int i = 0; i < 60; i++) ph = pow(1 + ph, 1.0 / 7.0);
  srand48((long)seed);
  for (int i = 0; i < 6; i++) { al[i] = fmod(pow(1 / ph, i + 1), 1.0); sf[i] = drand48(); }
  static State y, d1, d2, d3, d4, tmp;
  double *sum = calloc(MAXM, 8);
  double zr = PI * w0 * w0 / lam, sigf = u / sqrt(2.0) * 2 / lam * 1e-6; /* MHz */
  double lo = erf(fmin_ / sigf / sqrt(2.0)), hi = erf(fmax_ / sigf / sqrt(2.0));
  for (long i = 0; i < N; i++) {
    double q[6];
    for (int l = 0; l < 6; l++) q[l] = fmod(sf[l] + (i + 1) * al[l], 1.0);
    double yv = sqrt(-log(1 - q[0])); if (yv < 0.01) yv = 0.01;
    double v = yv * u, z0 = L * (2 * q[2] - 1), wz = w0 * sqrt(1 + z0 * z0 / (zr * zr));
    double A = sqrt(2.5), E = erf(A * 2.4), xb = erfinv_(q[1] * E) / A;
    double weight = 2 * yv * sqrt(PI / 2.5) / 2 * E * exp(2.5 * xb * xb) * wz / w0 * (hi - lo);
    double sg = q[3] < 0.5 ? -1 : 1, qq = q[3] < 0.5 ? 2 * q[3] : 2 * q[3] - 1;
    double f = erfinv_(lo + qq * (hi - lo)) * sqrt(2.0) * sigf, vz = sg * f * 1e6 * lam / 2;
    double b = xb * wz, chi0 = 2 * PI * q[4], mod0 = 2 * PI * q[5];
    double T = 3.0 * wz / v, dt = 1.0 / (22e6 * (top + 2 * S0 + 2 * Om0 + Gam + (idx != 0 ? 3 * fm : 0)));
    if (!simple) { double dz = 1.0 / (16e6 * (f + 20)); if (dz < dt) dt = dz; }
    long n = (long)(2 * T / dt) + 1; dt = 2 * T / n;
    memset(&y, 0, sizeof(State));
    for (int j = 0; j < M; j++) y.a[j] = 1;
    double s0, r0, i0, s1, r1, i1, s2, r2_, i2;
    field(-T, b, v, z0, vz, chi0, mod0, &s0, &r0, &i0);
    for (long m = 0; m < n; m++) {
      double t = -T + m * dt;
      field(t + 0.5 * dt, b, v, z0, vz, chi0, mod0, &s1, &r1, &i1);
      field(t + dt, b, v, z0, vz, chi0, mod0, &s2, &r2_, &i2);
      double *Y = (double *)&y, *TT = (double *)&tmp, *D1 = (double *)&d1, *D2 = (double *)&d2, *D3 = (double *)&d3, *D4 = (double *)&d4;
      int blocks = 5 + K; /* arrays of the state */
      rhs(&y, s0, r0, i0, &d1);
      for (int bl = 0; bl < blocks; bl++) for (int j = 0; j < M; j++) TT[bl * MAXM + j] = Y[bl * MAXM + j] + 0.5 * dt * D1[bl * MAXM + j];
      rhs(&tmp, s1, r1, i1, &d2);
      for (int bl = 0; bl < blocks; bl++) for (int j = 0; j < M; j++) TT[bl * MAXM + j] = Y[bl * MAXM + j] + 0.5 * dt * D2[bl * MAXM + j];
      rhs(&tmp, s1, r1, i1, &d3);
      for (int bl = 0; bl < blocks; bl++) for (int j = 0; j < M; j++) TT[bl * MAXM + j] = Y[bl * MAXM + j] + dt * D3[bl * MAXM + j];
      rhs(&tmp, s2, r2_, i2, &d4);
      for (int bl = 0; bl < blocks; bl++) for (int j = 0; j < M; j++)
        Y[bl * MAXM + j] += dt / 6 * (D1[bl * MAXM + j] + 2 * D2[bl * MAXM + j] + 2 * D3[bl * MAXM + j] + D4[bl * MAXM + j]);
      s0 = s2; r0 = r2_; i0 = i2;
    }
    for (int j = 0; j < M; j++) sum[j] += weight * y.n[j];
  }
  for (int j = 0; j < M; j++) printf("%.17g %.17g\n", nu[j], sum[j] / N);
  return 0;
}
