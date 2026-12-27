# Appendix of chapter 4

## Two unequal beams

Take two Gaussian beams with the powers $P_1$ and $P_2$, the radii $w_1$ and $w_2$ and the distance $d$ between their axes. The mean of $(S/\Omega)^2$, with every place weighted by its signal $\Omega^2$, is

$$ \frac{\int S^2 dA}{\int \Omega^2 dA} = \left( \frac{\Delta\alpha}{2 T} \right)^2 \frac{\int (I_1 + I_2)^2 dA}{4 \cos^2\theta \int I_1 I_2 dA} . $$

The integrals of products of Gaussian functions are elementary:

$$ \int I_k^2 dA = \frac{P_k^2}{\pi w_k^2} , \qquad \int I_1 I_2 dA = \frac{2 P_1 P_2}{\pi (w_1^2 + w_2^2)} \exp\left( - \frac{2 d^2}{w_1^2 + w_2^2} \right) . $$

The square root of the ratio, divided by its value for equal beams, is what the page calls shift over coupling. For small differences it is

- $1 + \frac{1}{4} (d/w)^2$ for a distance $d$ of the axes,
- $1 + \frac{1}{4} \epsilon^2$ for a relative difference $\epsilon$ of the radii,
- $1 + \frac{1}{8} \epsilon^2$ for a relative difference $\epsilon$ of the powers,
- $1 + \frac{1}{2} \theta^2$ for an angle $\theta$ between the polarizations.

The program compares these numbers with a sum over the plane of the focus.

## Four ways to miss the forward beam

Lengths across the beam are in units of its waist $w_0$ here, and lengths along it in units of the Rayleigh length $z_R$. A Gaussian beam then has the field

$$ u = \frac{1}{1 + i z} \exp\left( - \frac{x^2 + y^2}{1 + i z} \right) . $$

The returning beam runs the other way, so its field is the complex conjugate of such a $u$. For two equal beams the phases cancel in the product, and the coupling is real everywhere.

Four small numbers describe how the two beams differ at the focus. Two of them belong to the axis: the distance $a$ over the waist, and the angle $b$ over the divergence $w_0 / z_R$. The other two belong to the size: the relative difference $e$ of the two waists, and the distance $2 c$ of the two foci over $z_R$. The ratio of the two fields follows from the derivatives of $u$. At the distance $z$ from the focus, with the radius $w$ there and the Gouy phase $G = \arctan z$, it is

$$ \exp\left[ 2 (a + i b) e^{- i G} \frac{x}{w} + (e + i c) e^{- 2 i G} \left( \frac{2 r^2}{w^2} - 1 \right) \right] . $$

The real part $\eta$ of the bracket is half of the logarithm of the ratio of the two intensities. The light shift follows their sum, so light shift over coupling grows by the factor $\cosh \eta$, which is about $1 + \eta^2 / 2$. The imaginary part is a phase of the coupling. An atom that flies through it sees another frequency, as in a beam that it crosses at an angle.

At the focus $a$ and $e$ change the light shift, while $b$ and $c$ change the phase. Along the beam the two kinds turn into each other, $a$ and $b$ with the angle $G$ and $e$ and $c$ with $2 G$. At one Rayleigh length a difference of the waists has become a difference of the phases alone. The line changes only with squares and with $a b$ and $e c$, and these two products cancel between both sides of the focus.

The overlap of the two fields does not change along the beam. The share of the light that does not return into the fiber is $a^2 + b^2 + e^2 + c^2$ for small numbers.

A lens behind the cell that is displaced by $\delta$ along the beam moves the returning focus by $2 \delta$, which gives $c = \delta / z_R$. At a waist of 25 µm the Rayleigh length is only 2.0 mm. A displacement of 0.2 mm then loses 1% of the returning light, compared with 0.6 mm at 43 µm.

The library calculates the line as follows. An atom at the distance $r$ from the axis sees $\eta^2$ and the phase as small changes of its light shift and its coupling in time. The program [two_beams.py](../../rb5s6s/two_beams.py) solves the Bloch equations once for each of the few time profiles that occur, for all light shifts, couplings and speeds. The sum over all paths then takes some milliseconds. Figure 4.2 compares it with lines from the complex fields, path by path and without any expansion.

