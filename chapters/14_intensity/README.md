# 14. The atoms measure the intensity

The two-photon coupling is calculated, so the saturation of the line measures the intensity at the place of the atoms. The modulator improves this measurement, because its depth changes the drive while the light shift stays. One hour with a waist of 25 µm, shared between two powers and three depths, gives the intensity to <!--v:power and depth, 25, intensity-->0.28%<!--/v--> and the polarizability to <!--v:power and depth, 25, polarizability-->0.49%<!--/v-->. In simulated experiments with 10% less light than assumed the fit finds <!--v:found intensity-->0.8999<!--/v--> ± <!--v:scatter of the intensity-->0.0031<!--/v--> of the assumed intensity.

This chapter adds two series to that of the power: the modulation depth at constant power, and the total power at constant drive. The other quantities that the experiment can calibrate follow in chapter 15.

<p align="center">
  <img src="images/intensity.png" width="100%" alt="Three series of settings in the plane of coupling and light shift, errors after one hour for five series, and intensity found in simulated experiments">
</p>

**Fig. 14.1. Series of power and modulation depth.** *(a) Coupling and light shift of the central copy of the line in three series. Small dots: the other copies in the depth series. (b) Statistical error of the polarizability (bars) and of the intensity (black lines) after one hour, for a waist of 43 µm (light) and 25 µm (dark). All quantities of chapter 9 are fitted. (c) Intensity found in simulated experiments with 0.9 of the assumed light.*

## Power and modulation depth

The power changes light shift and coupling together. In the plane of Fig. 14.1a a power series is a straight line through the origin. The modulator of chapter 6 leaves this line. If the modulation depth changes at constant power, all copies keep the light shift of the total power, and their couplings nearly follow the Bessel functions $J_k(2\beta)$. If power and depth rise together, the coupling of the central copy can be kept constant while its light shift grows.

A tight focus helps most, since from 43 to 25 µm the light shift and the coupling grow three times. An hour with five powers then gives the polarizability to <!--v:power, 25, polarizability-->0.49%<!--/v--> in place of <!--v:power, 43, polarizability-->1.1%<!--/v-->. A single modulated spectrum also contains a series, because its copies have different drives at the same light shift. The saturation gives the intensity, and the light shift at this intensity gives the polarizability. One setting for an hour reaches <!--v:one spectrum, 25, polarizability-->1.3%<!--/v-->. The best plan combines powers and depths. Without a power meter it still gives the polarizability to <!--v:no meter, polarizability-->0.6%<!--/v--> and the intensity to <!--v:no meter, intensity-->0.31%<!--/v-->.

These errors contain only the noise. At 43 µm the powers alone are even the best. The modulator is more useful for the calibration of the axis and of the collisions ([chapter 15](../15_self_calibration/README.md)).

A weaker returning beam raises the light shift at the same coupling, and more power helps until the vapor amplifies its own infrared light. The [appendix](APPENDIX.md) shows both.

## Saturation and transit

The saturation gives the intensity with the calculated two-photon matrix element, which comes from published dipole elements with an error of 0.2%. The transit gives the intensity in a second way. Its width gives the waist, and the waist gives the intensity if the power at the atoms is known. A power known to 1% gives the polarizability to <!--v:transit, polarizability-->1.2%<!--/v--> without the matrix element.

Saturation and transit together test each other. With a power known to 1% the experiment measures the matrix element to <!--v:transit, matrix element-->1.1%<!--/v-->.

A real modulator does not follow the Bessel functions exactly ([chapter 6](../06_modulator/README.md)). The coupling of every copy is therefore a parameter of its own. The profile of the beam and the faults of the recording enter as in chapter 13.

## Earlier work

Garreau et al. (1990, [doi](https://doi.org/10.1051/jphys:0199000510200227500)) fitted the power of the light to every line of the transitions 2S-nD of hydrogen, to correct the light shift. Stalnaker et al. (2006, [doi](https://doi.org/10.1103/PhysRevA.73.043416)) knew the power and found light shift and strength of an ytterbium line from its shape and saturation. This chapter adds the modulator and one fit for both quantities.

## How to repeat

```bash
python chapters/14_intensity/run.py                # figures and numbers, half a minute
python chapters/14_intensity/checks.py             # checks
python chapters/14_intensity/run.py choices        # errors against power, waist and returning beam, a minute
python chapters/14_intensity/run.py experiments    # simulated experiments, five minutes on five processors
```
