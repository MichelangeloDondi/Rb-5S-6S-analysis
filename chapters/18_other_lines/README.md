# 18. Testing the model on other transitions

The method applies to every line whose light shift is comparable with its width. The ratio of light shift and two-photon Rabi frequency lies between <!--v:smallest ratio-->0.8<!--/v--> and <!--v:largest ratio-->2.3<!--/v--> for four lines of rubidium and hydrogen, so an intensity that causes a measurable light shift also causes measurable saturation.

This chapter tests the model on lines that other groups measured or calculated. Measured spectra of cold rubidium near a nanofiber agree better with the calculated sign of the light shift of 5S-6S than with the opposite one. Three measured spectra of one ytterbium line, with light shifts up to 16 times its natural width, yield the published polarizability in a joint fit of their shapes. For positronium the calculated line agrees with a published simulation within <!--v:positronium, line-->0.5%<!--/v--> of its height. In <!--v:scans-->2609<!--/v--> measured scans of hydrogen three odd moments of each line are sufficient to measure a known asymmetry of one thousandth of the height.

## Rubidium near a nanofiber: sign of the light shift

Two calculations of the light shift of 5S-6S yield nearly the same magnitude and [opposite signs](../../docs/METHODS.md#sign-of-the-light-shift). V. Gokhroo, F. Le Kien and S. Nic Chormaic [measured](https://doi.org/10.1088/1361-6455/ac6bd4) this line at OIST on cold atoms around a nanofiber with a diameter of 400 nm. A power of several milliwatts in the nanofiber shifts the atoms near its surface by tens of megahertz, so these spectra depend on the sign.

<p align="center">
  <img src="images/nanofiber.png" width="100%" alt="Four measured spectra of rubidium near a nanofiber with joint fits for both signs of the light shift, and the sum of the squared residuals against the light shift">
</p>

**Fig. 18.1. Spectra of rubidium atoms near a nanofiber.** *(a to d) Measured spectra (points) for four powers at the output of the nanofiber, and joint fits with the light shift calculated here (blue) and with that of Orson et al. (dashed). The detuning is zero for free atoms. (e) Sum Q of the squared residuals of the joint fit against the light shift. Solid line: power at the nanofiber at most 1.8 times that at the output. Dashed: up to six times. The gray bars are those of the published figure. Q uses smaller uncertainties, estimated from the scatter of neighboring points ([appendix](APPENDIX.md#rubidium-near-a-nanofiber)).*

At low power the line has a tail at negative detuning (Fig. 18.1a), as expected from the van der Waals interaction with the silica surface, which is stronger for 6S than for 5S. At high power the line is broadened on both sides and has two maxima (Fig. 18.1d). The calculation contains the [guided field](../../rb5s6s/nanofiber.py) with its light shift and Rabi frequency, and the van der Waals interaction, for atoms at rest. One joint fit of the four spectra adjusts the power at the nanofiber, one height, one background and a dip near zero detuning. The dip describes the atoms that the light expels. The authors attribute the two maxima to this loss of atoms. The fits are compared by the sum $Q$ of the squared residuals, weighted with assumed uncertainties. The model is incomplete, so $Q$ provides no statistical significance.

<p align="center">
  <img src="images/distance.png" width="55%" alt="Shift of the transition against the distance of the atom from the nanofiber, without light, for 0.2 and 2.4 mW, and for 2.4 mW with the light shift of Orson et al.">
</p>

**Fig. 18.2. Shift of the atoms near the nanofiber.** *Calculated sum of the light shift and the van der Waals shift against the distance from the glass, averaged over the angle and the standing wave, for the lowest and the highest power at the output of the nanofiber.*

At 0.2 mW the van der Waals interaction determines the shift, and atoms close to the glass shift to negative detuning (Fig. 18.2). At 2.4 mW the calculated light shift exceeds it beyond about 60 nm, so the atoms shift in both directions. The light shift of Orson et al. does not describe the data for any of the three polarizations or for any power up to six times that at the output. It would shift all atoms to negative detuning. $Q$ is <!--v:nanofiber, opposite-->1644<!--/v--> for 143 points, compared with <!--v:nanofiber, ours-->472<!--/v--> for the light shift calculated here.

These spectra do not determine the magnitude of the light shift. The power at the nanofiber is not published. If it is at most 1.8 times that at the output, as the losses of an earlier nanofiber of the group suggest, $Q$ is <!--v:nanofiber, none-->940<!--/v--> without a light shift. With six times the power it is <!--v:nanofiber, none, free power-->505<!--/v-->, nearly as low as with the calculated light shift. The two maxima alone are no evidence either, because the authors also observed them with one photon at 795 nm, where this light shift is absent ([appendix](APPENDIX.md#rubidium-near-a-nanofiber)). The spectra therefore provide a consistency check of the calculated sign.

## Ytterbium: polarizability from a measured line

<p align="center">
  <img src="images/published_lines.png" width="100%" alt="Three measured spectra of an ytterbium line with the joint fit and its residuals, light shift against the square of the light field, and the measured line of positronium with two calculations">
</p>

**Fig. 18.3. Published lines of ytterbium and positronium.** *(a to c) Three spectra of one ytterbium line (points) and one joint fit (lines), with the amplitude of the light field and the static field. Below: residuals in percent of the height. (d) Light shift of the three spectra from their shape, against the square of the light field from the measured power (full circles) and from the saturation (open circles). Line and gray area: published polarizability with its uncertainty. (e) Measured line of positronium (gray), the calculation of this repository (blue) and that of the authors (open circles).*

J. E. Stalnaker et al. [measured](https://doi.org/10.1103/PhysRevA.73.043416) a line of ytterbium at 408 nm in an atomic beam that crosses the standing wave of a cavity. A static electric field enables the one-photon transition. The light shift reaches 8 MHz, while the natural width is 0.48 MHz, so the line is split and strongly asymmetric (Fig. 18.3a to c).

The Bloch equations of [chapter 3](../03_strong_drive/README.md) are solved along the trajectories of the atoms through the standing wave. One joint fit describes three of their spectra. The polarizability, the transition strength and the distribution of the transverse velocities are shared parameters. The positions of the spectra are free, so the light shift follows from the shape alone. The polarizability is <!--v:ytterbium-->−0.31 ± 0.02<!--/v--> Hz/(V/cm)². The authors obtained −0.312 ± 0.034 from all their spectra. Both values are derived from the same recordings, so the agreement tests the model and the analysis.

The measured power is not required. The saturation determines the light field if the transition strength is known from [another experiment](https://doi.org/10.1103/PhysRevA.59.3513). The polarizability is then <!--v:ytterbium, without the power-->−0.27 ± 0.03<!--/v--> Hz/(V/cm)². This result applies the [joint fit](../12_joint_fit/README.md) of this repository to a measured line of another atom.

## Positronium: comparison with a published simulation

The positronium group of ETH Zurich [measured](https://doi.org/10.1103/gq2l-9rh8) the 1S-2S line with two photons of 486 nm and published its [spectrum and its simulation](https://doi.org/10.5281/zenodo.18035337). The atoms cross a beam with a waist of 310 µm in several nanoseconds, and a third photon ionizes some of them.

For atoms of a single velocity the probabilities of this program agree with the published ones within <!--v:positronium, excited-->0.3%<!--/v--> for the excitation and <!--v:positronium, ionized-->0.01%<!--/v--> for the ionization. The line of the complete experiment agrees within <!--v:positronium, line-->0.5%<!--/v--> of its height (Fig. 18.3e). No parameter is adjusted in these comparisons.

The measured line has 1124 counts. The calculated line describes it as well as the simulation of the authors and yields the same position, <!--v:positronium, position-->−54.8 ± 3.0 MHz<!--/v--> compared with −54.9 ± 2.4 MHz. The statistics of this spectrum do not allow a more stringent test of the model ([appendix](APPENDIX.md#ytterbium-and-positronium)).

## Hydrogen 2S-6P: asymmetry due to the light force

<p align="center">
  <img src="images/measured_lines.png" width="100%" alt="A measured line of hydrogen with the calculated odd part, magnitude of the asymmetry against the power for two lines, and ratio of measured to calculated magnitude from seven sets of statistics">
</p>

**Fig. 18.4. Measured lines of hydrogen.** *(a) One of 32 lines of a scan with its symmetric profile. Below: odd part caused by the light force, calculated by the authors. (b) Magnitude of the odd part against the power. Lines: calculation. (c) Ratio of measured to calculated magnitude, from all samples and from small sets of odd moments of every line.*

The hydrogen group of the Max Planck Institute of Quantum Optics measured the 2S-6P line and published the [scans](https://doi.org/10.5281/zenodo.15874385) of its analysis. A standing light wave deflects the atoms slightly, which makes the line asymmetric. The authors calculated this light force and [showed](https://arxiv.org/abs/2602.14980) that it agrees with the positions of the lines and with the asymmetry of their fit residuals. The present analysis determines the magnitude of the asymmetry with an uncertainty, and it examines how many moments are sufficient. The positions are free parameters ([appendix](APPENDIX.md)).

The asymmetry is <!--v:light force-->1.03 ± 0.16<!--/v--> times the calculated one and increases with the power as expected. Three odd moments of every line (Fig. 18.4c) yield <!--v:light force, three moments-->1.04 ± 0.17<!--/v-->. With random signs of the scans none of 20,000 draws reaches this value. Simulated scans yield <!--v:light force, simulated scans-->0.96 ± 0.08<!--/v-->.

The interference of the two upper levels causes another asymmetry, for which the authors also show good agreement. The present analysis yields <!--v:interference-->0.72 ± 0.15<!--/v--> of its calculated magnitude. This value is less certain, since <!--v:interference, wrong angle-->0.27 ± 0.09<!--/v--> of the asymmetry also remains at the angle where it should vanish.

## Hydrogen 1S-2S: joint fit of calculated lines

Gustafson and Robicheaux calculated the 1S-2S line of trapped antihydrogen for eight settings and [published the data](../../data/published/README.md). The joint fit uses all lines simultaneously, with a free height and center for each. It deviates from the published parameters by <!--v:hydrogen, alpha-->−0.9%<!--/v--> for the light shift at a given intensity, by <!--v:hydrogen, gain-->+0.5%<!--/v--> for the intensity and by <!--v:hydrogen, waist-->−0.0%<!--/v--> for the waist.

The line-center analysis with a known intensity yields only <!--v:usual, 10 mK-->0.92<!--/v--> of the light shift at 10 mK and <!--v:usual, 50 mK-->0.95<!--/v--> at 50 mK.

<p align="center">
  <img src="images/other_lines.png" width="100%" alt="Published lines of hydrogen with the joint fit, ratio of light shift to Rabi frequency for four lines, light shift against transit rate for six experiments, and uncertainties of three magic wavelengths">
</p>

**Fig. 18.5. Applicability to other lines and experiments.** *(a) Calculated 1S-2S lines at 10 mK (circles) and joint fit (lines). (b) Ratio of light shift to Rabi frequency for two equal beams. (c) Light shift against the transit rate b, which determines the transit-time broadening, for six settings. The cell with 25 µm is a proposal. On the dashed line the asymmetry vanishes. (d) Uncertainties of three magic wavelengths: calculated, and forecast for one hour with the method of chapter 14.*

## Applicability to other transitions

The ratio of light shift to Rabi frequency is a property of the transition, $|\Delta\alpha| / 2 T$ for two equal beams (Fig. 18.5b). A value near one is favorable for the method. A clock at 778 nm operates at low intensity, where the line shape does not resolve the shift, but a calibration at higher intensity could measure it. In cold atoms the transit is slow. The line then reflects the distribution of the light shifts, and its asymmetry has the opposite sign.

A second laser in the same focus determines the light shift at other wavelengths. Near 1204, 1288 and 1340 nm the light shift vanishes. If it is known as precisely as that at 993 nm, the uncertainties of these magic wavelengths are <!--v:measured, 1204 nm-->0.4 nm<!--/v-->, <!--v:measured, 1288 nm-->0.008 nm<!--/v--> and <!--v:measured, 1340 nm-->0.007 nm<!--/v-->.

## Reproducing the results

```bash
python chapters/18_other_lines/run.py             # figures and numbers, half a minute
python chapters/18_other_lines/checks.py          # checks
python chapters/18_other_lines/run.py hydrogen    # joint fit of the calculated lines, two minutes on five processors
python chapters/18_other_lines/nanofiber.py       # rubidium near a nanofiber, half a minute, requires the source of the paper
python chapters/18_other_lines/positronium.py     # positronium, half a minute
python chapters/18_other_lines/ytterbium.py       # ytterbium, ten minutes on eight processors, requires the source of the paper
python chapters/18_other_lines/measured.py        # measured lines, two minutes, requires the published data (62 MB)
```
