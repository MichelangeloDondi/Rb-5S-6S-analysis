# Appendix of chapter 1

## The line without decay

The spectrum of one atom is the squared Fourier transform of the intensity on its path,

$$ \left| \int u(t) e^{-2 \pi i \nu t} dt \right|^2 = \frac{\pi w_0^2}{2 v^2} \exp\left( - \frac{4 r^2}{w_0^2} \right) \exp\left( - \frac{\pi^2 w_0^2 \nu^2}{v^2} \right) . $$

The number of atoms that cross the beam per unit of time at the distance $r$ with the speed $v$ is proportional to $v^2 \exp(-v^2/v_p^2)$. One factor $v$ comes from the distribution of the speed in the plane across the beam, the other from the flux. The sum over the speeds is

$$ \int_0^\infty \exp\left( - \frac{v^2}{v_p^2} - \frac{\pi^2 w_0^2 \nu^2}{v^2} \right) dv = \frac{\sqrt{\pi}}{2} v_p \exp\left( - \frac{2 \pi w_0 |\nu|}{v_p} \right) . $$

This is the shape exp(−|ν|/b) with $b = v_p / 2 \pi w_0$. The sum over $r$ changes only the height.

## The line with decay

For a weak drive the excitation of one atom is

$$ P(\nu) \propto \int \int u(t) u(t') e^{-\pi \Gamma |t - t'|} e^{-2 \pi i \nu (t - t')} dt dt' . $$

The decay depends only on the difference of the two times and is the same for all atoms. In the Fourier transform of the line it is a factor $\exp(-\pi \Gamma |t|)$. The transform of exp(−|ν|/b) is proportional to $1/(1 + (2 \pi b t)^2)$. The product is the formula of the page.

## The area of the line

Let $\Omega$ be the two-photon Rabi frequency at the center of the focus and $w_0$ the waist. The program gives the line in units of $n L v_p w_0$, for $n$ atoms per volume and the length $L$ of the beam. The integral of $P(\nu)$ over the detuning follows from the theorem of Parseval, and the sums over $r$ and $v$ are elementary. With all frequencies in MHz the area is

$$ \int L(\nu) d\nu = \frac{\pi^2 \Omega^2}{8 b} . $$

The decay does not change it.
