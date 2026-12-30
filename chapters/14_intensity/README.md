# 14. Measuring the intensity with the atoms

The two-photon matrix element is calculated, so the saturation of the line determines the intensity at the position of the atoms. The modulator improves this measurement, because its modulation depth changes the Rabi frequency at constant light shift. One hour with a waist of 25 µm, divided between two powers and three modulation depths, determines the intensity to <!--v:power and depth, 25, intensity-->0.28%<!--/v--> and the polarizability to <!--v:power and depth, 25, polarizability-->0.49%<!--/v-->. In simulated experiments with 10% less light than assumed the fit yields <!--v:found intensity-->0.8999<!--/v--> ± <!--v:scatter of the intensity-->0.0031<!--/v--> of the assumed intensity.

This chapter adds two series to the power series: the modulation depth at constant power, and the total power at constant Rabi frequency. Chapter 15 treats the other quantities that the experiment can calibrate.

<p align="center">
  <img src="images/intensity.png" width="100%" alt="Three series of settings in the plane of Rabi frequency and light shift, uncertainties after one hour for five series, and intensity recovered in simulated experiments">
</p>

**Fig. 14.1. Series of power and modulation depth.** *(a) Rabi frequency and light shift of the central replica of the line in three series. Small dots: the other replicas in the series of the modulation depth. (b) Statistical uncertainty of the polarizability (bars) and of the intensity (black lines) after one hour, for a waist of 43 µm (light) and 25 µm (dark). All parameters of chapter 9 are fitted. (c) Intensity recovered in simulated experiments with 0.9 of the assumed intensity.*

## Varying power and modulation depth

The power changes light shift and Rabi frequency together. In the plane of Fig. 14.1a a power series is a straight line through the origin. The modulator of chapter 6 provides access to other points of this plane. If the modulation depth changes at constant power, all replicas keep the light shift of the total power, and their Rabi frequencies approximately follow the Bessel functions $J_k(2\beta)$. If power and modulation depth increase together, the Rabi frequency of the central replica can be kept constant while its light shift increases.

A tight focus provides the largest improvement, since the light shift and the Rabi frequency triple between 43 and 25 µm. One hour with five powers then determines the polarizability to <!--v:power, 25, polarizability-->0.49%<!--/v-->, compared with <!--v:power, 43, polarizability-->1.1%<!--/v-->. A single modulated spectrum also contains a series, because its replicas have different Rabi frequencies at the same light shift. The saturation yields the intensity, and the light shift at this intensity yields the polarizability. One hour with a single setting reaches <!--v:one spectrum, 25, polarizability-->1.3%<!--/v-->. The most precise schedule combines powers and modulation depths. Without a power meter it still determines the polarizability to <!--v:no meter, polarizability-->0.6%<!--/v--> and the intensity to <!--v:no meter, intensity-->0.31%<!--/v-->.

These uncertainties are purely statistical. At 43 µm the power series alone is even the most precise one. The modulator is more useful for the calibration of the frequency axis and of the collisions ([chapter 15](../15_self_calibration/README.md)).

A weaker retroreflected beam increases the light shift at the same Rabi frequency, and a higher power improves the precision until the vapor amplifies its own infrared fluorescence. The [appendix](APPENDIX.md) shows both dependences.

## Intensity from saturation and transit time

The saturation yields the intensity (Fig. 14.1c) through the calculated two-photon matrix element, which follows from published dipole matrix elements with an uncertainty of 0.2%. The transit time provides a second determination of the intensity. The transit width yields the waist, and the waist yields the intensity if the power at the atoms is known. A power known to 1% determines the polarizability to <!--v:transit, polarizability-->1.2%<!--/v--> without the matrix element.

Saturation and transit time provide a mutual consistency test. With a power known to 1% the experiment measures the matrix element to <!--v:transit, matrix element-->1.1%<!--/v-->.

A real modulator does not follow the Bessel functions exactly ([chapter 6](../06_modulator/README.md)). The Rabi frequency of every replica is therefore an independent parameter. The beam profile and the imperfections of the recording enter as in chapter 13.

## Previous work

Garreau et al. (1990, [doi](https://doi.org/10.1051/jphys:0199000510200227500)) fitted the light power to every line of the transitions 2S-nD of hydrogen to correct the light shift. Stalnaker et al. (2006, [doi](https://doi.org/10.1103/PhysRevA.73.043416)) measured the power and derived light shift and strength of an ytterbium line from its shape and saturation. This chapter adds the modulator and a joint fit of both quantities.

## Reproducing the results

```bash
python chapters/14_intensity/run.py                # figures and numbers, half a minute
python chapters/14_intensity/checks.py             # checks
python chapters/14_intensity/run.py choices        # uncertainty against power, waist and beam power ratio, one minute
python chapters/14_intensity/run.py experiments    # simulated experiments, five minutes on five processors
```
