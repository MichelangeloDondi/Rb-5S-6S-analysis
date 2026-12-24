# Appendix of chapter 2

## The three moments

Take a weak drive and an atom without decay. On its path the atom sees the relative intensity $u(t)$ and collects the phase $\phi(t)$ with $\dot\phi = 2 \pi S_0 u$. Its spectrum is the squared Fourier transform of $A(t) = u e^{i \phi}$. Every factor $\nu$ under an integral over the spectrum is a time derivative of $A$, divided by $2 \pi i$. This gives

$$ \int |\tilde A|^2 d\nu = \int u^2 dt , \qquad \int \nu |\tilde A|^2 d\nu = S_0 \int u^3 dt , $$

$$ \int \nu^2 |\tilde A|^2 d\nu = S_0^2 \int u^4 dt + \frac{1}{4 \pi^2} \int \dot u^2 dt , $$

$$ \int \nu^3 |\tilde A|^2 d\nu = S_0^3 \int u^5 dt + \frac{5 S_0}{4 \pi^2} \int u \dot u^2 dt . $$

The last term comes from the chirp, the change of the transition frequency while the atom is excited.

In a Gaussian beam $u = a \exp(-2 v^2 t^2 / w_0^2)$ with $a = \exp(-2 r^2 / w_0^2)$. All integrals over the time are elementary. The atoms have the weight $v^2 \exp(-v^2/v_p^2)$ for the speed and the same weight for all distances $r$. After both sums, with $b = v_p / 2 \pi w_0$,

$$ \langle \nu \rangle = \tfrac{2}{3} S_0 , \qquad \langle \nu^2 \rangle = \tfrac{1}{2} S_0^2 + 2 b^2 , \qquad \langle \nu^3 \rangle = \tfrac{2}{5} S_0^3 + \tfrac{40}{9} S_0 b^2 . $$

The variance is $\langle \nu^2 \rangle - \langle \nu \rangle^2$. The third central moment is

$$ \mu_3 = \langle \nu^3 \rangle - 3 \langle \nu \rangle \langle \nu^2 \rangle + 2 \langle \nu \rangle^3 = \left( \tfrac{40}{9} - 4 \right) S_0 b^2 + \left( \tfrac{2}{5} - 1 + \tfrac{16}{27} \right) S_0^3 = \tfrac{4}{9} S_0 b^2 - \tfrac{1}{135} S_0^3 . $$

## If the shift were independent of the path

Then the line would be the sum of displaced copies of the line without shift. The share of the signal with the shift $S$ between 0 and $S_0$ grows in proportion to $S$. This distribution has the mean $\frac{2}{3} S_0$, the variance $\frac{1}{18} S_0^2$ and the third moment $-\frac{1}{135} S_0^3$. The transit adds nothing to the third moment, because its line is symmetric. The term with $b^2$ is missing.

## Moments of a line with decay

The decay gives the line wings that fall as $1/\nu^2$, so its variance is not finite. The program reads the moments from the Fourier transform. It divides the transform by the factor $\exp(-\pi \Gamma t)$ of the decay. The logarithm of the rest is a power series,

$$ \ln \frac{\tilde L(t)}{\tilde L(0)} + \pi \Gamma t = 2 \pi i \mu_1 t - \tfrac{1}{2} (2 \pi)^2 \mu_2 t^2 - \tfrac{i}{6} (2 \pi)^3 \mu_3 t^3 + \dots $$