## A lens far out of place

In the middle between two foci that lie $2 c$ Rayleigh lengths apart, for any $c$, the product of the two fields is

$$ \frac{1}{1 + c^2} \exp\left( - \frac{2 (1 - i c)}{1 + c^2} \frac{r^2}{w_0^2} \right) . $$

Light shift and coupling are lower by the factor $1 + c^2$. The beams are wider there, so an atom stays longer and one expects a narrower line. But the atom also flies through a phase that changes with $r^2$, which broadens the line. For a weak drive the transit width depends only on $|1 - i c|^2 / (1 + c^2) = 1$, and the two effects cancel exactly. The line is that of two equal beams with less light.

This holds for Gaussian beams alone. The directions in a beam that an aperture has cut end at a sharp limit. For two such beams with the same focus the amplitude of a pair of photons falls almost linearly with its transverse momentum. If the foci lie apart, it becomes nearly constant up to the limit, and the line becomes broader. For the beam of 2025 a lens 9 mm out of place leaves half of the light and adds 0.6 MHz to the width. Two axes that lie 1.2 waists apart do nearly the same. [Chapter 16](../16_data_2025/README.md) uses this to exclude both, for a focus with the calculated waist.

## The tilt in numbers

An atom with the speed $v_x$ in the plane of the tilt sees the two photons shifted by a total of $\epsilon v_x / \lambda$, for a tilt by the small angle $\epsilon$. For a thermal gas this is a Gaussian distribution. Its full width at half maximum is

$$ \frac{\epsilon}{\lambda} 2 \sqrt{\ln 2} v_p . $$

At 130 °C and 993 nm it is 0.47 MHz for 1 mrad.

## The beam of a fiber

The light that leaves a single-mode fiber is close to a Gaussian beam, but not equal to it. Written in Laguerre-Gaussian modes it contains the Gaussian beam and mainly the mode with two dark rings, $L_2(2 r^2 / w^2) = 1 - 4 r^2 / w^2 + 2 r^4 / w^4$. For a fiber with a step in its index the amplitude of this mode is 8, 6 and 4% of the Gaussian one for $V$ = 2.0, 2.2 and 2.4. Higher modes follow with 3% and less. For $V$ = 2.2 the beam is 17% darker at its radius than the Gaussian beam of the same power, and twice as much power lies beyond one and a half radii.

The mode belongs to both beams, so its effect on the line is linear and not a square. It turns with $4 G$ along the beam and changes its sign, so that a long detected length averages a part of it. A model of the line should contain the real profile, from the data of the fiber or from a camera.

## Twelve numbers for real beams

The fits of chapters [13](../13_total_error/README.md) and [17](../17_new_campaign/README.md) describe the beams with twelve numbers. The sizes are those of a careful laboratory.

The returning beam has seven of them. Its distance, angle, width and place of the focus and two numbers for an oval shape are given by the light that does not return into the fiber. It is 1% for each. The angle between the polarizations is 3°. Both beams have an oval focus, with 5% in width and 0.2 Rayleigh lengths between its two parts. A halo that is twice as wide as the beam holds 1% of the power, and the ring mode is known to 1% of the amplitude. The focus lies 0.5 mm away from the middle of the detected length.

## The mean over the length

At the distance $z$ from the focus, light shift and coupling fall by the factor $g = 1 + (z/z_R)^2$. The area of the beam grows by the same factor. For a weak drive the signal of a slice goes as $1/g$ and its mean shift as $1/g$. The mean of the line over the length $\pm L$ is therefore

$$ \frac{2}{3} S_0 \frac{\int_0^L g^{-2} dz}{\int_0^L g^{-1} dz} = \frac{2}{3} S_0 \frac{1}{2} \left[ 1 + \frac{\zeta}{(1 + \zeta^2) \arctan\zeta} \right] , \qquad \zeta = \frac{L}{z_R} . $$

For 43 µm and 3.4 mm the last factor is 0.91.
