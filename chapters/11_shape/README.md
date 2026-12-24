# 11. The shape

**Question.** Which numbers describe the shape of a line well enough to find the polarizability, and which of them are robust?

**Answer.** Four numbers for each line are enough, if they are chosen well. Together with the center they replace the thousand samples of a sweep. The polarizability then comes with an error of <!--v:polarizability, four-->3.6%<!--/v--> from 500 sweeps, against <!--v:polarizability, every sample-->3.4%<!--/v--> for a fit to every sample. No measured intensity is needed. Many families of numbers reveal a term that the model lacks.

**Adds.** Case (b) of the three analyses: generalized moments, windows, and transformations of the signal, with the package [twinfit](https://github.com/MichelangeloDondi/twinfit).

**Leaves out.** The statistics of the joint fit (chapter 12).

<p align="center">
  <img src="images/shape.png" width="100%" alt="Standardized moments for three windows, error of the polarizability against the number of moments, error from fourteen families of numbers, and their bias under four faults">
</p>

**Fig. 11.1. Numbers that describe a shape.** *(a) Moments of the line in a window around its top, for three half widths, standardized with the second moment. Line: a constant signal. (b) Error of the polarizability from the center and a few moments of each line, with everything else free. Cross: the four of the text. Dashed: every sample. (c) Error from the shape alone for whole families of numbers, over that of a fit to every sample. (d) Bias of the same estimates under four faults, over their own error.*

## A moment needs a window

A moment is the mean of a function of the distance from the center, weighted with the signal. The wings of the line fall as $1/\nu^2$, so the second moment grows without limit as the window opens. Two limits are simple.

- **Small window.** The signal is constant inside it. The moment of any real order $x$, standardized with the second one, becomes $3^{x/2}/(x+1)$. It says nothing about the line.
- **Large window.** The wings decide. A moment of order $x > 1$ grows as the window to the power $x - 1$.

## Four numbers

The program tries whole, fractional and negative orders, exponentials, the logarithm, cosines and sines in four windows. Two moments beside the center already give the polarizability to <!--v:polarizability, two-->4.3%<!--/v--> and the intensity to <!--v:intensity, two-->2.7%<!--/v--> (Fig. 11.1b). From four on, nothing is gained.

One simple choice comes close to the best, with one window of 12 MHz on each side and the weights

$$ \cos(2 \pi t \nu) \quad \text{for } t = 0.05, 0.1, 0.2 \text{ µs}, \qquad \sin(2 \pi t \nu) \quad \text{for } t = 0.1 \text{ µs}. $$

The cosines follow mainly the modulus of the Fourier transform at three times, and the sine its phase. The center and the sine answer to the light shift, and the cosines to the waist and the saturation (Fig. 11.2). They give the intensity to <!--v:intensity, four-->2.4%<!--/v-->, against <!--v:intensity, every sample-->2.4%<!--/v--> from every sample.

<p align="center">
  <img src="images/five_numbers.png" width="100%" alt="Four weights over the line, change of five numbers with the power, and table of what changes each number">
</p>

**Fig. 11.2. Five numbers for each line.** *(a) The four weights over the line (gray). (b) Change of the five numbers with the power, over their error from 100 sweeps. (c) The same change if one quantity grows by 10%, at 225 mW.*

The same four stay within <!--v:four, elsewhere-->11%<!--/v--> of the fit for other waists, powers, temperatures and widths, and without a stable laser. If the laser wanders within a sweep, both errors grow, to <!--v:laser wanders, four-->4.6%<!--/v--> and <!--v:laser wanders, every sample-->4.5%<!--/v-->. The orders 2, 3 and 4 do nearly as well in two windows, not in one ([appendix](APPENDIX.md#other-experiments)).

**One sweep shows the sign.** Two calculations of the light shift [disagree](../../docs/METHODS.md#sign-of-the-light-shift) about its sign. The sine of a single sweep at 225 mW has the right sign in <!--v:right sign, sine-->96%<!--/v--> of 400 simulated sweeps, and a fit names it in <!--v:right sign, one sweep-->99%<!--/v-->, or in <!--v:right sign, laser wanders-->88%<!--/v--> with the wandering laser of [chapter 8](../08_recording/README.md). The sweep must be straight and its direction known ([appendix](APPENDIX.md)).

## An alarm for missing terms

Whole families describe the shape as well (Fig. 11.1c). Windows along the signal need <!--v:numbers, windows of the signal-->22<!--/v--> numbers for each line.

A fit without the slow atoms of chapter 7 is wrong by <!--v:shift by the slow atoms-->6<!--/v--> of its error bars. With 5% of false alarms $\chi^2$ reports this with a chance of only <!--v:chance of the fit, slow atoms-->22%<!--/v-->. Of the <!--v:families-->13<!--/v--> families <!--v:families that report-->11<!--/v--> report it with a chance of at least <!--v:chance of the families, slow atoms-->81%<!--/v-->. The small faults of Fig. 11.1d show with a chance of at most <!--v:largest chance, small faults-->10%<!--/v--> and must be measured.

Several families can be weighted so that their biases cancel. The error is then <!--v:free of detector loses 0.3%-->1.2<!--/v--> times that of the fit for the detector, and <!--v:free of all four-->5.8<!--/v--> times for all four faults.

## How to repeat

```bash
python chapters/11_shape/run.py             # figures and numbers, seconds
python chapters/11_shape/checks.py          # checks
python chapters/11_shape/run.py few         # sets of few moments, sign, costs: two minutes on four processors
python chapters/11_shape/run.py families    # the families with twinfit, five minutes
```
