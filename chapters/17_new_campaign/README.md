# 17. A new campaign

The position of a line in a focused beam gives only the product of the polarizability and the intensity at the atoms. Its shape also contains the saturation, which follows from the intensity and a calculated matrix element. This chapter proposes a measurement of <!--v:hours-->5.5<!--/v--> hours that uses both, and simulates it recording by recording. The intensity, the size of the saturation and the divergence of the beams are free in the joint fit.

In <!--v:measurements-->100<!--/v--> simulated measurements with hidden values the polarizability found deviates from the hidden one by <!--v:deviation-->3.0%<!--/v--> (root mean square, Fig. 17.1c). The usual analysis of the same hours would end at <!--v:usual, very good-->3.4%<!--/v--> if the intensity is measured to 1.7%, and at <!--v:usual, average-->4.7%<!--/v--> if it is measured to 3.6%. No experiment has tested this forecast yet.

<p align="center">
  <img src="images/new_campaign.png" width="100%" alt="A simulated recording of five seconds with 32 lines, the strongest component with and without modulation, deviation of the polarizability found from the hidden one in 100 simulated measurements, and deviations of ten parameters over their errors">
</p>

**Fig. 17.1. The simulated measurements return the hidden polarizability.** *(a) One wide recording of 5 s. Shaded: sweeps with the modulator on. Gray: voltage of the sweep. (b) Strongest component without and with modulation. (c) Deviation of the polarizability found from the hidden one in <!--v:measurements-->100<!--/v--> measurements. (d) Deviations of ten parameters over their errors, with their means (diamonds).*

## Two kinds of recordings

Each recording has 500,000 samples in 5 s. In a wide one the laser sweeps over the four components four times in each direction, which gives 32 lines. In a narrow one it crosses only the strongest component, 200 times at the same speed. A phase modulator at 40 MHz is on in half of the sweeps, in an order that cancels a linear or quadratic drift of the laser. The modulator of 2025 worked at 12.5 MHz, where the copies of the line overlap.

The copies have different drives at the same light shift ([chapter 6](../06_modulator/README.md)). Their saturation therefore shows the intensity, and their common asymmetry shows the light shift. The ratio of the two gives the polarizability with a two-photon matrix element that is calculated to 0.2%.

The waist is 25 µm. A fiber mode with a radius of 3.3 µm gives it with a lens of 20 mm after the fiber and the lens of 150 mm before the cell. The [appendix](APPENDIX.md) shows what such a small focus does to the line. Most recordings are taken at 95 °C, since a hotter vapor traps more of its own light ([chapter 5](../05_collisions_laser/README.md)).

## The settings

<p align="center">
  <img src="images/settings.png" width="100%" alt="Calculated errors of seven parameters while the settings of the campaign are added one after the other">
</p>

**Fig. 17.2. Each group of settings separates other parameters.** *Calculated errors of seven free parameters while the settings are added from left to right, always for <!--v:hours-->5.5<!--/v--> hours of recording. The ratio of the beams is known to 4% beforehand and the light of the vapor to 20%. The error of the self-broadening is that over 3.5 kHz per 10¹² cm⁻³. Errors above 60% are left out.*

With one setting and without modulation the polarizability is known only to <!--v:one setting-->18%<!--/v-->, because a lower intensity, a weaker saturation and a higher polarizability give nearly the same line. The modulation reduces this to <!--v:modulator-->4.5%<!--/v-->. Four modulation depths and four powers from 75 to 225 mW hardly improve it, but they test the model.

