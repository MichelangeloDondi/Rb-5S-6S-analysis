# Appendix 14. Choice of the experimental parameters

<p align="center">
  <img src="images/choices.png" width="100%" alt="Uncertainty of the polarizability after one hour against the highest power for four waists, against the power of the retroreflected beam, against the uncertainty of the power, and against the temperature of the vapor">
</p>

**Fig. A14.1. Dependence of the uncertainty on the experimental parameters.** *Uncertainty of the polarizability after one hour with five powers. (a) Statistical uncertainty of the joint fit against the highest power, for four waists. At the open points the vapor amplifies its infrared fluorescence. Gray: limit of the line-center analysis at 43 µm by its intensity and detected length. (b) Joint fit (blue) and line shape alone (orange) against the power of the retroreflected beam, for 43 µm (open) and 25 µm (full). The forward power increases such that the Rabi frequency is constant. (c) Waist of 25 µm, against the uncertainty of the power. Orange: waist from the transit time. Blue: saturation and transit time. Gray, dashed: waist measured with a camera to 1%. (d) Waist of 43 µm, against the temperature of the vapor. Blue: with the imperfections of chapter 13. Green: with a detector calibrated to 0.05%. Dotted: statistical uncertainty.*

## Power and waist

The joint fit improves with the light shift and the Rabi frequency, so it requires a high power and a small waist (Fig. A14.1a). Without imperfections, at 43 µm and 110 °C, its uncertainty is smaller than that of the line-center analysis above 110 mW for a typical intensity calibration, and above 140 mW for a precise one. At 60 µm the corresponding powers are 165 and 210 mW. The imperfections of [chapter 13](../13_total_error/README.md) increase its uncertainty at 225 mW from 1.1 to 3.3%.

Two effects set the limit. The vapor amplifies the infrared fluorescence of the decay from 6S to 5P if the population of 6S is too high. The program does not contain this amplification, and the open points exceed its limit ([chapter 5](../05_collisions_laser/APPENDIX.md)). A small waist also makes the detected length long compared with the Rayleigh length.

## Vapor temperature

A hotter vapor increases the signal, but radiation trapping increases with the density as well. From 90 to 130 °C the total uncertainty decreases only from 3.6 to 3.0% (Fig. A14.1d). With a calibrated detector it is nearly constant between 90 and 110 °C. The simulated experiments of the chapters 8 to 16 have 110 °C, where the infrared gain is still small for a waist of 25 µm. The campaign of [chapter 17](../17_new_campaign/README.md) has 95 °C.

## Power ratio of the two beams

The light shift is proportional to the total power of both beams, $1 + \rho$, and the Rabi frequency to the product of their field amplitudes, $2 \sqrt{\rho}$. With $\rho$ the ratio of the retroreflected to the forward power

$$ \frac{S_0}{\Omega_0} = \frac{|\Delta\alpha|}{2 T} \frac{1 + \rho}{2 \sqrt{\rho}} . $$

For equal beams the ratio is 0.80. At $\rho = 0.05$ it is 1.88. The line shape then contains a larger light shift for the same signal, and the uncertainty of the polarizability decreases by one quarter at 43 µm and by one half for the line shape at 25 µm (Fig. A14.1b). This requires more than four times the forward power.

The program treats the atoms of low axial velocity (chapter 7) as for two equal beams. The influence on the forecast is small, but a fit to measured data would require the table for unequal beams.

The power ratio also provides a test. If $\rho$ changes at constant Rabi frequency, all broadening mechanisms are unchanged and only the light shift varies. The change of the line then originates from the light shift alone. The Doppler background increases with the mismatch of the two beams, since the Doppler shifts of two photons from one beam do not cancel.

## Measuring the power behind the cell

The most suitable position of the power meter is between the cell and the mirror. The forward beam has then passed the exit window, with the transmission $t$, and the retroreflected beam passes it again. With the reading $P$ and the reflectance $R$ of the mirror, the powers at the atoms are

$$ P_1 = \frac{P}{t} , \qquad P_2 = R t P . $$

The Rabi frequency is proportional to $\sqrt{P_1 P_2} = \sqrt{R} P$, so the loss of the window cancels. The light shift is proportional to $P_1 + P_2$, which depends on the loss only in second order. A window loss of 3% changes it by less than 0.1%. In 2025 the power was measured at this position. With the power meter in front of the cell, two such windows would reduce both quantities by 6%.

## Calibrating the absolute intensity

The line contains two products: the intensity times the two-photon matrix element, and the intensity times the polarizability. An absolute scale of the intensity therefore requires an additional quantity.

The transit rate is the ratio of speed and waist. The temperature of the atoms determines the speed, and the line determines the rate to about 0.1% in one hour. An uncertainty of 2 K, as assumed here, contributes 0.5% to the intensity. The waist follows, and the intensity is $2P / (\pi w^2)$ for each beam. The power at the atoms is then the only quantity that requires an external instrument (Fig. A14.1c). A camera must measure the waist in another plane, or without the cell, and its relative uncertainty enters twice.
