# Appendix 11. Windows, noise and families of moments

## Families of shape statistics

Figure 11.1c compares fourteen representations of the line shape. Each family derives a set of values from every line, weighted with the inverse covariance of their noise.

- every sample: the fit of chapter 12 without the centers
- windows of the frequency: the signal summed in intervals of the detuning, for the sum and for the difference of both sides of the line
- windows of the signal: the signal summed over the samples between two levels of the height, for each side of the line
- crossings: the detunings at which each side of the line crosses nine levels of the height
- cosines and sines, exponentials and powers: the means of these functions of the detuning, for the orders 0 to 8 and for fractional orders
- Hermite functions: the means of the Hermite polynomials of order 3 to 8 times a Gaussian
- transformed signals: the moments of order 0 to 8 of the integral, the derivative, the square or the logarithm of the signal
- ratios: the moments of the distance from the center of the orders 0.5 to 4, divided by the moment of order 0

## Limits of small and large windows

Consider a window of the half width $W$ around the center of the line and the mean of $|\nu|^x$ in it, for any real order $x > -1$.

In a small window the signal is constant. Then $\langle |\nu|^x \rangle = W^x / (x + 1)$, and the moment standardized with the second one is

$$ \frac{\langle |\nu|^x \rangle}{\langle \nu^2 \rangle^{x/2}} = \frac{3^{x/2}}{x + 1} . $$

In a large window the wings $C / \nu^2$ dominate. The integral of $|\nu|^x C / \nu^2$ increases as $W^{x-1}$ for $x > 1$, while the integral of the signal converges. A moment of order $x$ therefore increases as $W^{x-1}$, and the second moment as $W$ (Fig. A11.1a). Only orders below one converge without a window.

## Window for the third moment

The third central moment is the standard measure of an asymmetry. With the mean $\mu$ and the variance $\sigma^2$ in the window, a change of the sample at $\nu$ changes it by an amount proportional to

$$ (\nu - \mu)^3 - 3 \sigma^2 (\nu - \mu) - \mu_3 . $$

A wide window adds the noise of the wings with a large weight. A narrow window truncates the asymmetry. The optimal half width is about 7 MHz (Fig. A11.1b). Even there a single sweep at 225 mW determines the third moment only to about 60%. The sine moment of the chapter has bounded weights and a much smaller uncertainty.

<p align="center">
  <img src="images/noise_and_window.png" width="100%" alt="Second moment against the window, relative uncertainty of the third moment of one sweep against the window for three powers, and noise bias of even moments against the window">
</p>

**Fig. A11.1. Dependence of the moments on noise and window.** *(a) Second moment against the half width of the window. Dashed: constant signal. Dotted: increase in proportion to the window, as for a Lorentzian. (b) Relative uncertainty of the third central moment of one sweep. (c) Mean change of standardized even moments by the noise, relative to their uncertainty, for one sweep at 25 mW (solid) and at 225 mW (dashed). At the minima the change passes through zero.*

## Noise bias of standardized moments

A standardized moment is a ratio, and the mean of a ratio differs from the ratio of the means. With the integrals $m_a = \sum_i w_{a,i} V_i$ and the standardized moment $M(m_0, m_2, m_x)$ the noise changes the mean of $M$ by

$$ \delta M = \frac{1}{2} \sum_{a,b} \frac{\partial^2 M}{\partial m_a \partial m_b} \sum_i w_{a,i} w_{b,i} \sigma_i^2 . $$

In windows up to 12 MHz this bias is less than a tenth of the uncertainty of one sweep (Fig. A11.1c). Averaging the moments of many sweeps reduces the uncertainty and leaves the bias unchanged. After a hundred sweeps both are equal in the worst case. The sweeps are therefore averaged before the moments are calculated. The [checks](checks.py) compare the formula with 1000 simulated sweeps.

## Calculating the moments of a sweep

The function `read` of [`moments.py`](../../rb5s6s/moments.py) requires no fit of a line shape. It subtracts a linear baseline through both wings, between 17 and 23 MHz from the center. The center is the point about which the first moment in a window of 12 MHz vanishes. The windows have smooth edges of 0.5 MHz. For another line these values scale with the linewidth, which is 5.3 MHz here. Every moment is divided by the integral of the signal over its window. The moments are therefore independent of the height, the background and the position of the line.

The function also returns the derivative of every moment with respect to every sample. The noise of the samples determines the covariance of the moments, and the model determines their dependence on the shared parameters. A least-squares fit of the moments then yields the parameters. The sets of Fig. 11.1b result from a search that adds and exchanges members one by one. Sets of two members are searched exhaustively.

