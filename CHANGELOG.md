# Changelog

## 7.2.2, 1 January 2027

A patch with one changed conclusion, two corrected errors of the program and several corrected statements. No fitted value changes.

- [Chapter 16](chapters/16_data_2025/README.md#self-broadening-coefficient) quotes one self-broadening coefficient, 6 ± 2 kHz per 10¹² cm⁻³, if saturation and radiation trapping each have a magnitude between zero and the calculated one. Before, the pages quoted 3.7 ± 0.7 or 1.5 ± 0.4 for two constraints of the same model, which stay on the page. `python chapters/16_data_2025/run.py coefficient` repeats the fits.
- Joint fits with other beams test why the lines of 2025 show no power broadening (`run.py beams`). A wider focus and a misaligned retroreflected beam, clipped by the aperture of the modulator, do not explain it. The sweeps agree with the calculated effects if the Rabi frequency at the atoms was at most half of the calculated one.
- [Chapter 17](chapters/17_new_campaign/README.md#choosing-the-settings) had the direction of the saturation wrong in one sentence. A lower intensity needs a larger scale factor of the saturation for the same line. Its appendix now separates the two campaigns in which the neglected weakening of a replica changes the polarizability.
- For a light shift to lower frequency the derivative of the line by the mutual shift of its replicas had the wrong sign (`_mirrored` in [`model.py`](rb5s6s/model.py)). No published number is affected, since all of them have the calculated sign. The analysis of [chapter 17](chapters/17_new_campaign/README.md#determining-the-sign) can now start from either sign (`fit_either_sign`) and looks for every recorded line before it calculates the noise. It finds the sign in all 20 simulated measurements in which the sign is drawn at random (`run.py signs`).
- The joint fit stopped with an unclear error if the lines cannot be calculated for its initial values. It now rejects such a start, and the next one is tried.
- The random walk of the laser frequency is inferred from the spectra of 2025. The pages had called it observed.
- Figure 5.1 of [chapter 5](chapters/05_collisions_laser/README.md) had labeled the broadening by saturation as radiation trapping. It now shows each of the six contributions to the width against the density.
- The linearity of the sweeps of 2025 had been averaged over the clock of the oscilloscope, whose origin differs from sweep to sweep. Against the time since the start of a sweep the deviation is below 20 kHz from 0.2 to 0.9 s and −0.13 MHz in the first 0.2 s ([methods](docs/METHODS.md#calibrating-the-frequency-axis), `analysis/1_frequency_calibration.py`). The sweep rates do not change.
- In the calibration sweeps of 2025 the modulator changed the phase of one polarization component of the light. Two pages had called this a modulation of the amplitude.
- The [methods](docs/METHODS.md) called the neglect of the saturation consistent with the heights of the lines. The heights deviate by up to 30% from the square of the power, so this statement is removed.
- The first page states the result of 2025 and its open question in the introduction. It names the calculated saturation as a condition of the joint fit, and it describes how the displacement of the replicas determines the intensity without saturation.
- Every figure stands before the text that uses it, and the text names it. Four new figures show the physics of statements that only the text contained: the [origin of the asymmetry](chapters/02_light_shift/README.md#frequency-chirp-of-a-single-atom) in the spectrum of a single atom, the [self-broadening coefficient](chapters/16_data_2025/README.md#self-broadening-coefficient) of the 159 sweeps for six models, the [principle of the proposed measurement](chapters/17_new_campaign/README.md#separating-the-polarizability-from-the-intensity), and the [shift of atoms near a nanofiber](chapters/18_other_lines/README.md#rubidium-near-a-nanofiber-sign-of-the-light-shift) against their distance from the glass.
- `python chapters/17_new_campaign/run.py settings` also writes `results/separation.csv`, the uncertainties and the correlation of intensity and polarizability while the settings are added.

## 7.2.1, 30 December 2026

No quoted result changes in this version. It corrects statements that the data do not support, prevents the loss of stored results, and revises the terminology of all pages and figures.

- Previous versions stated that the lines of 2025 show no saturation. The fit shows only the absence of power broadening. It does not separate the saturation from the radiation trapping. Each component was recorded from high to low power, so the data do not distinguish an effect of the power from a change with time either ([chapter 16](chapters/16_data_2025/README.md#scale-factor-of-saturation-and-radiation-trapping)).
- The first page now describes the 3.0% of [chapter 17](chapters/17_new_campaign/README.md) as a root mean square error. The 100 simulated measurements determine it with an uncertainty of 0.3%. The joint fit is therefore about as precise as the line-center analysis with an intensity measured to 1.7%, and it does not require this measurement. The chapter also states when the modulator is always on, and which times the 5.5 hours exclude.
- If the simulated measurements of chapter 17 were repeated and the program stopped before the end, the table lost all stored results that were still to be repeated. Each result now remains until the new one is available. A table is replaced only when the new one is complete (`write_rows` in [`report.py`](rb5s6s/report.py)).
- [Chapter 15](chapters/15_self_calibration/README.md) states in its first sentence that its day of recording is simulated.
- All pages and figures use established technical terms, for example radiation trapping, optical pumping, retroreflected beam and line-center analysis. The headings and the links to them have changed accordingly.

## 7.2.0, 29 December 2026

The proposed campaign is now simulated recording by recording. Its analysis recovers hidden values of the polarizability to 3.0%, with free intensity and free scale factor of the saturation. One sweep of 2025 had been evaluated on an incorrect line, which is corrected.

- The campaign of [chapter 17](chapters/17_new_campaign/README.md) has twelve settings, compared with ten before, and half of its recordings cross only the strongest line. 100 measurements with 3960 recordings each were simulated sample by sample, with a sweep that has a hysteresis, a creep and a lag, and with a saturation between zero and the calculated one. The analysis was completed on earlier simulations. The simpler campaign of 7.1.0 is now a [second appendix](chapters/17_new_campaign/AVERAGES.md). It determined the polarizability to 1.2% for the calculated magnitude of the saturation and to 3.3% for a free one.
- One of the 159 sweeps of 2025 (⁸⁷Rb F = 2, 130 °C, 25 mW, the fifth) ends on the flank of a second line. The program evaluated this flank, because the last points were slightly higher. The search for the line now requires a complete window on both sides (`around_line` in [`noise.py`](rb5s6s/noise.py)), and all fits of the sweeps were repeated. The self-broadening coefficient of [chapter 16](chapters/16_data_2025/README.md) remains 3.7 ± 0.7 kHz per 10¹² cm⁻³. Only the width of this line at 25 mW changes, from 0.35 ± 0.09 to 0.32 ± 0.08 MHz.
- A joint fit of all sweeps of 2025 with a free common scale factor of saturation and radiation trapping yields −0.07 ± 0.18 of the calculated magnitude ([chapter 16](chapters/16_data_2025/README.md#scale-factor-of-saturation-and-radiation-trapping)). The earlier versions stated that the lines show less saturation than calculated.
- With a coil whose current is reversed the line measures an unknown magnetic field, to 18 mG in one hour with 20 G ([chapter 15](chapters/15_self_calibration/README.md#measuring-the-magnetic-field-with-a-coil)).
- The measured points near a nanofiber are no longer part of the repository. The program of [chapter 18](chapters/18_other_lines/README.md) reads them from the figure of the paper. It extracts 143 points, compared with 144 before, and the values of the page change by up to 4%.
- For positronium all pages now state the agreement of the complete line with the published simulation, 0.5% of its height. The first page had stated the agreement of the ionization alone, 0.01%. It had also described the three measured spectra of ytterbium as three lines, but they belong to one line.
- The drawing of the [proposal](docs/CAMPAIGN.md) shows a telescope before the modulator and the lenses at the ends of the fiber. The camera is now placed in the focal plane of the first lens, and the polarizer is omitted. Chapter 17 specifies the lenses for its smaller focus and the modulator that it requires. The page on the [waist](docs/wiki/beam-waist-and-clipping.md) explains why different fits of the lines yield slightly different values.
- A condition of the joint fit can now follow any relation between its quantities and the shared parameters (`links` in [`joint.py`](rb5s6s/joint.py)), and the laser noise may differ from sweep to sweep.
- A joint fit can now use exact derivatives of the small changes by imperfect beams ([`two_beams.py`](rb5s6s/two_beams.py)). With derivatives at rounded values it could stop beside its minimum if the intensity and the scale factor of the saturation are both free. Its uncertainties can also contain a slow noise of the laser, which displaces the replicas of a line relative to each other (`slow` in [`joint.py`](rb5s6s/joint.py)).

## 7.1.0, 27 December 2026

The model now contains the complete radiation trapping of the vapor, and the simulated campaign has the beam imperfections of a laboratory. The figures of the setup are corrected. The values of the chapters 5 and 8 to 17 change.

- The versions 7.0.0 to 7.0.2 included an atom that absorbs trapped radiation only if it decayed to the other hyperfine ground level. This atom is also shelved in 5P for 27 ns, and the infrared fluorescence of the other atoms shortens the lifetime of 6S. At 130 °C and 225 mW these effects reduce the height of the line by 4.5%, compared with 1.1% before ([chapter 5](chapters/05_collisions_laser/APPENDIX.md)).
- With radiation trapping one joint fit of all sweeps of 2025 yields a self-broadening of 3.7 ± 0.7 kHz per 10¹² cm⁻³, compared with 5.5 ± 0.7 before. Each power has its own width at zero density. At 225 mW this width is negative, and with positive widths the coefficient is 1.5 ± 0.4. The model therefore overestimates the broadening ([chapter 16](chapters/16_data_2025/README.md)). A new [appendix](chapters/16_data_2025/APPENDIX.md) shows which effects are relevant for this coefficient.
- The drawings of the [setup](docs/APPARATUS.md) showed the components in an incorrect order. The optical isolator follows the laser. A half-wave plate and a beam splitter then divide the light between the cell and the nanofiber experiment, and a second half-wave plate is placed before the modulator. The proposed setup has a cat's eye behind the cell and a second lens before the detector ([proposal](docs/CAMPAIGN.md)).
- The model includes a misaligned retroreflected beam ([chapter 4](chapters/04_beams/README.md)) and the non-Gaussian mode of a fiber. A new module, [`two_beams.py`](rb5s6s/two_beams.py), describes the beams of the campaign with twelve parameters.
- The vapor scatters the detected fluorescence, so the collection efficiency decreases gradually at the ends of the detected length. Behind the modulator some atoms are resonant with two replicas of the line simultaneously ([chapter 7](chapters/07_background/README.md)).
- The campaign of [chapter 17](chapters/17_new_campaign/README.md) operates at 95 °C, where radiation trapping is weak. The previous forecast counted the strongest line twice. The new one determines the polarizability to 1.2%, compared with 0.8%, and 200 simulated campaigns test it. A new [appendix](chapters/17_new_campaign/APPENDIX.md) shows the corrections at a waist of 25 µm and compares the library with a second program.
- A new appendix of [chapter 13](chapters/13_total_error/APPENDIX.md) shows the bias of the polarizability if the model lacks an effect. The omission of the optical pumping is concealed by an incorrect intensity, so a new measurement requires the power and the waist at the atoms.
- The joint fit derives the intensity from the calculated saturation, and the sweeps are only weakly sensitive to an error of this calculation. The scale factor of the saturation can now be free in the fit (`Sized` in [`model.py`](rb5s6s/model.py)). The campaign of chapter 17 then determines the polarizability to 3.3%, or to 2.3% with a measured intensity.
- Behind the modulator every replica of the line shifts the others. The derivatives of this shift are now exact. A fit whose model lacks an effect requires them, since it ends far from the initial values. The new function `lowest` in [`joint.py`](rb5s6s/joint.py) starts such a fit from several values and keeps the lowest minimum.
- In the figure of [chapter 9](chapters/09_identifiability/README.md) the saturation was proportional to the square of the Rabi frequency. The loss of height scales with $P^2/w_0^3$, because an atom requires more time to cross a wider beam.
- Spectra that a group at OIST [measured near a nanofiber](chapters/18_other_lines/README.md) test the sign of the light shift. They agree better with the sign used here than with the opposite sign of another calculation, but they do not determine the magnitude of the light shift. The new module [`nanofiber.py`](rb5s6s/nanofiber.py) calculates the guided light.
- The model is also tested on published lines of other atoms. Three measured spectra of ytterbium yield the published polarizability in one joint fit, also without the measured power. For positronium the program agrees with a simulation of ETH Zurich. [Chapter 16](chapters/16_data_2025/README.md) lists the conditions that were not controlled in 2025.
- The pages present the results in figures and text, and no longer in tables.

## 7.0.2, 25 December 2026

[Chapter 17](chapters/17_new_campaign/README.md) tests the uncertainties of its forecast with 200 simulated campaigns, compared with 16 before. The fitted values scatter around the hidden ones as the fit predicts. For the polarizability the standard deviation is 1.01 ± 0.05 of the reported uncertainty, and the mean is −0.01 ± 0.07 of it. The figure of the chapter shows all campaigns.

## 7.0.1, 24 December 2026

This version corrects [chapter 15](chapters/15_self_calibration/README.md). The page assumed that neon fills a glass cell within years. Measured permeation constants of borosilicate glass give centuries for neon, and 0.6 to 5 years at 130 °C for helium. The figure and the text now treat helium. The page also states that the day of recording requires no stable laser, and which uncertainties its statistics exclude.

## 7.0.0, 24 December 2026

The repository now treats the information of a two-photon line shape on the polarizability and on the experiment itself. The self-broadening coefficient from the data of 2025 is that of 6.0.0.

- Eighteen chapters develop the line model, the analysis and the proposal of a new measurement. Each page contains an independent check and ends with the commands that reproduce it.
- The optical Bloch equations are solved on every trajectory. A table of one atom yields any line and its derivatives in several milliseconds. The trapped fluorescence of a dense vapor is simulated photon by photon.
- The center and four generalized moments of each line yield nearly the same precision as a fit to its thousand samples, also in experiments for which they were not selected. The shape of one sweep determines the sign of the light shift.
- A joint fit of the centers and shapes of all lines determines the polarizability and the intensity at the atoms simultaneously. 400 simulated experiments test its uncertainties.
- With a series of modulation depths the atoms measure the light intensity. One day of sweeps determines the waist and the temperature, and it calibrates the frequency axis and the detector.
- A second program was written separately from the equations alone and yields the same lines within 5 × 10⁻⁶ of their height. Calculated lines of hydrogen by other authors return their light shift, intensity and waist within 1%. In 2609 published scans of hydrogen from the Max Planck Institute of Quantum Optics three odd moments of each line yield the known asymmetry by the light force, with 1.04 ± 0.17 of its calculated magnitude.
- The complete model agrees with the lines of 2025 for the calculated waist. The lines show less saturation than calculated, for a reason not yet known. If the detector is the reason, the self-broadening coefficient increases to 7.7 ± 0.7. The spectra also indicate a random walk of the laser frequency of 55 kHz on average while a sweep crossed the line.
- The proposed campaign is tested on simulated recordings with hidden values and with the imperfections of a carefully aligned experiment. It determines the polarizability to 0.8%, or to 1.5% if the laser drifts freely between the settings. 17 simulated campaigns test it.
- [START_HERE](START_HERE.md) is written for new readers, and the wiki has eighteen pages.

## 6.1.0, 24 December 2026

This version adds pages for new readers. The analysis and its results are those of 6.0.0.

- [START_HERE](START_HERE.md) introduces a new student to a first simulation, the code and the open questions.
- The wiki has fourteen pages, one for each concept and each with a figure. The examples in the text run as part of the tests.
- The replicas of the line are labeled with both intervals, 6.25 MHz for the laser and 12.5 MHz for the sum of the two photons.
- The forecast of the next campaign also covers a calibrated thermometer without the absorption measurement.

## 6.0.0, 22 December 2026

A new analysis of the 2025 data in a shorter repository.

- The sum over the trajectories of the atoms is computed by quadrature, with the mass of each isotope. It replaces a table from 4000 random atoms, whose scatter was as large as the statistical uncertainty of the collisional width.
- The joint fit has a free width at zero density, which separates the collisions from the unmeasured beam waist. The coefficient is 5.8 ± 1.1 kHz per 10¹² cm⁻³. Version 5.2.0 yielded 5.1 without this offset.
- The variation of the sweep rate from sweep to sweep enters the fit. The noise follows one shot-noise law in all conditions.
- Simulated campaigns pass the complete analysis. The forecast includes the frequency axis, the vapor density and the beam waist.
- Seven numbered analysis steps replace the earlier scripts. Every result is shown in a figure, with its script beside it.
