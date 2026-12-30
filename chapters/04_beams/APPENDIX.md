# Appendix 4. Beam imperfections

## Light shift and Rabi frequency of unequal beams

Consider two Gaussian beams with the powers $P_1$ and $P_2$, the radii $w_1$ and $w_2$ and the distance $d$ between their axes. The mean of $(S/\Omega)^2$, weighted at every point with the local signal $\Omega^2$, is

$$ \frac{\int S^2 dA}{\int \Omega^2 dA} = \left( \frac{\Delta\alpha}{2 T} \right)^2 \frac{\int (I_1 + I_2)^2 dA}{4 \cos^2\theta \int I_1 I_2 dA} . $$

The integrals of products of Gaussian functions are elementary:

$$ \int I_k^2 dA = \frac{P_k^2}{\pi w_k^2} , \qquad \int I_1 I_2 dA = \frac{2 P_1 P_2}{\pi (w_1^2 + w_2^2)} \exp\left( - \frac{2 d^2}{w_1^2 + w_2^2} \right) . $$

The square root of this ratio, divided by its value for equal beams, is the relative ratio of light shift to Rabi frequency of the chapter. For small differences it is

- $1 + \frac{1}{4} (d/w)^2$ for a distance $d$ of the axes,
- $1 + \frac{1}{4} \epsilon^2$ for a relative difference $\epsilon$ of the radii,
- $1 + \frac{1}{8} \epsilon^2$ for a relative difference $\epsilon$ of the powers,
- $1 + \frac{1}{2} \theta^2$ for an angle $\theta$ between the polarizations.

The program compares these expressions with a numerical sum over the focal plane.

## Misalignment of the retroreflected beam

In this section transverse lengths are given in units of the waist $w_0$ and axial lengths in units of the Rayleigh length $z_R$. A Gaussian beam then has the field

$$ u = \frac{1}{1 + i z} \exp\left( - \frac{x^2 + y^2}{1 + i z} \right) . $$

The retroreflected beam propagates in the opposite direction, so its field is the complex conjugate of such a $u$. For two equal beams the phases cancel in the product, and the Rabi frequency is real everywhere.

Four small parameters describe the difference between the two beams at the focus. Two of them concern the axis: the lateral displacement $a$ in units of the waist, and the tilt $b$ in units of the divergence $w_0 / z_R$. The other two concern the size: the relative difference $e$ of the two waists, and the distance $2 c$ of the two foci in units of $z_R$. The ratio of the two fields follows from the derivatives of $u$. At the distance $z$ from the focus, with the local radius $w$ and the Gouy phase $G = \arctan z$, it is

$$ \exp\left[ 2 (a + i b) e^{- i G} \frac{x}{w} + (e + i c) e^{- 2 i G} \left( \frac{2 r^2}{w^2} - 1 \right) \right] . $$

The real part $\eta$ of the bracket is half of the logarithm of the intensity ratio. The light shift is proportional to the sum of the intensities, so the ratio of light shift to Rabi frequency increases by the factor $\cosh \eta$, which is approximately $1 + \eta^2 / 2$. The imaginary part is a phase of the Rabi frequency. A moving atom experiences it as a frequency shift, in the same way as in a tilted beam.

At the focus $a$ and $e$ change the light shift, while $b$ and $c$ change the phase. Along the beam the two types of parameters are transformed into each other, $a$ and $b$ with the angle $G$ and $e$ and $c$ with $2 G$. At one Rayleigh length a difference of the waists has become a pure phase difference. The line depends only on the squares and on the products $a b$ and $e c$, and the contributions of these two products cancel between the two sides of the focus.

The overlap of the two fields is constant along the beam. The fraction of the light that is not coupled back into the fiber is $a^2 + b^2 + e^2 + c^2$ for small parameters.

A lens behind the cell that is displaced by $\delta$ along the beam shifts the focus of the retroreflected beam by $2 \delta$, which gives $c = \delta / z_R$. At a waist of 25 µm the Rayleigh length is only 2.0 mm. A displacement of 0.2 mm then causes a loss of 1%, compared with 0.6 mm at 43 µm.

The library calculates the line as follows. An atom at the distance $r$ from the axis experiences $\eta^2$ and the phase as small time-dependent changes of its light shift and its Rabi frequency. The program [two_beams.py](../../rb5s6s/two_beams.py) solves the Bloch equations once for each of the few time profiles that occur, for all light shifts, Rabi frequencies and speeds. The subsequent sum over all trajectories takes several milliseconds. Figure 4.2 compares it with lines calculated from the complex fields on every trajectory without any expansion.

