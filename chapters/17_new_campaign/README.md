# 17. A new campaign

**Question.** What should a new campaign record, and what would it give?

**Answer.** A proposal: <!--v:settings-->11<!--/v--> settings of half an hour, <!--v:hours-->5.5<!--/v--> hours in all. Every record sweeps three times up and down over all four components. The simulated campaign gives the polarizability with an error of <!--v:polarizability-->0.8%<!--/v-->, imperfections included, and the intensity at the atoms with <!--v:intensity-->0.7%<!--/v-->. The usual analysis ends at <!--v:usual, average-->4.9%<!--/v--> in an average laboratory and at <!--v:usual, very good-->3.7%<!--/v--> in a very good one. All numbers are simulated.

**Adds.** Everything of chapters 1 to 15 in one plan.

**Leaves out.** The [measurement of the density](../../docs/CAMPAIGN.md), which the self-broadening coefficient needs.

<p align="center">
  <img src="images/new_campaign.png" width="100%" alt="A simulated record of five seconds with six passes over the four components, one component with its copies, deviations of the values found from the hidden ones in 200 simulated campaigns, and forecast of the error against the recording time">
</p>

**Fig. 17.1. The simulated campaign.** *(a) One record of 500,000 samples in 5 s. Blue: signal, mean of 20 samples. Red: detuning. (b) The strongest component with its copies after half an hour (points), and model (line). (c) Found minus hidden values over their errors, in 200 campaigns. Black: median and middle 68%. Shaded: one and two errors. (d) Error of the polarizability against the recording time.*

## One record

The laser sweeps over 8.6 GHz of the transition frequency in 0.8 s, six times in a record.

- **Drift.** The laser has no time to drift between two lines.
- **Direction.** A delay of the detector or a ripple of the piezo differs between the two directions.
- **Four lines.** All components are in the same light. Their known distances test the frequency axis.
- **Background.** The space between the lines shows the temperature of the atoms and the match of the beams.

## The settings

The waist is 25 µm, behind a fiber that cleans the beam. The first two series have 110 °C, since a hotter vapor amplifies infrared light ([chapter 5](../05_collisions_laser/README.md)). The modulation frequency of 40 MHz separates the copies.

| series | settings | what it separates |
|:--|:--|:--|
| modulation depth | 225 mW, five depths from none to no carrier | the drive from the light shift |
| constant carrier | 75, 125 and 175 mW, depth chosen so that the central copy keeps its drive | the light shift from the drive |
| temperature | 70, 90 and 125 °C at 225 mW, modulated | collisions from everything else |

The first two series alternate from record to record, which averages the drift of the laser to 3 kHz. The temperatures follow, and their centers are not needed.

## What the twin finds

The simulated records hide <!--v:quantities-->85<!--/v--> values, with the imperfections of [chapter 13](../13_total_error/README.md) except those of the beams. In one campaign the fit finds <!--v:found-->0.826 ± 0.007<!--/v--> of the calculated polarizability, and <!--v:hidden-->0.825<!--/v--> was hidden. In <!--v:campaigns-->200<!--/v--> further campaigns <!--v:inside-->69%<!--/v--> of the main quantities lie within one error bar, where 68% are expected. For the polarizability the deviations over the error have the mean <!--v:mean deviation-->−0.01 ± 0.07<!--/v--> and the standard deviation <!--v:scatter-->1.01 ± 0.05<!--/v-->, so the error is right.

The noise alone leaves <!--v:noise-->0.5%<!--/v-->. The trapped light adds <!--v:share, trapped light-->0.1%<!--/v-->, the drift of the laser <!--v:share, laser-->0.4%<!--/v-->, the power meter <!--v:share, meter-->0.2%<!--/v--> and the ripples of the sweep <!--v:share, ripples-->0.2%<!--/v-->. The calculated coupling adds 0.2%.

**If the laser drifts freely between the settings,** the error grows to <!--v:free laser-->1.5%<!--/v-->, and the usual analysis finds nothing.

**If the lines change with the power again.** Those of 2025 did ([chapter 16](../16_data_2025/README.md)). The fit takes the intensity from the atoms and leaves the detector free, so it finds less light and a gain that grows by 15%. A laser that is noisier at low power would move the polarizability by <!--v:noisier laser-->7.5%<!--/v-->, and a focus that is smaller there by <!--v:smaller focus-->0.9%<!--/v-->. $\chi^2$ shows both. With its own widths, focus and intensity for every setting the fit is right again, to <!--v:unsteady-->1.9%<!--/v-->.

## The first day

1. Record the ramp of the laser on the second channel.
2. Image the focus of both beams with a camera.
3. Record one power series in mixed order, with and without a gray filter before the detector. It tells why the lines of 2025 became narrower.
4. Turn one polarization by 90°. Only the background must stay.

## How to repeat

```bash
python chapters/17_new_campaign/run.py          # figure and numbers, two minutes
python chapters/17_new_campaign/checks.py       # checks
python chapters/17_new_campaign/run.py blind    # 201 simulated campaigns and their joint fits, 80 minutes
python chapters/17_new_campaign/run.py blind 16 # only the first 17 of them, eight minutes
python chapters/17_new_campaign/run.py anomaly  # lines that change with the power as in 2025, five minutes
```
