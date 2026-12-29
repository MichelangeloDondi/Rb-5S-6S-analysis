# 18. Other lines and other atoms

The method applies to every line whose light shift becomes comparable with its width. The ratio of light shift and two-photon coupling lies between <!--v:smallest ratio-->0.8<!--/v--> and <!--v:largest ratio-->2.3<!--/v--> for four lines of rubidium and hydrogen, so light that is strong enough to show the shift also shows the saturation.

This chapter tests the model on lines that other groups measured or calculated. Measured lines of cold rubidium near a nanofiber agree better with the calculated sign of the light shift of 5S-6S than with the opposite one. Three measured spectra of one ytterbium line, with light shifts up to 16 times its natural width, give the published polarizability in one joint fit of their shapes. For positronium the calculated line agrees with a published simulation within <!--v:positronium, line-->0.5%<!--/v--> of its height. In <!--v:scans-->2609<!--/v--> measured scans of hydrogen three odd moments of each line are enough to measure a known asymmetry of one thousandth of the height.

## Rubidium near a nanofiber: the sign of the light shift

Two calculations of the light shift of 5S-6S give nearly the same size and [opposite signs](../../docs/METHODS.md#sign-of-the-light-shift). V. Gokhroo, F. Le Kien and S. Nic Chormaic [measured](https://doi.org/10.1088/1361-6455/ac6bd4) this line at OIST on cold atoms around a nanofiber with a diameter of 400 nm. A few milliwatts in the nanofiber shift the atoms near its surface by tens of megahertz, so these lines contain the sign.

<p align="center">
  <img src="images/nanofiber.png" width="100%" alt="Four measured lines of rubidium near a nanofiber with joint fits for both signs of the light shift, and the sum of the squared residuals against the light shift">
</p>

**Fig. 18.1. Rubidium atoms near a nanofiber.** *(a to d) Measured lines (points) for four powers at the output of the nanofiber, and joint fits with the light shift calculated here (blue) and with that of Orson et al. (dashed). The detuning is zero for free atoms. (e) Sum Q of the squared residuals of the joint fit against the light shift. Full line: power at the nanofiber at most 1.8 times that at the output. Dashed: up to six times. The gray bars are those of the published figure. Q uses smaller errors, taken from the scatter of neighboring points ([appendix](APPENDIX.md#rubidium-near-a-nanofiber)).*

At low power the line has a tail on the left, as expected from the glass, which attracts an atom in 6S more than one in 5S. At high power it is broad on both sides and has two peaks. The calculation contains the [guided light](../../rb5s6s/nanofiber.py) with its light shift and coupling, and the attraction of the glass, for atoms at rest. One joint fit of the four lines adjusts the power at the nanofiber, one height, one background and a dip near zero. The dip describes the atoms that the light pushes away, with which the authors explain the two peaks. The fits are compared by the sum $Q$ of the squared residuals over assumed errors. The model is not complete, so $Q$ gives no significance.

The light shift of Orson et al. fails for the three polarizations and for all powers up to six times that at the output. The light would then move all atoms to the left. $Q$ is <!--v:nanofiber, opposite-->1644<!--/v--> for 143 points, against <!--v:nanofiber, ours-->472<!--/v--> with the light shift calculated here.

These lines do not measure the light shift. The power at the nanofiber is not published. If it is at most 1.8 times that at the output, as the losses of an earlier nanofiber of the group suggest, $Q$ is <!--v:nanofiber, none-->940<!--/v--> without a light shift. With six times the power it is <!--v:nanofiber, none, free power-->505<!--/v-->, nearly as good as with one. The two peaks alone are no evidence either, because the authors also saw them with one photon at 795 nm, where this light shift is absent ([appendix](APPENDIX.md#rubidium-near-a-nanofiber)). The lines are therefore a check of the calculated sign.

## Ytterbium: the polarizability from a measured line

J. E. Stalnaker et al. [measured](https://doi.org/10.1103/PhysRevA.73.043416) a line of ytterbium at 408 nm in an atomic beam that crosses the standing wave of a cavity. A static electric field allows the transition with one photon. The light shift reaches 8 MHz, while the natural width is 0.48 MHz, so the line is split and strongly asymmetric (Fig. 18.2a to c).

The Bloch equations of [chapter 3](../03_strong_drive/README.md) are solved along the paths of the atoms through the standing wave. One joint fit describes three of their spectra. The polarizability, the strength of the transition and the distribution of the transverse speeds are common to them. The positions of the spectra are free, so the light shift comes from the shape alone. The polarizability is <!--v:ytterbium-->−0.31 ± 0.02<!--/v--> Hz/(V/cm)². The authors found −0.312 ± 0.034 from all their spectra. The same recordings enter both values, so the agreement tests the model and the analysis.

<p align="center">
  <img src="images/published_lines.png" width="100%" alt="Three measured spectra of an ytterbium line with the joint fit and its residuals, light shift against the square of the light field, and the measured line of positronium with two calculations">
</p>

**Fig. 18.2. Published lines of ytterbium and positronium.** *(a to c) Three spectra of one ytterbium line (points) and one joint fit (lines), with the amplitude of the light field and the static field. Below: residuals in percent of the height. (d) Light shift of the three spectra from their shape, against the square of the light field from the measured power (full circles) and from the saturation (open circles). Line and gray area: published polarizability with its error. (e) Measured line of positronium (gray), the calculation of this repository (blue) and that of the authors (open circles).*

The measured power is not needed. The saturation gives the light field if the strength of the transition is known from [another experiment](https://doi.org/10.1103/PhysRevA.59.3513). The polarizability is then <!--v:ytterbium, without the power-->−0.27 ± 0.03<!--/v--> Hz/(V/cm)². This is the [joint fit](../12_joint_fit/README.md) of this repository on a measured line of another atom.

## Positronium: a published simulation

The positronium group of ETH Zurich [measured](https://doi.org/10.1103/gq2l-9rh8) the line 1S-2S with two photons of 486 nm and published its [spectrum and its simulation](https://doi.org/10.5281/zenodo.18035337). The atoms cross a beam with a waist of 310 µm in a few nanoseconds, and a third photon ionizes some of them.

For atoms of one speed the probabilities of this program agree with the published ones within <!--v:positronium, excited-->0.3%<!--/v--> for the excitation and <!--v:positronium, ionized-->0.01%<!--/v--> for the ionization. The line of the whole experiment agrees within <!--v:positronium, line-->0.5%<!--/v--> of its height. Nothing is adjusted in these comparisons.

The measured line has 1124 counts. The calculated line describes it as well as the simulation of the authors, and it finds the same position, <!--v:positronium, position-->−54.8 ± 3.0 MHz<!--/v--> against −54.9 ± 2.4 MHz. This spectrum is too weak to test the model further ([appendix](APPENDIX.md#ytterbium-and-positronium)).

## Hydrogen: a small asymmetry

<p align="center">
  <img src="images/measured_lines.png" width="100%" alt="A measured line of hydrogen with the calculated odd part, size of the asymmetry against the power for two lines, and measured over calculated size from seven sets of numbers">
</p>

**Fig. 18.3. Measured lines of hydrogen.** *(a) One of 32 lines of a scan with its symmetric profile. Below: odd part that the light force adds, calculated by the authors. (b) Size of the odd part against the power. Lines: calculation. (c) Measured over calculated size, from all samples and from a few odd moments of every line.*

The hydrogen group of the Max Planck Institute of Quantum Optics measured the line 2S-6P and published the [scans](https://doi.org/10.5281/zenodo.15874385) of its analysis. A standing wave of light deflects the atoms a little, which makes the line asymmetric. The authors calculated this light force and [showed](https://arxiv.org/abs/2602.14980) that it agrees with the positions of the lines and with the asymmetry of their fit residuals. This page adds the size of the asymmetry with an error bar, and it asks how few moments are enough. The positions are left free ([appendix](APPENDIX.md)).

The asymmetry has <!--v:light force-->1.03 ± 0.16<!--/v--> of the calculated size and grows with the power as it should. Three odd moments of every line give <!--v:light force, three moments-->1.04 ± 0.17<!--/v-->. With random signs of the scans none of 20,000 draws comes close. Simulated scans give <!--v:light force, simulated scans-->0.96 ± 0.08<!--/v-->.

The interference of the two upper levels makes another asymmetry, for which the authors also show good agreement. This analysis finds <!--v:interference-->0.72 ± 0.15<!--/v--> of its size. This value is less certain, since <!--v:interference, wrong angle-->0.27 ± 0.09<!--/v--> of the asymmetry also remains at the angle where it should vanish.

## Hydrogen: calculated lines

Gustafson and Robicheaux calculated the 1S-2S line of trapped antihydrogen for eight settings and [published the numbers](../../data/published/README.md). The joint fit reads all lines together, with a free height and center for each. It deviates from the published values by <!--v:hydrogen, alpha-->−0.9%<!--/v--> for the light shift at a given intensity, by <!--v:hydrogen, gain-->+0.5%<!--/v--> for the intensity and by <!--v:hydrogen, waist-->−0.0%<!--/v--> for the waist.

The usual analysis with a known intensity still finds only <!--v:usual, 10 mK-->0.92<!--/v--> of the light shift at 10 mK and <!--v:usual, 50 mK-->0.95<!--/v--> at 50 mK.

<p align="center">
  <img src="images/other_lines.png" width="100%" alt="Published lines of hydrogen with the joint fit, light shift over coupling for four lines, light shift against transit rate for six experiments, and errors of three magic wavelengths">
</p>

**Fig. 18.4. Other lines and other experiments.** *(a) Calculated lines 1S-2S at 10 mK (circles) and joint fit (lines). (b) Light shift over coupling for two equal beams. (c) Light shift against the transit rate b, which sets the transit broadening, for six settings. The cell with 25 µm is only proposed. On the dashed line the asymmetry vanishes. (d) Errors of three magic wavelengths: calculated, and forecast for one hour with the method of chapter 14.*

## Which lines and which atoms

The ratio of light shift to coupling is a property of the line, $|\Delta\alpha| / 2 T$ for two equal beams. Near one it is good for the method. A clock at 778 nm runs at low intensity, where the shape does not show the shift, but a calibration at higher intensity could measure it. In cold atoms the transit is slow. The line is then a picture of the light shifts themselves, and its asymmetry has the opposite sign.

A second laser in the same focus gives the light shift at other wavelengths. Near 1204, 1288 and 1340 nm it goes through zero. If it is known as well as that at 993 nm, these magic wavelengths follow with errors of <!--v:measured, 1204 nm-->0.4 nm<!--/v-->, <!--v:measured, 1288 nm-->0.008 nm<!--/v--> and <!--v:measured, 1340 nm-->0.007 nm<!--/v-->.

## How to repeat

```bash
python chapters/18_other_lines/run.py             # figures and numbers, half a minute
python chapters/18_other_lines/checks.py          # checks
python chapters/18_other_lines/run.py hydrogen    # joint fit of the calculated lines, two minutes on five processors
python chapters/18_other_lines/nanofiber.py       # rubidium near a nanofiber, half a minute, needs the source of the paper
python chapters/18_other_lines/positronium.py     # positronium, half a minute
python chapters/18_other_lines/ytterbium.py       # ytterbium, ten minutes on eight processors, needs the source of the paper
python chapters/18_other_lines/measured.py        # measured lines, two minutes, needs the published data (62 MB)
```
