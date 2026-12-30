# Blind test with a second program

The files of this folder verify the calculation of the line with a second program, [`second_program.py`](second_program.py). A separate instance of an AI assistant wrote it from the equations below, without access to this repository. It uses its own time integration, its own averages over the atoms and its own treatment of the standing wave.

The program then drew four sets of undisclosed parameters, wrote the lines to [`lines.csv`](lines.csv) and stored the parameters in [`hidden.json`](hidden.json). This file was opened only after the joint fit of all lines had been completed. The fits were later repeated with noise of the laser frequency and with improved derivatives, which changes the result without noise by at most 0.4%.

## Equations provided to the second program

Two equal beams of the wavelength λ = 993.4 nm propagate along z in opposite directions, with the waist $w_0 = 43$ µm · q. An atom with the transverse speed v at the distance r from the axis experiences the relative intensity

$$ u(t) = \frac{1}{1 + (z/z_R)^2} \exp\left( - \frac{2 (r^2 + v^2 t^2)}{w(z)^2} \right) , \qquad w(z)^2 = w_0^2 \left( 1 + (z/z_R)^2 \right) , \qquad z_R = \pi w_0^2 / \lambda . $$

With the velocity $v_z$ along the beams it moves through a standing wave, $m(t) = 1 + \cos(2 \pi f t + \varphi)$ with $f = 2 v_z / \lambda$ and a random phase. Light shift and two-photon Rabi frequency are $S = S_0 u m$ and $\Omega = \Omega_0 u m$ with

$$ S_0 = 3.5437 P a g / q^2 , \qquad \Omega_0 = 4.4287 P g / q^2 \qquad \text{(MHz, power P in W)} . $$

The populations of the atom are $\rho_1$ (5S, initially one), $\rho_2$ (6S) and $\rho_3$ (5P), and c is the coherence. With $R = 2 \pi \Omega \mathrm{Im}(c)$

$$ \dot\rho_1 = - R + B \rho_3 / \tau , \qquad \dot\rho_2 = R - \Gamma \rho_2 , \qquad \dot\rho_3 = \Gamma \rho_2 - \rho_3 / \tau , $$

$$ \dot c = \left[ 2 \pi i (\nu - S) - \Gamma / 2 - \pi y \right] c + \frac{i}{2} 2 \pi \Omega (\rho_1 - \rho_2) , $$

with Γ/2π = 3.4925 MHz, τ = 26.74 ns and B = 0.7517. The atom contributes the integral of R along its trajectory.

The most probable speed of the vapor is U = 280.98 m/s. The line is the integral over z from −H to H with H = 3.375 mm · h, over all r, over v with the weight $v f(v)$ and $f(v) = 2 v / U^2 \exp(-v^2/U^2)$, over $v_z$ and over the phase. It is averaged over a Gaussian of the variance s2 and shifted by nu0.

The undisclosed parameters are the relative polarizability a, power g, waist q and length h, the collisional width y, s2 and nu0.
