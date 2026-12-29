# Apparatus

I proposed, built and ran this experiment at OIST in 2025. The cell was also the frequency reference of an experiment with an optical nanofiber of about 650 nm in diameter. The measurements of this repository were recorded on 17 and 18 July 2025.

<p align="center">
  <img src="../figures/apparatus.png" width="100%" alt="Layout of the apparatus with the model of every part">
</p>

**Fig. A1. Layout.** *The light goes from the laser to the cell and returns on itself. The second output of the beam splitter goes to the nanofiber experiment. Not to scale.*

## Laser

The titanium-sapphire laser (M Squared SolsTiS) is pumped with 18.5 W at 532 nm (Coherent Verdi V-18) and runs at 993 nm, half the energy of the 5S → 6S transition. A triangular ramp of its reference cavity sweeps the frequency. The four hyperfine components lie within 5.2 GHz on the transition axis. A fast sweep shows them on both sides of its turning point (Fig. A2).

<p align="center">
  <img src="photographs/2025-06-10_spectrum_on_oscilloscope.jpg" width="60%" alt="Oscilloscope with the triangular ramp and the hyperfine components, which appear again after the turning point">
</p>

**Fig. A2. Spectrum of 10 June 2025.** *Yellow: ramp of the laser cavity. Green: fluorescence with three of the four components on each side of the turning point. The narrow lines are free of the Doppler shift. The broad pedestals come from atoms that absorb two photons from the same direction.*

The linewidth measurements use slower sweeps of 85 MHz per second across a single component, with 2000 samples in one second. The oscilloscope was not triggered by the ramp and the ramp was not saved. The direction of a sweep and the absolute frequency are therefore unknown, and only the shape of the line is used.

The laser is locked to its reference cavity. After a new lock its frequency falls by 38 MHz in eight minutes and still drifts by about 1 MHz per minute at the end of this time (Fig. A3). With a settled lock a record of 53 minutes shows 0.2 MHz per minute (11 June 2025). A drift of 1 MHz per minute changes the sweep rate by 0.04 percent, so it does not affect the widths.

<p align="center">
  <img src="photographs/2025-07-18_laser_settling_after_lock.jpg" width="60%" alt="Wavemeter record of the laser frequency during the eight minutes after a lock">
</p>

**Fig. A3. Laser frequency after a new lock, 18 July 2025.** *Record of the wavemeter over eight minutes. The vertical axis spans 40 MHz of the laser frequency.*

## Beam and modulator

An optical isolator (Isowave I-98T-5L) behind the laser stops the light that returns from the cell. A half-wave plate and a polarizing beam splitter divide the light between the nanofiber experiment and the cell, and so set the power in the cell. A power meter between the cell and the mirror reads this power. A polarizer and a second half-wave plate stand directly before the modulator.

The electro-optic modulator is resonant at 12.5 MHz. A function generator (Tektronix AFG31021) drives it with a sine of 10 V from peak to peak. Ezra Kassa of the Experimental Quantum Information Physics Unit of OIST lent the modulator. For the calibration sweeps I turned the second half-wave plate, so that the modulator changed the amplitude of the light as well as its phase. The first sidebands then stand high although the modulation is weak.

No lens stands between the laser and the modulator. The clear aperture of the modulator is 3 mm and clips the edge of the beam, which was visible on an infrared card. This matters for the analysis, because the focus of a clipped beam differs from a Gaussian focus ([methods](METHODS.md#line-model)). A lens of 150 mm focal length focuses the beam into the cell. An equal lens behind the cell makes it parallel again, and a flat mirror sends it back.

The modulator was off for the line profiles and on for the frequency calibration, which shows the line several times at known distances (Fig. A4, [explanation](wiki/modulation-sidebands.md)).

<p align="center">
  <img src="photographs/2025-07-15_sidebands_on_oscilloscope.jpg" width="60%" alt="Oscilloscope trace of the line with the sidebands of the modulator">
</p>

**Fig. A4. Calibration sweep, 15 July 2025.** *The line and its copies. From one copy to the next the laser moves by 6.25 MHz and the sum of the two photons by 12.5 MHz.*

## Vapor cell

The glass cell holds rubidium with both natural isotopes. It sits in a heated copper block, wrapped in foil during the measurements. Four thermocouples, two at each end, monitor its temperature with a tolerance of 2 °C. The cell is tilted by about 3° so that the reflections of its windows leave the beam path. The focus lies about 2 mm from the wall that faces the detector. This shortens the way of the 795 nm photons through the vapor, which would absorb them again.

<p align="center">
  <img src="photographs/2025-07-01_cell_in_copper_block.jpg" width="60%" alt="Vapor cell in its copper block with two thermocouples marked">
</p>

**Fig. A5. The cell in its copper block, 1 July 2025.** *Two of the four thermocouples are at the positions marked 3 and 4.*

## Detection

An excited atom decays from 6S to 5P and then to 5S. The 795 nm photon of the second step is detected at right angles to the beam. A lens of 18 mm focal length and the 795 nm filter stand in one tube, which is mounted on the photomultiplier along the axis of its sensor. The filter suppresses the laser, the room light and the 780 nm light of the other decay path by about 50 dB.

The lens images the focus on the photocathode of the photomultiplier (Hamamatsu R636-10 in a Thorlabs PXT1/M module), whose 12 mm length lies along the beam. The detector sees 6.8 mm of the beam. This follows from the assumed distance of 50 mm between lens and photocathode, which gives a magnification of 1.78. An amplifier with a gain of 10⁶ V/A follows, and the oscilloscope (Agilent DSO-X 3054A in its high resolution mode) stores 2000 samples in one second.

<p align="center">
  <img src="photographs/2025-07-18_detection_region.jpg" width="75%" alt="Optical table with the wrapped cell, the photomultiplier module and the temperature controller">
</p>

**Fig. A6. The table during the campaign, 18 July 2025.** *The cell is under the foil in the center, with the photomultiplier module below it. The temperature controller is at the upper right.*

## Campaign of 17 and 18 July 2025

The drive power was varied between 25 and 225 mW at 130 °C, and the temperature between 70 and 130 °C at 225 mW. Each condition was recorded five times for each of the four components. The [acquisition log](../data/acquisition_log.csv) lists every file with its settings, and the reason if a file is not used.

What a repetition should record in addition is listed in the [plan of a new campaign](../chapters/17_new_campaign/README.md) (the scan ramp and the beam profile at the focus) and in the [proposal for the self-broadening](CAMPAIGN.md) (the vapor density).
