# Appendix of chapter 14

<p align="center">
  <img src="images/choices.png" width="100%" alt="Error of the polarizability after one hour against the highest power for four waists, against the power of the returning beam, against the error of the known power, and against the temperature of the vapor">
</p>

**Fig. A14.1. Choices of the experiment.** *Error of the polarizability after one hour with five powers. (a) Joint fit against the highest power, for four waists, by the noise alone. At the open points the vapor amplifies its infrared light. Gray: limit of the usual analysis at 43 µm by its intensity and detected length. (b) Joint fit (blue) and shape alone (orange) against the power of the returning beam, for 43 µm (open) and 25 µm (full). The forward power rises so that the coupling stays. (c) Waist of 25 µm, against the error of the known power. Orange: waist by the transit. Blue: saturation and transit. Gray, dashed: waist measured by a camera to 1%. (d) Waist of 43 µm, against the temperature of the vapor. Blue: with the imperfections of chapter 13. Green: with a detector that is calibrated to 0.05%. Dotted: noise alone.*

## Power and waist

The joint fit improves with the light shift and the coupling, so it needs a high power and a small waist (Fig. A14.1a). With a perfect apparatus at 43 µm and 110 °C its error is smaller than that of the usual analysis above 110 mW in an average laboratory, and above 140 mW in a very good one. At 60 µm it needs 165 and 210 mW. The faults of [chapter 13](../13_total_error/README.md) raise its error at 225 mW from 1.1 to 3.3%.

Two effects set the limit. The vapor amplifies the infrared light of the decay from 6S to 5P if too many atoms are in 6S. The program does not contain this, and the open points lie above its limit ([chapter 5](../05_collisions_laser/APPENDIX.md)). A small waist also makes the detected length long compared with the focus.

## The temperature

A hotter vapor gives more signal, but the light that it traps grows with the density. From 90 to 130 °C the total error falls only from 3.6 to 3.0% (Fig. A14.1d). With a calibrated detector it hardly changes between 90 and 110 °C. The simulated experiments of the chapters 8 to 16 have 110 °C, where the infrared gain is still small for a waist of 25 µm. The campaign of [chapter 17](../17_new_campaign/README.md) has 95 °C.

## A weak returning beam

The light shift follows the power of both beams, $1 + \rho$, and the coupling follows the product of their amplitudes, $2 \sqrt{\rho}$. With $\rho$ the power of the returning beam over that of the forward beam

$$ \frac{S_0}{\Omega_0} = \frac{|\Delta\alpha|}{2 T} \frac{1 + \rho}{2 \sqrt{\rho}} . $$

For equal beams the ratio is 0.80. At $\rho = 0.05$ it is 1.88. The shape then holds more of the light shift for the same signal, and the error of the polarizability falls by a quarter at 43 µm and by a half for the shape at 25 µm (Fig. A14.1b). This requires more than four times the forward power.

The program takes the slow atoms of chapter 7 as for two equal beams. This hardly changes the forecast, but a real fit would need their table for unequal beams.

A second use is a test. If $\rho$ changes at the same coupling, all broadenings stay and only the light shift moves. The change of the line then belongs to the light shift alone. The Doppler background grows with the mismatch of the two beams, since pairs of photons from one beam do not cancel the motion of the atoms.

## Where to read the power

The best place for the meter is between the cell and the mirror. The forward beam has then passed the exit window, with the transmission $t$, and the returning beam passes it again. With the reading $P$ and the reflectance $R$ of the mirror, the powers at the atoms are

$$ P_1 = \frac{P}{t} , \qquad P_2 = R t P . $$

The coupling follows $\sqrt{P_1 P_2} = \sqrt{R} P$, so the loss of the window drops out. The light shift follows $P_1 + P_2$, which changes only with the square of the loss. A window that takes 3% of the light moves it by less than 0.1%. In 2025 the power was read at this place. With the meter in front of the cell, two such windows would lower both quantities by 6%.

## The two rulers

The line contains two products: the intensity times the two-photon matrix element, and the intensity times the polarizability. A ruler for the intensity must come from somewhere else.

The transit rate is the speed over the waist. The temperature of the atoms gives the speed, and the line gives the rate to about 0.1% in an hour. An error of 2 K, as assumed here, adds 0.5% to the intensity. The waist follows, and the intensity is $2P / (\pi w^2)$ for each beam. The power at the atoms is then the only quantity that comes from a meter (Fig. A14.1c). A camera must measure the waist in another plane, or without the cell, and its error counts twice.
