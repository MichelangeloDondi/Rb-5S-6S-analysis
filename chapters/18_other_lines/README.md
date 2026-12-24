# 18. Other lines and other atoms

**Question.** For which lines and which experiments does this method help?

**Answer.** For every two-photon line whose light shift becomes comparable with its width. The light shift over the two-photon coupling lies between <!--v:smallest ratio-->0.8<!--/v--> and <!--v:largest ratio-->2.3<!--/v--> for four lines of rubidium and hydrogen, so light that shows the shift also shows the saturation. Two tests use the work of other groups. Calculated lines of hydrogen give back their light shift, intensity and waist within 1%. In <!--v:scans-->2609<!--/v--> measured scans of hydrogen three odd moments of each line are enough to measure a known asymmetry of one thousandth of the height.

**Adds.** Published lines, other atoms, and a way to measure magic wavelengths.

**Leaves out.** Nanofibers. Their light falls off within a fraction of a wavelength, and the atoms also feel the surface.

<p align="center">
  <img src="images/measured_lines.png" width="100%" alt="A measured line of hydrogen with the calculated odd part, size of the asymmetry against the power for two lines, and measured over calculated size from seven sets of numbers">
</p>

**Fig. 18.1. Measured lines of hydrogen.** *(a) One of 32 lines of a scan with its symmetric profile. Below: odd part that the light force adds, calculated by the authors. (b) Size of the odd part against the power. Lines: calculation. (c) Measured over calculated size from all samples and from a few odd moments of every line.*

## Measured lines

The hydrogen group of the Max Planck Institute of Quantum Optics measured the line 2S-6P and published the [scans](https://doi.org/10.5281/zenodo.15874385) of its analysis. A standing wave of light deflects the atoms a little, which makes the line asymmetric. The authors calculated this light force and [showed](https://arxiv.org/abs/2602.14980) that it agrees with the positions of the lines and with the asymmetry of their fit residuals. This page adds the size of the asymmetry with an error bar, and it asks how few moments are enough. The positions are left free ([appendix](APPENDIX.md)).

- The asymmetry has <!--v:light force-->1.03 ± 0.16<!--/v--> of the calculated size and grows with the power as it should.
- Three odd moments of every line give <!--v:light force, three moments-->1.04 ± 0.17<!--/v-->.
- With random signs of the scans none of 20,000 draws comes close. Simulated scans give <!--v:light force, simulated scans-->0.96 ± 0.08<!--/v-->.

The interference of the two upper levels makes another asymmetry, for which the authors also show good agreement. This analysis finds <!--v:interference-->0.72 ± 0.15<!--/v--> of its size. The number is not clean: at the angle where it should vanish <!--v:interference, wrong angle-->0.27 ± 0.09<!--/v--> of it remains.

## Calculated lines

Gustafson and Robicheaux calculated the 1S-2S line of trapped antihydrogen for eight settings and [published the numbers](../../data/published/README.md). The joint fit reads all lines together, with a free height and center for each. It deviates from the published values by <!--v:hydrogen, alpha-->−0.9%<!--/v--> for the light shift at a given intensity, by <!--v:hydrogen, gain-->+0.5%<!--/v--> for the intensity and by <!--v:hydrogen, waist-->−0.0%<!--/v--> for the waist.

The usual analysis knows the intensity and still finds only <!--v:usual, 10 mK-->0.92<!--/v--> of the light shift at 10 mK and <!--v:usual, 50 mK-->0.95<!--/v--> at 50 mK.

<p align="center">
  <img src="images/other_lines.png" width="100%" alt="Published lines of hydrogen with the joint fit, light shift over coupling for four lines, light shift against transit rate for six experiments, and errors of three magic wavelengths">
</p>

**Fig. 18.2. Beyond rubidium at 993 nm.** *(a) Calculated lines 1S-2S at 10 mK (circles) and joint fit (lines). (b) Light shift over coupling for two equal beams. (c) Light shift against transit rate for six experiments. On the dashed line the asymmetry vanishes. (d) Errors of three magic wavelengths: calculated, and forecast for one hour with the method of chapter 14.*

## Which lines and which atoms

The ratio of light shift to coupling is a property of the line, $|\Delta\alpha| / 2 T$ for two equal beams. Near one it is good for the method. A clock at 778 nm runs at low intensity, where the shape does not show the shift, but a calibration at higher intensity could measure it. In cold atoms the transit is slow. The line is then a picture of the light shifts themselves, and its asymmetry has the opposite sign.

A second laser in the same focus gives the light shift at other wavelengths. Near 1204, 1288 and 1340 nm it goes through zero. If it is known as well as that at 993 nm, these magic wavelengths follow with errors of <!--v:measured, 1204 nm-->0.4 nm<!--/v-->, <!--v:measured, 1288 nm-->0.007 nm<!--/v--> and <!--v:measured, 1340 nm-->0.006 nm<!--/v-->.

## How to repeat

```bash
python chapters/18_other_lines/run.py             # figures and numbers, half a minute
python chapters/18_other_lines/checks.py          # checks
python chapters/18_other_lines/run.py hydrogen    # joint fit of the calculated lines, two minutes on five processors
python chapters/18_other_lines/measured.py        # measured lines, two minutes, needs the published data (62 MB)
```