## Defocus of the retroreflected beam

Halfway between two foci that are separated by $2 c$ Rayleigh lengths, for arbitrary $c$, the product of the two fields is

$$ \frac{1}{1 + c^2} \exp\left( - \frac{2 (1 - i c)}{1 + c^2} \frac{r^2}{w_0^2} \right) . $$

Light shift and Rabi frequency are reduced by the factor $1 + c^2$. The beams are wider at this position, so an atom interacts longer with the light and a narrower line is expected. However, the atom also crosses a phase that varies with $r^2$, which broadens the line. In the weak-field limit the transit width depends only on $|1 - i c|^2 / (1 + c^2) = 1$, and the two effects cancel exactly. The line is that of two equal beams with a lower intensity.

This result applies to Gaussian beams only. The angular spectrum of a clipped beam ends at a sharp limit. For two such beams with a common focus the two-photon amplitude decreases almost linearly with its transverse momentum. For separated foci it is nearly constant up to the limit, and the line becomes broader. For the beam of 2025 a lens displaced by 9 mm reduces the intensity by half and adds 0.6 MHz to the width. Two axes separated by 1.2 waists have nearly the same effect. [Chapter 16](../16_data_2025/README.md) uses this result to exclude both, for a focus with the calculated waist.

## Doppler broadening by a beam tilt

An atom with the velocity component $v_x$ in the plane of the tilt experiences a residual two-photon Doppler shift of $\epsilon v_x / \lambda$, for a small tilt angle $\epsilon$. In a thermal gas this shift has a Gaussian distribution. Its full width at half maximum is

$$ \frac{\epsilon}{\lambda} 2 \sqrt{\ln 2} v_p . $$

At 130 °C and 993 nm it is 0.47 MHz for 1 mrad.

## Mode of a single-mode fiber

The beam emitted by a single-mode fiber is close to a Gaussian beam, with small deviations. Its expansion in Laguerre-Gaussian modes contains the Gaussian mode and mainly the mode with two dark rings, $L_2(2 r^2 / w^2) = 1 - 4 r^2 / w^2 + 2 r^4 / w^4$. For a step-index fiber the amplitude of this mode is 8, 6 and 4% of the Gaussian amplitude for $V$ = 2.0, 2.2 and 2.4. Higher modes contribute 3% and less. For $V$ = 2.2 the intensity at the beam radius is 17% lower than that of a Gaussian beam of the same power, and the power beyond one and a half radii is twice as high.

Both beams contain this mode, so its effect on the line is linear in the mode amplitude. Its relative phase evolves with $4 G$ along the beam, which reverses the sign of the contribution, so a long detected length averages part of it. A model of the line should contain the actual profile, from the specifications of the fiber or from a camera image.

## Parameters of imperfect beams

The fits of chapters [13](../13_total_error/README.md) and [17](../17_new_campaign/README.md) describe the beams with twelve parameters. Their magnitudes correspond to a carefully aligned experiment.

Seven parameters describe the retroreflected beam. Its displacement, tilt, waist difference and axial focus displacement and two parameters of an elliptical profile are specified by the fraction of the light that is not coupled back into the fiber, 1% for each. The angle between the polarizations is 3°. Both beams are astigmatic, with a difference of 5% between the two waists and an axial distance of 0.2 Rayleigh lengths between the two foci. A halo of twice the beam radius contains 1% of the power, and the higher-order component of the fiber mode is known to 1% of the amplitude. The focus is displaced by 0.5 mm from the center of the detected length.

## Average over the detected length

At the distance $z$ from the focus the light shift and the Rabi frequency are reduced by the factor $g = 1 + (z/z_R)^2$. The cross section of the beam increases by the same factor. In the weak-field limit the signal of a slice is proportional to $1/g$, and its mean shift as well. The mean of the line over the length $\pm L$ is therefore

$$ \frac{2}{3} S_0 \frac{\int_0^L g^{-2} dz}{\int_0^L g^{-1} dz} = \frac{2}{3} S_0 \frac{1}{2} \left[ 1 + \frac{\zeta}{(1 + \zeta^2) \arctan\zeta} \right] , \qquad \zeta = \frac{L}{z_R} . $$

For 43 µm and 3.4 mm the last factor is 0.91.
