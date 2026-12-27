# 11. The shape

A few moments describe the shape of a line well enough to find the polarizability. Four moments of each line and its center replace the thousand samples of a sweep. With 500 sweeps they give the polarizability with an error of <!--v:polarizability, four-->3.6%<!--/v-->, compared with <!--v:polarizability, every sample-->3.5%<!--/v--> for a fit to every sample. No measured intensity is needed.

This chapter compares moments of whole, fractional and negative orders with cosines and other functions, in different windows. Many of them also reveal a term that the model lacks. The large families are calculated with the package [twinfit](https://github.com/MichelangeloDondi/twinfit). The statistics of the joint fit follow in chapter 12.

<p align="center">
  <img src="images/shape.png" width="100%" alt="Standardized moments for three windows, error of the polarizability against the number of moments, error from fourteen families of numbers, and their bias under four faults">
</p>

**Fig. 11.1. Moments that describe a shape.** *(a) Moments of the line in a window around its top, for three half widths, standardized with the second moment. Line: a constant signal. (b) Error of the polarizability from the center and a few moments of each line, with everything else free. Cross: the four of the text. Dashed: every sample. (c) Error from the shape alone for whole families of numbers, over that of a fit to every sample. (d) Bias of the same estimates under four faults, over their own error.*

## A moment needs a window

A moment is the mean of a function of the distance from the center, weighted with the signal. The wings of the line fall as $1/\nu^2$, so the second moment grows without limit as the window opens. In a small window the signal is constant. The moment of any real order $x$, standardized with the second one, then becomes $3^{x/2}/(x+1)$ and does not depend on the line. In a large window the wings dominate, and a moment of order $x > 1$ grows as the window to the power $x - 1$. The information lies between the two limits.

## Four moments

The program tries powers of whole, fractional and negative order in four windows. It also tries exponentials, the logarithm and the cosine and sine. Two moments beside the center already give the polarizability to <!--v:polarizability, two-->4.4%<!--/v--> and the intensity to <!--v:intensity, two-->3.1%<!--/v--> (Fig. 11.1b). More than four bring no further gain.

One simple choice comes close to the best, with one window of 12 MHz on each side and the weights

$$ \cos(2 \pi t \nu) \quad \text{for } t = 0.05, 0.1, 0.2 \text{ µs}, \qquad \sin(2 \pi t \nu) \quad \text{for } t = 0.1 \text{ µs}. $$

The cosines follow mainly the modulus of the Fourier transform at three times, and the sine its phase. The center and the sine answer to the light shift, and the cosines to the waist and the saturation (Fig. 11.2). They give the intensity to <!--v:intensity, four-->2.3%<!--/v-->, against <!--v:intensity, every sample-->2.1%<!--/v--> from every sample.

<p align="center">
  <img src="images/five_numbers.png" width="100%" alt="Four weights over the line, change of five numbers with the power, and table of what changes each number">
</p>

**Fig. 11.2. Center and four moments of each line.** *(a) The four weights over the line (gray). (b) Change of the center and the moments with the power, over their error from 100 sweeps. (c) The same change if one quantity grows by 10%, at 225 mW.*

The same four stay within <!--v:four, elsewhere-->10%<!--/v--> of the fit for other waists, powers and temperatures, and also without a stable laser. If the laser wanders within a sweep, both errors grow, to <!--v:laser wanders, four-->4.5%<!--/v--> and <!--v:laser wanders, every sample-->4.4%<!--/v-->. The orders 2, 3 and 4 do nearly as well if they are taken in two windows ([appendix](APPENDIX.md#other-experiments)).

## Sign of the light shift

Two calculations of the light shift [disagree](../../docs/METHODS.md#sign-of-the-light-shift) about its sign, and lines measured near a nanofiber [agree better](../18_other_lines/README.md) with the one used here. In a vapor cell the shape shows the sign as well. The sine of a single sweep at 225 mW has the right sign in <!--v:right sign, sine-->96%<!--/v--> of 400 simulated sweeps, and a fit names it in <!--v:right sign, one sweep-->99%<!--/v-->, or in <!--v:right sign, laser wanders-->89%<!--/v--> with the wandering laser of [chapter 8](../08_recording/README.md). The sweep must be straight and its direction known ([appendix](APPENDIX.md)).

## Test for missing terms

Whole families describe the shape as well (Fig. 11.1c). Windows along the signal need <!--v:numbers, windows of the signal-->22<!--/v--> values for each line.

A fit without the slow atoms of chapter 7 is wrong by <!--v:shift by the slow atoms-->5<!--/v--> of its error bars. With 5% of false alarms $\chi^2$ reports this with a chance of only <!--v:chance of the fit, slow atoms-->20%<!--/v-->. Of the <!--v:families-->13<!--/v--> families <!--v:families that report-->9<!--/v--> report it with a chance of at least <!--v:chance of the families, slow atoms-->84%<!--/v-->. The small faults of Fig. 11.1d show with a chance of at most <!--v:largest chance, small faults-->13%<!--/v--> and must be measured.

Several families can be weighted so that their biases cancel. The error is then <!--v:free of detector loses 0.3%-->1.2<!--/v--> times that of the fit for the detector, and <!--v:free of all four-->5.5<!--/v--> times for all four faults.

## How to repeat

```bash
python chapters/11_shape/run.py             # figures and numbers, seconds
python chapters/11_shape/checks.py          # checks
python chapters/11_shape/run.py few         # sets of few moments, sign, loss functions: two minutes on four processors
python chapters/11_shape/run.py families    # the families with twinfit, five minutes
```
