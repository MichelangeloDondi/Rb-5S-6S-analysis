# Appendix of chapter 11

## The families

Figure 11.1c compares fourteen ways to read the shape. Each family takes a set of numbers from every line, with the weights that the noise of the numbers requires.

- every sample: the fit of chapter 12 without the centers
- windows of the frequency: the signal summed in intervals of the detuning, for both sides of the line together and for their difference
- windows of the signal: the signal summed over the samples whose height lies between two levels, for each side of the line
- crossings: the detunings at which each side of the line crosses nine levels of the height
- cosines and sines, exponentials and powers: the means of these functions of the detuning, for the orders 0 to 8 and for fractional orders
- Hermite functions: the means of the Hermite polynomials of order 3 to 8 times a Gaussian
- transformed signals: the moments of order 0 to 8 of the integral, the derivative, the square or the logarithm of the signal
- ratios: the moments of the distance from the center of the orders 0.5 to 4, over the one of order 0

## Two limits of the window

Take a window of the half width $W$ around the center of the line and the mean of $|\nu|^x$ in it, for any real order $x > -1$.

For a small window the signal is constant inside it. Then $\langle |\nu|^x \rangle = W^x / (x + 1)$, and the moment over the root of the second one is

$$ \frac{\langle |\nu|^x \rangle}{\langle \nu^2 \rangle^{x/2}} = \frac{3^{x/2}}{x + 1} . $$

For a large window the wings $C / \nu^2$ decide. The integral of $|\nu|^x C / \nu^2$ grows as $W^{x-1}$ for $x > 1$, while the integral of the signal is constant. A moment of order $x$ therefore grows as $W^{x-1}$, and the second moment as $W$ (Fig. A11.1a). Only orders below one have a limit without a window.

## Which window for the asymmetry

The third central moment is the usual measure of an asymmetry. With the mean $\mu$ and the variance $\sigma^2$ in the window, a change of the sample at $\nu$ changes it by an amount proportional to

$$ (\nu - \mu)^3 - 3 \sigma^2 (\nu - \mu) - \mu_3 . $$

A wide window adds the noise of the wings with a large weight. A narrow one cuts off the asymmetry. The best half width is about 7 MHz (Fig. A11.1b). Even there one sweep at 225 mW gives the third moment only to about 60%. The sine of the page has bounded weights and a much smaller error.

<p align="center">
  <img src="images/noise_and_window.png" width="100%" alt="Second moment against the window, relative error of the third moment of one sweep against the window for three powers, and bias of even moments by the noise against the window">
</p>

**Fig. A11.1. Noise and window.** *(a) Second moment against the half width of the window. Dashed: constant signal. Dotted: slope of a growth in proportion to the window, as for a Lorentzian. (b) Error of the third central moment of one sweep over its value. (c) Mean change of standardized even moments by the noise, over their error, for one sweep at 25 mW (solid) and at 225 mW (dashed). At the dips the change goes through zero.*

## The noise moves a moment

A standardized moment is a ratio, and the mean of a ratio is not the ratio of the means. With the integrals $m_a = \sum_i w_{a,i} V_i$ and the standardized moment $M(m_0, m_2, m_x)$ the noise moves the mean of $M$ by

$$ \delta M = \frac{1}{2} \sum_{a,b} \frac{\partial^2 M}{\partial m_a \partial m_b} \sum_i w_{a,i} w_{b,i} \sigma_i^2 . $$

In windows up to 12 MHz this is less than a tenth of the error of one sweep (Fig. A11.1c). It does not become smaller if the moments of many sweeps are averaged, but the error does. After a hundred sweeps both are equal in the worst case. The sweeps are therefore averaged before the moments are calculated. The [checks](checks.py) compare the formula with 1000 simulated sweeps.

## From a sweep to its moments

The function `read` of [`moments.py`](../../rb5s6s/moments.py) needs no fit of a line shape. It takes away a straight line through both wings, between 17 and 23 MHz from the center. The center is the point about which the first moment in a window of 12 MHz vanishes. The windows have soft edges of 0.5 MHz. For another line these numbers scale with its width, which is 5.3 MHz here. Every moment is divided by the integral of the signal over its window. The numbers then depend neither on the height nor on the background nor on the place of the line.