The temperatures of 110 and 125 °C separate the collisions and the light of the vapor, because both grow with the density. At 125 °C the modulator is on in all sweeps. Without modulation the excited atoms would [amplify](../05_collisions_laser/APPENDIX.md#the-gain-along-the-beam) the infrared light of the decay, which the model does not contain. A filter that weakens the returning beam to a quarter gives the ratio of the two beams. With a focus of 43 µm, or with half of the magnification, the detector sees another part of the diverging beam.

In a wide recording the laser is within 145 MHz of the strongest line for 3% of the time, and in a narrow one for 84%. If every second recording is narrow, the error of the polarizability falls from <!--v:wide recordings-->3.3%<!--/v--> to <!--v:calculated-->1.5%<!--/v-->. The size of the saturation is then found to <!--v:calculated, size-->1.7%<!--/v--> and does not have to be assumed.

## Frequency axis

<p align="center">
  <img src="images/calibration.png" width="100%" alt="The first 0.2 seconds of a narrow recording, and the error of the frequency axis of the wide recordings before and after the calibration">
</p>

**Fig. 17.3. Every recording calibrates its own axis.** *(a) First 0.2 s of a narrow recording. (b) Root mean square error of the axis of the wide recordings, for sweeps up (solid) and down (dashed). Dotted: the four components.*

In the simulation the laser follows the voltage of the sweep with a hysteresis of about 2%, a creep after each turn and a lag of 0.3 ms. A straight axis would be wrong by up to <!--v:axis, linear-->170 MHz<!--/v-->. The copies of a line are 40 MHz apart and give the local speed of the sweep. The distances between the four components, taken as known to 0.1 MHz, give its scale. After the calibration the axis is right to <!--v:axis, near-->0.2 MHz<!--/v--> at the lines and to <!--v:axis, between-->0.5 MHz<!--/v--> between them.

## 100 simulated measurements

The hidden values of each measurement are drawn at random. The polarizability lies between 0.7 and 1.4 of the calculated one, for example, and the size of the saturation between 0 and 1.1. The sign is always that of the [calculation](../../README.md#sign-of-the-light-shift). A measurement has <!--v:recordings-->3960<!--/v--> recordings, which give 240 mean spectra for one joint fit. The time to change the settings and to heat the cell is not counted. The analysis was completed on earlier simulations. One of them showed an error in the derivatives of the fit, and the measurements shown here were simulated after its correction. The first stage of one of these fits ended in a false minimum, with almost four times the expected χ². The program starts again from other values in such a case. The errors of the fit also contain the slow noise of the laser, which moves the copies of a line against each other during a sweep. The fit takes the size of this noise from the scatter of the lines.

I had planned 50 measurements. After 46 of them the deviations of the polarizability were 1.28 times the error (root mean square), more than the limit of 1.25 that I had set beforehand, so I simulated 50 more. This factor is <!--v:scatter, first half-->1.26 ± 0.13<!--/v--> for the first 50 measurements, <!--v:scatter, second half-->1.10 ± 0.11<!--/v--> for the second 50 and <!--v:scatter-->1.18 ± 0.08<!--/v--> for all of them. The errors of the fit are therefore probably too small by about this factor.

The polarizability agrees with the hidden value within one error in <!--v:within one-->61<!--/v--> measurements and within two in <!--v:within two-->92<!--/v-->, where <!--v:expected within one-->68<!--/v--> and <!--v:expected within two-->95<!--/v--> are expected. The error depends on the hidden values and has a median of <!--v:error-->2.2%<!--/v-->. The mean deviation of the polarizability is <!--v:mean deviation-->+0.05 ± 0.12<!--/v--> of its error. Of the other nine parameters in Fig. 17.1d the most significant mean deviation is that of the <!--v:most significant-->width at zero density<!--/v-->, with <!--v:its mean deviation-->+0.28 ± 0.10<!--/v-->.

The light shift in the middle of the focus is found to <!--v:light shift-->0.9%<!--/v--> (median). The errors of the polarizability and of the intensity compensate each other in it. The polarizability is therefore limited by its separation from the intensity ([chapter 9](../09_identifiability/README.md)).

## Faults and limits

The joint fit was repeated with <!--v:faults-->10<!--/v--> deviations from its assumptions. A saturation that is 40% weaker is found, because its size is a free parameter. Four others are parameters far outside of their assumed error, such as a halo with 5% of the power. Five are missing in the model, such as a focus that changes with the power. Nine of the ten change the polarizability by at most <!--v:other faults-->0.9%<!--/v-->.

The largest effect is that of a modulator that takes 1% of the power. It changes the polarizability by <!--v:fault, modulator-->2.0%<!--/v--> without a visible rise of χ². The power behind the modulator therefore has to be recorded in every sweep together with its state, and the returning power has to be measured as well.

These results hold for the noise and the imperfections that the simulation contains. The noise of the locked laser is assumed, with a flicker noise of 0.14 to 0.37 MHz and a drift of 0.06 MHz from one recording to the next. The differences between the two beams are taken as known to about 1% of the light that returns into the fiber. If they are known five times worse, the calculated error grows from <!--v:calculated-->1.5%<!--/v--> to <!--v:poor beams-->1.8%<!--/v-->.

The sweeps of 2025 show no saturation ([chapter 16](../16_data_2025/README.md#size-of-the-saturation-and-of-the-trapped-light)). The copies would give the intensity even then, because each of them is shifted slightly by the light that is resonant with the others. The calculated error is <!--v:no saturation-->2.5%<!--/v--> in this case, and the simulated measurements contain sizes down to zero.

The atoms of the simulation and of the fit obey the same equations. A [second program](APPENDIX.md#a-second-program) that follows them in three dimensions agrees within 0.03% of the height. With modulation its central copy is lower by 0.16%. If real lines followed the second program, the polarizability would move by <!--v:second program-->0.9%<!--/v-->, so a fit of real recordings has to contain this. A [second appendix](AVERAGES.md) studies a drift of the laser, real beams and a saturation of another size on a simpler campaign.

The [measurement of the density](../../docs/CAMPAIGN.md) for the self-broadening coefficient is described on its own page.

## The first day

1. Test the fast sweep over 8.6 GHz in 0.6 s, and record its ramp on the second channel.
2. Move the lens behind the cell along the beam until the most light returns into the fiber. Image both foci, and measure the power of both beams at the cell. A known intensity shows effects that the [fit would hide](../13_total_error/APPENDIX.md#effects-that-hide).
3. Record one power series in mixed order, with and without a neutral density filter.
4. Turn one polarization by 90°. Only the background must stay.

## How to repeat

```bash
python chapters/17_new_campaign/run.py              # figures and numbers, a minute
python chapters/17_new_campaign/checks.py           # checks
python chapters/17_new_campaign/run.py measure 251 254 # four simulated measurements and their joint fits, half an hour
python chapters/17_new_campaign/run.py settings     # calculated errors of all settings, two minutes
python chapters/17_new_campaign/run.py faults       # fits with faults, half an hour
python chapters/17_new_campaign/run.py axis         # error of the frequency axis, two minutes
```

The program has four parts. The [plan](plan.py) holds the settings and the hidden values. The [recordings](recordings.py) follow from it, and the [calibration](calibration.py) turns them into mean spectra for the [joint fit](fit.py).
