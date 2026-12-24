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

## The tilt of the returning beam

If the returning beam is tilted by the small angle $\epsilon$, an atom with the speed $v_x$ in the plane of the tilt sees the two photons shifted by a total of $\epsilon v_x / \lambda$. For a thermal gas this is a Gaussian distribution. Its full width at half maximum is

$$ \frac{\epsilon}{\lambda} 2 \sqrt{\ln 2} v_p . $$

At 130 °C and 993 nm it is 0.47 MHz for 1 mrad.

## The mean over the length

At the distance $z$ from the focus, light shift and coupling fall by the factor $g = 1 + (z/z_R)^2$. The area of the beam grows by the same factor. For a weak drive the signal of a slice goes as $1/g$ and its mean shift as $1/g$. The mean of the line over the length $\pm L$ is therefore

$$ \frac{2}{3} S_0 \frac{\int_0^L g^{-2} dz}{\int_0^L g^{-1} dz} = \frac{2}{3} S_0 \frac{1}{2} \left[ 1 + \frac{\zeta}{(1 + \zeta^2) \arctan\zeta} \right] , \qquad \zeta = \frac{L}{z_R} . $$

For 43 µm and 3.4 mm the last factor is 0.91.
