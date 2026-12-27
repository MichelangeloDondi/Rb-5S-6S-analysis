# 9. Identifiability

One spectrum hardly separates the quantities of the model, because many of them change the line in similar ways. A series of powers separates the polarizability from the intensity, although both enter the light shift only as a product. It needs the calculated two-photon coupling, whose error goes in full into the result, and a laser that is stable to 0.1 MHz from sweep to sweep. If the ratios of the powers are known, 500 sweeps then give the polarizability with a statistical error of <!--v:alpha, five-->3.7%<!--/v--> and the intensity at the atoms with <!--v:gain, five-->2.8%<!--/v-->.

This chapter shows which settings of the experiment must change so that each quantity can be found. Errors of the apparatus follow in chapter 13.

<p align="center">
  <img src="images/identifiability.png" width="100%" alt="Size of five terms of the line against power, temperature and waist, and errors of seven quantities for six designs of an experiment">
</p>

**Fig. 9.1. Separating the quantities.** *(a, b, c) Size of the terms of the line against the power, the temperature and the waist. The unit is the size at 225 mW, 130 °C and 43 µm. Saturation and trapped light stand for the height that the line loses. In (a) the transit coincides with the collisions. (d) Statistical error of each quantity from 500 sweeps at 110 °C when all are fitted together, for six designs. The last two add runs to the five powers in the same total time. The collisions and the foreign gas cannot be found at one temperature.*

## When two quantities cannot be separated

A fit can separate two quantities only if they change the signal in different ways. All Lorentzian widths add up to one, so collisions, foreign gas and fast laser noise are the same for a line at one temperature. Other quantities are nearly the same. The light shift moves the line, and so does an error of the laser frequency. The difference is the asymmetry, 0.5% of the height at 43 µm and 2.5% at 25 µm ([chapter 17](../17_new_campaign/APPENDIX.md)). Light shift and saturation also widen the line in similar ways. Power and waist enter light shift and coupling only as $P / w_0^2$.

The Fisher matrix measures the information in the sweeps. Its elements are sums over all samples of the products of two derivatives of the signal, divided by the variance of the noise. Its inverse is the covariance of a fit in which every quantity is free. A quantity that cannot be separated from another gets an infinite error.

## Series of settings

The terms of the line grow differently with the settings (Fig. 9.1a to c), and a series of one setting separates two terms that depend on it in different ways. The light shift grows with the power $P$ and the saturation with $P^2$, while all other widths stay. The series of the power is therefore the most useful one. The collisions follow the density of the vapor, which grows with the temperature. The trapped light also follows the density, and in addition it grows with the power.

The transit follows $1/w_0$ and the light shift $1/w_0^2$. The saturation follows $1/w_0^3$ in place of $1/w_0^4$, since an atom needs longer to cross a wide beam and loses more.

## How the intensity is found

The light shift is proportional to the product of polarizability and intensity. The saturation depends on the intensity alone, since the two-photon coupling is [calculated](../03_strong_drive/README.md). A series of powers contains both.

One power alone leaves an error of <!--v:alpha, one-->32%<!--/v--> for the polarizability, and five powers bring it to <!--v:alpha, five-->3.7%<!--/v--> (Fig. 9.1d). Without a stable laser the polarizability comes from the asymmetry alone, with <!--v:alpha, lost-->13%<!--/v-->. If the ratios of the powers are not known, the error is <!--v:alpha, unknown-->6.5%<!--/v-->. Other temperatures determine the collisions and change little else. A second waist of 30 µm fixes the first one to <!--v:waist, waists-->0.5%<!--/v--> and brings the largest gain after the power series, to <!--v:alpha, waists-->2.4%<!--/v-->.

These errors come from the noise only. Chapter 13 adds the errors of the apparatus.

## How to repeat

```bash
python chapters/09_identifiability/run.py      # figure and tables, ten seconds
python chapters/09_identifiability/checks.py   # checks
```
