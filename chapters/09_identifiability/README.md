# 9. Identifiability of the parameters

A single spectrum separates the parameters of the model only weakly, because many of them change the line in similar ways. A power series separates the polarizability from the intensity, although both enter the light shift only as a product. The separation requires the calculated two-photon matrix element, whose uncertainty propagates fully into the result, and a laser frequency that is stable to 0.1 MHz from sweep to sweep. For known ratios of the powers, 500 sweeps then determine the polarizability with a statistical uncertainty of <!--v:alpha, five-->3.7%<!--/v--> and the intensity at the atoms with <!--v:gain, five-->2.8%<!--/v-->.

This chapter shows which experimental settings have to be varied to determine each parameter. Instrumental imperfections follow in chapter 13.

<p align="center">
  <img src="images/identifiability.png" width="100%" alt="Magnitude of five terms of the line against power, temperature and waist, and uncertainties of seven parameters for six designs of an experiment">
</p>

**Fig. 9.1. Separation of the model parameters.** *(a, b, c) Magnitude of the terms of the line against the power, the temperature and the waist, relative to 225 mW, 130 °C and 43 µm. Saturation and radiation trapping are represented by the loss of height that they cause. In (a) the transit coincides with the collisions. (d) Statistical uncertainty of each parameter from 500 sweeps at 110 °C in a simultaneous fit of all parameters, for six experimental designs. The last two add settings to the five powers in the same total time. The collisions and the foreign gas cannot be separated at a single temperature.*

## Degeneracy of the parameters

A fit can separate two parameters only if they change the signal in different ways. All Lorentzian widths add up to one width, so collisions, foreign gas and fast laser noise are exactly degenerate for a line at a single temperature (Fig. 9.1d). Other parameters are nearly degenerate. The light shift displaces the line, and so does an error of the laser frequency. The two differ only in the asymmetry, which is 0.5% of the height at 43 µm and 2.5% at 25 µm ([chapter 17](../17_new_campaign/APPENDIX.md)). Light shift and saturation also broaden the line in similar ways. Power and waist enter light shift and Rabi frequency only as $P / w_0^2$.

The Fisher matrix quantifies the information in the sweeps. Its elements are sums over all samples of the products of two derivatives of the signal, divided by the variance of the noise. Its inverse is the covariance matrix of a fit in which every parameter is free. The uncertainty of a parameter that is exactly degenerate with another one is infinite.

## Scaling with power, temperature and waist

The terms of the line scale differently with the settings (Fig. 9.1a to c), and a series of one setting separates two terms that scale differently with it. The light shift is proportional to the power $P$ and the saturation to $P^2$, whereas all other widths are constant. The power series is therefore the most informative one. The collisional width is proportional to the vapor density, which increases with the temperature. Radiation trapping increases with the density and also with the power.

The transit-time broadening scales as $1/w_0$ and the light shift as $1/w_0^2$. The saturation scales as $1/w_0^3$. This exponent is smaller than that of the squared intensity, $1/w_0^4$, because an atom requires more time to cross a wider beam and is depleted more strongly.

## Separation of polarizability and intensity

The light shift is proportional to the product of polarizability and intensity. The saturation depends on the intensity alone, since the two-photon matrix element is [calculated](../03_strong_drive/README.md). A power series contains both dependences.

A single power leaves an uncertainty of <!--v:alpha, one-->32%<!--/v--> for the polarizability, and five powers reduce it to <!--v:alpha, five-->3.7%<!--/v--> (Fig. 9.1d). Without a stable laser frequency the polarizability follows from the asymmetry alone, with <!--v:alpha, lost-->13%<!--/v-->. For unknown ratios of the powers the uncertainty is <!--v:alpha, unknown-->6.5%<!--/v-->. Additional temperatures determine the collisional width and have little effect on the other parameters. A second waist of 30 µm determines the first one to <!--v:waist, waists-->0.5%<!--/v--> and provides the largest improvement after the power series, to <!--v:alpha, waists-->2.4%<!--/v-->.

These uncertainties are purely statistical. Chapter 13 adds the instrumental imperfections.

## Reproducing the results

```bash
python chapters/09_identifiability/run.py      # figure and tables, ten seconds
python chapters/09_identifiability/checks.py   # checks
```