## Performance under other conditions

<p align="center">
  <img src="images/elsewhere.png" width="100%" alt="Uncertainty of polarizability and intensity from three sets of four moments relative to a fit to every sample, for sixteen experiments">
</p>

**Fig. A11.2. Performance of the moments in other experiments.** *Uncertainty of (a) the polarizability and (b) the intensity from the center and four moments, relative to a fit to every sample. Blue: the four moments of the chapter. Green: orders 2 and 4 in 12 MHz, and orders 2 and 3 in 3 MHz. Orange: orders 2 to 5 in 7 MHz.*

The sets were selected for one experiment. Figure A11.2 shows the uncertainties of the same moments for fifteen variations of this experiment. The four moments of the chapter stay within 10% of the fit for the polarizability and within 18% for the intensity. The best four integer orders, in windows of 3 and 12 MHz, stay within 13% and 26% if the laser frequency is stable. The orders 2 to 5 in one window of 7 MHz have an uncertainty that is 40% to 120% larger, and without a stable laser frequency they contain nearly no information.

Two of the variations, with 130 °C and with twice the power, exceed the limit of the infrared gain (chapter 5) and serve only this comparison. Without a stable laser frequency the line center contains no information. The four moments then determine the polarizability to 6.4%, compared with 6.0% for the line shape of every sample. With a random walk of the laser frequency as inferred for 2025 ([chapter 8](../08_recording/README.md)) the uncertainties of all analyses increase. All samples then determine the polarizability to 4.4% and the intensity to 3.0%, and the four moments stay within 5% of these values. An analysis that neglects the random walk underestimates its uncertainties by one quarter.

A single window for all moments yields the largest uncertainties. The third moment weights the noise of the wings with a high power of the detuning, so it requires a small window. The second and the fourth moment require a large one, since collisions, laser noise and saturation differ in the wings.

## Ratios of moments

<p align="center">
  <img src="images/uses.png" width="100%" alt="Exponents of nine ratios in the light shift, fraction of single sweeps with the correct sign against the power, and uncertainties for five loss functions of the residuals">
</p>

**Fig. A11.3. Ratios of moments, sign determination and loss functions.** *(a) Relative change of ratios of moments divided by that of the light shift. (b) Fraction of single sweeps that yield the correct sign of the light shift. Blue: χ² of a fit with both signs, from 400 sweeps (points) and expected (line). Orange: sine moment alone. Dashed: with an unknown curvature of the sweep. Violet: counted, with the random walk of the laser frequency inferred for 2025. (c) Uncertainty of the polarizability from the line shape for five loss functions of the residuals, relative to the least-squares fit.*

Some ratios of moments are independent of the light shift, and others measure it. Figure A11.3a shows the exponent with which each of them depends on the light shift, in a window of 7 MHz. All odd moments increase in the same proportion, so their ratios are constant, for example $\mu_5 / \mu_3$. A change of such a ratio has a cause other than the light shift. The combinations $\mu_1^3 / \mu_3$ and $\mu_3^2 / \mu_2^3$ are proportional to the square of the light shift.

## Determining the sign from a single sweep

The magnitude of the light shift follows from the calculation, and its two published signs define two models. Both are fitted to the same sweep, with free center, height, background and widths. The model with the smaller $\chi^2$ determines the sign. If the two values of $\chi^2$ without noise differ by $X^2$, the correct sign is expected in the fraction $\Phi(X/2)$ of the sweeps, with the normal distribution $\Phi$. Counted and expected fractions agree (Fig. A11.3b).

A curvature of the sweep also causes an asymmetry. If the curvature is a free parameter of the fit, a single sweep at 225 mW yields the correct sign in 86% of the cases. The spectra of 2025 indicate a random walk of the laser frequency while the sweep crossed the line, which gives every sweep an asymmetry of random sign. This effect reduces the fraction to 89%. Ten faster sweeps in the same time avoid it. If the direction of the sweep is unknown, the sign cannot be determined.

## Comparing loss functions

A least-squares fit minimizes the sum of the squared residuals. Other loss functions reduce the weight of large residuals. Five functions were compared on the five lines of the reference experiment (Fig. A11.3c).

For normally distributed noise the square yields the smallest uncertainty, and the functions of Huber and of a Student distribution yield one that is 2 to 3% larger. If one sample in a hundred contains an outlier of ten times the noise, the uncertainty increases by 40% for the square and by 2% for the other two. None of the functions compensates a missing model term. Without the atoms of low axial velocity (chapter 7) all five have the same bias of five times the uncertainty.

These functions therefore protect a fit against outliers, whereas the families of the chapter reveal a missing term of the model.