The function also returns the change of every number by every sample. The noise of the samples gives the covariance of the numbers, and the model gives their dependence on the shared parameters. The parameters then follow from a least-squares fit of the numbers. The sets of Fig. 11.1b come from a search that adds and exchanges members one by one. Sets of two are tried completely.

## Other experiments

The sets were chosen for one experiment. Figure A11.2 shows the errors of the same moments for fifteen changes of this experiment. The four of the page stay within 10% of the fit for the polarizability and within 18% for the intensity. The best four whole orders, in windows of 3 and 12 MHz, stay within 13% and 26% as long as the laser is stable. The orders 2 to 5 in one window of 7 MHz have an error that is 40% to 120% larger, and without a stable laser they contain nearly no information. Two of the experiments, with 130 °C and with twice the power, lie above the limit of the infrared gain (chapter 5) and serve only this comparison. Without a stable laser the center is lost. The four then give the polarizability to 6.4%, where the shape of every sample gives 6.0%. If the laser wanders during a sweep as in 2025 ([chapter 8](../08_recording/README.md)), the errors of every analysis grow. All samples then give the polarizability to 4.4% and the intensity to 3.0%, and the four stay within 5% of that. The error bars of an analysis that ignores the wander are a quarter too small.

<p align="center">
  <img src="images/elsewhere.png" width="100%" alt="Error of polarizability and intensity from three sets of four moments over that of a fit to every sample, for sixteen experiments">
</p>

**Fig. A11.2. The same moments in other experiments.** *Error of (a) the polarizability and (b) the intensity from the center and four moments, over that of a fit to every sample. Blue: the four of the page. Green: orders 2 and 4 in 12 MHz, and orders 2 and 3 in 3 MHz. Orange: orders 2 to 5 in 7 MHz.*

One window for all moments gives the largest errors. The noise of the wings enters the third moment with a high power, so this moment requires a small window. The second and the fourth require a large one, since collisions, laser noise and saturation differ in the wings.

## Ratios

Some ratios of moments do not depend on the light shift, and others measure it. Figure A11.3a shows with which power each of them grows with the light shift, in a window of 7 MHz. All odd moments grow together, so their ratios stay the same, for example $\mu_5 / \mu_3$. A change of such a ratio has another cause than the light shift. The combinations $\mu_1^3 / \mu_3$ and $\mu_3^2 / \mu_2^3$ follow its square.

<p align="center">
  <img src="images/uses.png" width="100%" alt="Exponents of nine ratios in the light shift, share of single sweeps with the right sign against the power, and errors for five loss functions of the residuals">
</p>

**Fig. A11.3. Ratios, sign and loss functions.** *(a) Relative change of ratios of moments over that of the light shift. (b) Share of single sweeps that show the right sign of the light shift. Blue: chi squared of a fit with both signs, from 400 sweeps (points) and expected (line). Orange: the sine moment alone. Dashed: with an unknown bend of the sweep. Violet: counted, for a laser that wanders during the sweep as in 2025. (c) Error of the polarizability from the shape for five loss functions of the residuals, over that of the fit with squares.*

## The sign from one sweep

The size of the light shift follows from the calculation, and its two published signs give two models. Both are fitted to the same sweep, with free center and height, background and widths. The better fit gives the sign. If the two values of $\chi^2$ without noise differ by $X^2$, the right sign is expected in the share $\Phi(X/2)$ of the sweeps, with the normal distribution $\Phi$. Counted and expected shares agree (Fig. A11.3b).

A bend of the sweep makes an asymmetry of its own. If the fit has to find the bend as well, one sweep at 225 mW is right in 86% of the cases. The laser of 2025 wandered while the sweep crossed the line, and every sweep leaned to one side by chance. This lowers the share to 89%. Ten faster sweeps in the same time avoid it. If the direction of the sweep is unknown, the sign cannot be found.

## Other loss functions

A fit adds the squares of the residuals. Other loss functions, called chi functions here, give less weight to large ones. Five functions were tried on the five lines of the reference experiment (Fig. A11.3c).

For normal noise the square gives the smallest error, and the functions of Huber and of a Student distribution give one that is 2 to 3% larger. If one sample of a hundred carries a glitch of ten times the noise, the error with the square grows by 40% and theirs by 2%. None of the functions helps against a missing term. Without the slow atoms of chapter 7 all five are wrong by the same five error bars.

These functions therefore protect a fit from bad samples, while the families of the page show that a term of the model is missing.
