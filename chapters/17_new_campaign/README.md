# 17. A new campaign

This chapter proposes a new campaign of <!--v:hours-->5.5<!--/v--> hours with <!--v:settings-->10<!--/v--> settings and tests it on simulated records. With imperfect beams and electronics the simulated campaign gives the polarizability to <!--v:polarizability-->1.2%<!--/v--> and the intensity at the atoms to <!--v:intensity-->2.1%<!--/v-->, if the calculated size of the saturation is correct. If this size is free, the polarizability is known to <!--v:size, free-->3.3%<!--/v-->. The usual analysis ends at <!--v:usual, average-->4.7%<!--/v--> in an average laboratory and at <!--v:usual, very good-->3.4%<!--/v--> in a very good one.

The [measurement of the density](../../docs/CAMPAIGN.md) for the self-broadening coefficient is described on its own page.

<p align="center">
  <img src="images/new_campaign.png" width="100%" alt="A simulated record of five seconds with six passes over the four components, one component with its copies, deviations of the values found from the hidden ones in 200 simulated campaigns, and forecast of the error against the recording time">
</p>

**Fig. 17.1. The simulated campaign.** *(a) One record of 500,000 samples in 5 s: signal (blue) and detuning (red). (b) The strongest component with its copies after half an hour, with the model (line). (c) Found minus true values over their errors in 200 campaigns, with median and middle 68% (black). (d) Error of the polarizability against the recording time.*

## One record

The laser sweeps over 8.6 GHz of the transition frequency in 0.8 s and has no time to drift between two lines. Sweeps in both directions show a delay of the detector. The known distances of the lines test the axis, and the background between them shows the temperature of the atoms and the match of the beams.

## The settings

The waist is 25 µm, behind a fiber. The [appendix](APPENDIX.md) shows what such a small focus does to the line. The vapor has 95 °C in the first two series, since a hotter one traps more of its own light ([chapter 5](../05_collisions_laser/README.md)).

<p align="center">
  <img src="images/settings.png" width="62%" alt="The ten settings in the plane of power and coupling of the central copy">
</p>

**Fig. 17.2. The settings.** *Coupling of the central copy of the line at the center of the focus against the power. Blue: five modulation depths at 225 mW. Orange: three powers at a constant drive of the central copy. The setting with the open symbol is repeated at 110 and 125 °C.*

The series of the depth changes the drive at constant light shift, and that with a constant carrier the light shift at constant drive. The two higher temperatures separate the collisions and the trapped light from everything else. The setting without modulation has the strongest drive and takes one hour.

Every other setting takes half an hour. The first two series alternate from record to record, and their order turns around after every cycle, so a linear drift of the laser cancels. The forecast assumes that 3 kHz of drift are left. A setting that is recorded twice in every cycle tests this.

## Result of the simulation

The simulated records contain <!--v:quantities-->95<!--/v--> unknown values, with all imperfections of [chapter 13](../13_total_error/README.md). In <!--v:campaigns-->200<!--/v--> campaigns <!--v:inside-->70%<!--/v--> of the main quantities lie within one error bar, as expected. The deviations of the polarizability over its error have the mean <!--v:mean deviation-->−0.01 ± 0.07<!--/v--> and the standard deviation <!--v:scatter-->0.96 ± 0.05<!--/v-->, so the reported error is correct.

The noise alone leaves <!--v:noise-->0.6%<!--/v-->. The differences of the beams add <!--v:share, beams-->0.7%<!--/v-->, the drift of the laser <!--v:share, laser-->0.5%<!--/v-->, the power meter <!--v:share, meter-->0.3%<!--/v--> and the ripples of the sweep <!--v:share, ripples-->0.1%<!--/v-->. The calculated coupling adds 0.2%. A drift of 10 kHz between the settings raises the error to <!--v:drift of 10 kHz-->1.6%<!--/v-->, one of 30 kHz to <!--v:drift of 30 kHz-->2.2%<!--/v--> and a free one to <!--v:free laser-->2.4%<!--/v-->.

