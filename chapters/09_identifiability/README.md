# 9. Identifiability

**Question.** Which quantities can a set of sweeps tell apart?

**Answer.** One spectrum separates almost nothing, because many quantities change the line in similar ways. A series of powers separates the polarizability from the intensity, although both enter the light shift only as a product. This needs two things from outside: the calculated two-photon coupling, whose error goes in full into the result, and a laser stable to 0.1 MHz from sweep to sweep. The ratios of the powers are then enough, and 500 sweeps give the polarizability with a statistical error of <!--v:alpha, five-->3.7%<!--/v--> and the intensity at the atoms with <!--v:gain, five-->4.3%<!--/v-->. Without the stable laser the first error is <!--v:alpha, lost-->13%<!--/v-->.

**Adds.** The step from the line to the experiment: which settings must change, so that each quantity can be found.

**Leaves out.** Errors of the apparatus that the fit does not know (chapter 13).

<p align="center">
  <img src="images/identifiability.png" width="100%" alt="Exponents of the terms of the line in the settings, and errors of seven quantities for six designs of an experiment">
</p>

**Fig. 9.1. What tells the quantities apart.** *(a) Exponent of every term of the line in the settings of the experiment. The last column is the power of the returning beam. The asymmetry stands for the third moment $4 S_0 b^2 / 9$ of [chapter 2](../02_light_shift/README.md). (b) Statistical error of each quantity from 500 sweeps at 110 °C when all are fitted together, for six designs. The last two add runs to the five powers in the same total time. A dash stands for a quantity that the design cannot find.*

## When two quantities cannot be separated

A fit finds two quantities only if they change the signal in different ways. Three cases occur.

- **Exact.** All Lorentzian widths add up to one. Collisions, foreign gas and fast laser noise are the same for a line at one temperature.
- **Nearly exact.** The light shift moves the line, and so does an error of the laser frequency. What remains is the asymmetry, which is a few parts in a thousand of the height. Light shift and saturation also widen the line in similar ways.
- **By the setting.** Power and waist enter light shift and coupling only as $P / w_0^2$.

The Fisher matrix measures the information in the sweeps. Its elements are sums over all samples of the products of two derivatives of the signal, divided by the variance of the noise. Its inverse is the covariance of a fit in which every quantity is free. A quantity that cannot be separated from another gets an infinite error.

## The exponents show what helps

Each term of the line grows with its own power of every setting (Fig. 9.1a). No series of these settings separates two terms with the same row. Two rows that differ in one column are separated by a series of that setting.

- **Power.** The light shift grows with $P$, the saturation with $P^2$, and all other widths stay. This is the most useful series.
- **Temperature.** The collisions follow the density. So does the light that stays in the vapor, which grows with the power as well.
- **Waist.** Transit, light shift and saturation have the exponents −1, −2 and −4. The line then contains three rulers for the waist.

## How the intensity is found

The light shift needs the product of polarizability and intensity. The saturation needs the intensity alone, since the two-photon coupling is [calculated](../03_strong_drive/README.md). A series of powers contains both. The fit therefore uses the atoms as their own light meter.

One power alone leaves an error of <!--v:alpha, one-->39%<!--/v--> for the polarizability, and five powers bring it to <!--v:alpha, five-->3.7%<!--/v--> (Fig. 9.1b). The stable laser matters most. Without it the polarizability comes from the asymmetry alone, with <!--v:alpha, lost-->13%<!--/v-->. If the ratios of the powers are not known, the error is <!--v:alpha, unknown-->6.8%<!--/v-->. Other temperatures find the collisions and change little else. A second waist of 30 µm fixes the first one to <!--v:waist, waists-->0.4%<!--/v--> and brings the largest gain after the power series, to <!--v:alpha, waists-->2.5%<!--/v-->.

These errors come from the noise only. Chapter 13 adds what the apparatus does.

## How to repeat

```bash
python chapters/09_identifiability/run.py      # figure and tables, ten seconds
python chapters/09_identifiability/checks.py   # checks
```
