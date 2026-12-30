# 11. Generalized moments of the line shape

Four generalized moments and the center of each line determine the polarizability almost as precisely as the thousand samples of a sweep. For 500 sweeps the uncertainty of the polarizability is <!--v:polarizability, four-->3.6%<!--/v-->, compared with <!--v:polarizability, every sample-->3.5%<!--/v--> for a fit to every sample. No measured intensity is required.

This chapter compares moments of integer, fractional and negative orders with cosines and other functions, in different windows. Many complete families of such statistics also reveal a missing term of the model. They are calculated with the package [twinfit](https://github.com/MichelangeloDondi/twinfit). Chapter 12 describes the statistical treatment of the joint fit.

<p align="center">
  <img src="images/shape.png" width="100%" alt="Standardized moments for three windows, uncertainty of the polarizability against the number of moments, uncertainty from fourteen families of statistics, and their bias under four perturbations">
</p>

**Fig. 11.1. Moments of the line shape.** *(a) Moments of the line in a window around its maximum, for three half widths, standardized with the second moment. Line: constant signal. (b) Uncertainty of the polarizability from the center and a small set of moments of each line, with all other parameters free. Cross: the four moments of the text. Dashed: every sample. (c) Uncertainty from the line shape alone for complete families of statistics, relative to a fit to every sample. (d) Bias of the same estimates under four perturbations, relative to their uncertainty.*

## Integration window

A moment is the signal-weighted mean of a function of the distance from the center. The wings of the line decrease as $1/\nu^2$, so the second moment diverges with increasing window width. In a small window the signal is constant. The moment of any real order $x$, standardized with the second one, then becomes $3^{x/2}/(x+1)$ and is independent of the line (Fig. 11.1a). In a large window the wings dominate, and a moment of order $x > 1$ increases as the window width to the power $x - 1$. The information on the line lies between the two limits.

## Selecting four moments

The selection includes powers of integer, fractional and negative order in four windows, exponentials, the logarithm, and the cosine and sine. The center and two moments already determine the polarizability to <!--v:polarizability, two-->4.4%<!--/v--> and the intensity to <!--v:intensity, two-->3.1%<!--/v--> (Fig. 11.1b). More than four moments provide no further improvement.

A simple choice is close to the best set of the search, with one window of 12 MHz on each side and the weights

$$ \cos(2 \pi t \nu) \quad \text{for } t = 0.05, 0.1, 0.2 \text{ µs}, \qquad \sin(2 \pi t \nu) \quad \text{for } t = 0.1 \text{ µs}. $$

The cosines mainly probe the modulus of the Fourier transform at three times, and the sine its phase. The center and the sine respond to the light shift, and the cosines to the waist and the saturation (Fig. 11.2). They determine the intensity to <!--v:intensity, four-->2.3%<!--/v-->, compared with <!--v:intensity, every sample-->2.1%<!--/v--> from every sample.

<p align="center">
  <img src="images/five_numbers.png" width="100%" alt="Four weight functions and the line, change of the five statistics with the power, and table of the parameters that change each of them">
</p>

**Fig. 11.2. Center and four moments of each line.** *(a) The four weight functions and the line (gray). (b) Change of the center and the moments with the power, relative to their uncertainty from 100 sweeps. (c) The same change for an increase of one parameter by 10%, at 225 mW.*

The same four moments stay within <!--v:four, elsewhere-->10%<!--/v--> of the fit for other waists, powers and temperatures, and also without a stable laser frequency. With a random walk of the laser frequency during the sweep both uncertainties increase, to <!--v:laser wanders, four-->4.5%<!--/v--> and <!--v:laser wanders, every sample-->4.4%<!--/v-->. The orders 2, 3 and 4 perform nearly as well if they are evaluated in two windows ([appendix](APPENDIX.md#performance-under-other-conditions)).

## Sign of the light shift

Two calculations of the light shift [disagree](../../docs/METHODS.md#sign-of-the-light-shift) about its sign, and lines measured near a nanofiber [agree better](../18_other_lines/README.md) with the sign used here. The line shape in a vapor cell also depends on the sign. The sine moment of a single sweep at 225 mW has the correct sign in <!--v:right sign, sine-->96%<!--/v--> of 400 simulated sweeps. A fit identifies the sign in <!--v:right sign, one sweep-->99%<!--/v--> of the cases, and in <!--v:right sign, laser wanders-->89%<!--/v--> with the random walk of the laser frequency of [chapter 8](../08_recording/README.md). The sweep must be linear and its direction known ([appendix](APPENDIX.md)).

## Detecting missing model terms

Complete families of statistics also describe the line shape, with uncertainties between 1.1 and 8.7 times that of a fit to every sample (Fig. 11.1c). Windows along the signal require <!--v:numbers, windows of the signal-->22<!--/v--> values for each line.

A fit without the atoms of low axial velocity (chapter 7) has a bias of <!--v:shift by the slow atoms-->5<!--/v--> times its uncertainty. At a false-alarm rate of 5% the $\chi^2$ test detects this omission with a probability of only <!--v:chance of the fit, slow atoms-->20%<!--/v-->. Of the <!--v:families-->13<!--/v--> families <!--v:families that report-->9<!--/v--> detect it with a probability of at least <!--v:chance of the families, slow atoms-->84%<!--/v-->. The small perturbations of Fig. 11.1d are detected with a probability of at most <!--v:largest chance, small faults-->13%<!--/v--> and have to be measured.

Several families can be weighted such that their biases cancel. The uncertainty is then <!--v:free of detector loses 0.3%-->1.2<!--/v--> times that of the fit for the detector compression, and <!--v:free of all four-->5.5<!--/v--> times for all four perturbations.

## Reproducing the results

```bash
python chapters/11_shape/run.py             # figures and numbers, seconds
python chapters/11_shape/checks.py          # checks
python chapters/11_shape/run.py few         # small sets of moments, sign, loss functions, two minutes on four processors
python chapters/11_shape/run.py families    # families of moments with twinfit, five minutes
```