The calculated strong drive is the most important assumption. If saturation, loss of atoms and trapped light were all 10% weaker, the polarizability would be wrong by <!--v:size, wrong-->9.1%<!--/v--> and $\chi^2$ would rise by only <!--v:size, chi2-->6<!--/v-->. Without the setting of the strongest drive the result moves by <!--v:size, moved-->1.5%<!--/v-->, hardly more than its scatter of <!--v:size, scatter-->1.1%<!--/v-->. The fit should therefore leave the size of these effects free. It then finds the size to <!--v:size, error-->4%<!--/v--> and the polarizability to <!--v:size, free-->3.3%<!--/v-->, or to <!--v:size, measured intensity-->2.3%<!--/v--> with an intensity measured to 1.7%.

A laser that is noisier at low power, as possible in [2025](../16_data_2025/README.md), moves the polarizability by <!--v:noisier laser-->7.3%<!--/v-->. A smaller focus there moves it by <!--v:smaller focus-->3.5%<!--/v-->. With own widths, focus and intensity for every setting $\chi^2$ falls by <!--v:noisier laser, chi2-->694<!--/v--> and <!--v:smaller focus, chi2-->1463<!--/v-->, so the sweeps show both. The fit is then right for the laser and wrong by <!--v:smaller focus, fitted-->1.8%<!--/v--> for the focus, with an error of <!--v:unsteady-->2.8%<!--/v-->.

## Real beams

The beam of a fiber is not exactly Gaussian, and the returning beam never meets it exactly ([chapter 4](../04_beams/README.md)). A separate program followed the atoms through the fields of two such beams.

<p align="center">
  <img src="images/real_beams.png" width="100%" alt="Profile of the beam of a fiber and of a Gaussian beam, residuals of two fits, and polarizability that two fits find for real beams">
</p>

**Fig. 17.3. Real beams.** *(a) Intensity in the focus for a fiber (blue) and a Gaussian beam (gray). (b) Residuals of two fits of the strongest line, over the noise. (c) Polarizability from the two fits, over the true one.*

A fit that takes them as equal and Gaussian is wrong by up to <!--v:real beams, gaussian fit-->1.3%<!--/v--> for the polarizability and <!--v:real beams, gaussian fit, intensity-->5.1%<!--/v--> for the intensity. No spectrum shows it, since $\chi^2$ rises by only <!--v:real beams, chi2-->31<!--/v-->. With twelve numbers for the differences the polarizability is right to <!--v:real beams, full fit-->0.4%<!--/v-->. The forecast assumes that they are known to about 1% of the light. Five times worse, the error grows to <!--v:share, poor beams-->2.0%<!--/v-->.

## The first day

1. Record the ramp of the laser on the second channel.
2. Move the lens behind the cell along the beam until the most light returns into the fiber. Image both foci, and measure the power of both beams at the cell. A known intensity shows effects that the [fit would hide](../13_total_error/APPENDIX.md#effects-that-hide).
3. Record one power series in mixed order, with and without a neutral density filter.
4. Turn one polarization by 90°. Only the background must stay.

## How to repeat

```bash
python chapters/17_new_campaign/run.py          # figures and numbers, two minutes
python chapters/17_new_campaign/checks.py       # checks
python chapters/17_new_campaign/run.py blind    # 201 simulated campaigns and their joint fits, an hour
python chapters/17_new_campaign/run.py blind 16 # only the first 17 of them, five minutes
python chapters/17_new_campaign/run.py anomaly  # lines that change with the power as in 2025, half an hour
python chapters/17_new_campaign/run.py beams    # fits of the real beams, five minutes
python chapters/17_new_campaign/run.py size     # a strong drive weaker than calculated, two minutes
python chapters/17_new_campaign/real_beams.py   # their lines path by path, half an hour
```
