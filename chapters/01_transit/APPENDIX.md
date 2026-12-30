# Appendix 1. Derivation of the transit line shape

## Line shape without decay

The spectrum of one atom is the squared Fourier transform of the intensity along its trajectory,

$$ \left| \int u(t) e^{-2 \pi i \nu t} dt \right|^2 = \frac{\pi w_0^2}{2 v^2} \exp\left( - \frac{4 r^2}{w_0^2} \right) \exp\left( - \frac{\pi^2 w_0^2 \nu^2}{v^2} \right) . $$

The number of atoms that cross the beam per unit of time at the distance $r$ with the speed $v$ is proportional to $v^2 \exp(-v^2/v_p^2)$. One factor $v$ originates from the speed distribution in the plane perpendicular to the beam, the other from the flux. The integral over the speeds is

$$ \int_0^\infty \exp\left( - \frac{v^2}{v_p^2} - \frac{\pi^2 w_0^2 \nu^2}{v^2} \right) dv = \frac{\sqrt{\pi}}{2} v_p \exp\left( - \frac{2 \pi w_0 |\nu|}{v_p} \right) . $$

This is the shape exp(−|ν|/b) with $b = v_p / 2 \pi w_0$. The integral over $r$ changes only the height.

## Line shape with decay

In the weak-field limit the excitation of one atom is

$$ P(\nu) \propto \int \int u(t) u(t') e^{-\pi \Gamma |t - t'|} e^{-2 \pi i \nu (t - t')} dt dt' . $$

The decay depends only on the difference of the two times and is the same for all atoms. It multiplies the Fourier transform of the line by the factor $\exp(-\pi \Gamma |t|)$. The transform of exp(−|ν|/b) is proportional to $1/(1 + (2 \pi b t)^2)$. The product of the two factors is the expression given in the chapter.

## Area of the line

Let $\Omega$ be the two-photon Rabi frequency at the center of the focus and $w_0$ the waist. The program calculates the line in units of $n L v_p w_0$, for $n$ atoms per unit volume and the length $L$ of the beam. The integral of $P(\nu)$ over the detuning follows from Parseval's theorem, and the integrals over $r$ and $v$ are elementary. With all frequencies in MHz the area is

$$ \int L(\nu) d\nu = \frac{\pi^2 \Omega^2}{8 b} . $$

The decay does not change the area.
