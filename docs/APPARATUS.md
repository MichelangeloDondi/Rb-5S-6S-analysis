# Apparatus: hardware of record and its provenance

*What the 2025 measurement was made with, and how each item is known. The facts come from dated setup photographs
(2025-06-07 to 2025-07-29), from the data files themselves, and from the author's recollection, and each one carries
its source. A curated subset of the photographs, with metadata stripped, is in [`apparatus/`](apparatus/).*

<img src="apparatus/apparatus_schematic.svg" width="95%" alt="Apparatus schematic: full beam path from pump to detection">

*The bench in one drawing, components numbered 1 to 13 as on the annotated bench photograph, which also fixes the
drawing's handedness.*

Provenance tags: **PHOTO** (read off a dated setup photograph), **DATA** (established from the dataset files),
**ASSUMED** (inherited from a citation, not verified on this bench), **RECOLLECTION** (recalled after the fact, not a
contemporaneous record).

---

## 1. Source chain

| item | value | provenance |
|---|---|---|
| Pump | Coherent Verdi v-18, 18.50 W set, 50.37 A | PHOTO 2025-07-29 |
| Ti:Sapph | M-Squared SolsTiS (unit 196010) | PHOTO 2025-06-10 |
| Pump chiller | 18.02 °C (set 18.0), stable to ~0.03 °C | PHOTO 2025-07-29 |
| Ti:Sapph chiller | 20.00 °C (set 20.0), stable to ~0.01 °C | PHOTO 2025-07-29 |
| SolsTiS internal temperature | 40.000 °C | PHOTO 2025-06-10/11 |
| Scan mode | **"Cavity triangular"**, continuous | PHOTO 2025-06-10/11, 07-29 |

<img src="apparatus/2025-07-29_source_chain_overhead.jpg" width="49%" alt="Source chain from above: Verdi v-18 pump into the M Squared SolsTiS chain"> <img src="apparatus/2025-07-29_verdi_v18_panel.jpg" width="49%" alt="Coherent Verdi v-18 front panel: 18.50 W set, 50.37 A">

*The source chain (2025-07-29): the Verdi v-18 pump feeding the M Squared SolsTiS modules (left), and the Verdi front
panel at its campaign set point (right).*

The triangular scan stated on the control page is the same sweep [the methods](METHODS.md#the-measurement) infers from the traces, with a
fold at each apex.

### 1.1 Lock configuration

Three dated photographs of the SolsTiS control page show which locks were engaged:

| date | etalon lock | ref-cav lock | ECD lock |
|---|---|---|---|
| 2025-06-10 | Locked | **Not Locked** | **Not Locked** |
| 2025-06-11 | Locked | Locked | **Not Locked** |
| 2025-07-29 (teardown) | Not Locked | Not Locked | Not Locked |

<img src="apparatus/2025-06-11_solstis_lock_page.jpg" width="80%" alt="SolsTiS control page: Etalon lock Locked, Ref cav lock Locked, ECD lock Not Locked, scan Cavity triangular">

*The SolsTiS control page (2025-06-11, 23:33): etalon locked, reference cavity locked, ECD not locked, scan "Cavity
triangular".*

ECD is the External Cavity Doubler, the second-harmonic stage. This experiment uses the 993 nm fundamental, so the
doubler's lock reads Not Locked in every photograph and has no role in the measurement.

During the campaign the reference cavity was locked, and its set point was moved by hand from time to time to follow
the drift (RECOLLECTION). The cavity lock also dropped out on its own, typically within a few tens of minutes, most
often while the etalon was still settling thermally, about two hours after the lock was engaged (RECOLLECTION). So the
steps between condition blocks are partly deliberate re-centrings and partly drop-and-recapture events.

The consequence shapes every result in this repository. The etalon and the reference cavity hold the laser over the
short term, so line shapes and positions within a block are stable. Nothing ties the laser to an absolute reference,
and the zero of the frequency axis was re-chosen by hand between blocks. Line centres therefore carry no metrological
meaning, while line shapes do. On this system the outer loop that would close the gap is the HighFinesse wavemeter
link (`Wavemeter link: On` on the control page). The reference-cavity lock was repaired in August 2026, and its
residual drift has not yet been measured.

## 1.2 The optical isolator before the cell

| item | value | provenance |
|---|---|---|
| Optical isolator | Isowave **I-98T-5L** | RECOLLECTION, 2026-08-01 |
| Clear aperture | **5 mm** | manufacturer datasheet (Isowave DS9010-012010, 900–1000 nm series) |
| Design wavelength | centred at 980 nm standard, orderable anywhere 900–1000 nm | manufacturer datasheet |
| Isolation / insertion loss | 35 dB min (38 typical) / 0.3 dB typical, 0.5 dB max | manufacturer datasheet |
| Tunable | yes (input polarizer rotates to maximize isolation) | manufacturer datasheet |
| Housing diameter / length | 34.9 mm / 102 mm | manufacturer datasheet |

The beam runs from the laser through a half-wave plate and a polarizing beam splitter, which set the power sent to the
cell, then to the fold mirror and onto the vertical cell axis. The isolator stands just after the fold, before the
polarizing filter (RECOLLECTION). A fibre runs directly from the laser head to the ws-8 wavemeter. The isolator before
the focusing lens matches the order described by [Nieddu 2019](https://doi.org/10.1364/OE.27.006528) and the
Rajasree 2020 thesis.

No lens or telescope sits between the SolsTiS output and the EOM, so the isolator and the EOM both see the raw beam
(RECOLLECTION). The isolator's 5 mm aperture is wider than that beam. The EOM's is not: the manufacturer's table for
the EOM-01 and EOM-02 series gives a **3 mm** aperture diameter, and an IR viewer card showed clipping there
(RECOLLECTION). The focus in the cell is therefore the focus of a clipped beam. The analysis calculates it from the
bore, the lens and the wavelength as [42.38](../rb5s6s/constants.py "ref:constant:W0_BORE_CALC_M:1e6") µm and
adopts [43](../rb5s6s/constants.py "ref:constant:W0_CENTRAL_M:1e6") ±
[1](../rb5s6s/constants.py "ref:constant:W0_ERR_M:1e6") µm around it. Neither value was measured on this bench
(the beam waist).

On the cell axis, the polarizing filter (1) and half-wave plate (2) set the polarization the EOM (3) sees. The first
f = 150 mm lens (4) focuses the beam into the cell, and its twin (8) re-collimates it toward the flip-in power meter and
the retro mirror (9). All are numbered on the annotated bench photograph (PHOTO). The pipes (5 and 7) reach inside the
oven's foil wrap (RECOLLECTION).

---

## 2. Frequency ruler: the EOM chain

The comb ruler sets the frequency axis of every trace. Its first trials ran on 2025-07-04, and its final configuration
was set on the morning of the campaign (2025-07-17).

| item | value | provenance |
|---|---|---|
| RF source | Tektronix **AFG31021**, 25 MHz / 250 ms/s | PHOTO 2025-07-29 |
| RF setting | **12.500 000 000 0 MHz**, sine, continuous, **10.00 Vpp**, 0 offset | PHOTO 2025-07-29 |
| EOM | Photonics Technologies **Eom-02-12.5-v**, ×2 units | PHOTO (certificates) |
| EOM resonance | **12.5 MHz** (both units) | PHOTO |
| EOM 3 dB bandwidth | 550 kHz / 546 kHz | PHOTO |
| EOM ar coating | **650–1000 nm**, covers 993.4 nm | PHOTO |
| EOM impedance / SWR | 52 Ω, 1.29:1 / 50 Ω, 1.09:1 | PHOTO |
| EOM clear aperture | **3 mm** (both crystal variants, eom-01 and eom-02) | manufacturer's "Standard Characteristics" table, `photonicstechnologies.com`, confirmed 2026-08-01, not on the test certificates |
| Drive for 100% modulation | 15.4 V / 16.0 V pk-pk | PHOTO |

The modulation frequency Ω = 12.5 MHz is set to 0.1 Hz on the generator and is also the EOM's designed resonance. The
6.25 MHz tooth spacing on the laser axis follows as Ω/2 from the two-photon selection rules
([the methods](METHODS.md#the-measurement)), and the certificates' own full-modulation traces show the
same comb pattern the dataset's rulers show.

The campaign ran at 10.00 Vpp, about 54 to 60 per cent of full modulation by the certificates. The certificates were
taken at 780 nm, and the phase-modulation index scales as 1/λ, so at 993 nm the index is about 0.79 times the
780 nm figure at equal drive. The AFG31021 tops out at 25 MHz, so a higher-frequency EOM would need a different
generator as well.

---

## 3. Detection

| item | value | provenance |
|---|---|---|
| Cell fluorescence detector | Hamamatsu **R636-10** side-on PMT, housed in a **Thorlabs PXT1/M** module | PHOTO 2025-07-18 (in campaign) + RECOLLECTION |
| Photocathode spectral response | GaAs, roughly 300 to 900 nm. Its red edge, not the filter stack, is what blocks the cell's own 9.1 µm thermal peak, and no photocathode of any kind responds at 9 µm | datasheet + ASSUMED |
| Cathode geometry | 3 × 12 mm rectangle | datasheet TPMS1016E |
| Cathode orientation (2025) | **12 mm axis along the beam** | RECOLLECTION |
| Filter stack | ~50 dB of 795 nm passband (not a short-pass), chosen to collect the less-reabsorbed D1 leg of the cascade and so reduce radiation trapping without a 1.3 µm detector | DATA / RECOLLECTION |
| Collection optics | f = 18 mm lens and the 795 nm filter, mounted in a tube fastened to the PMT holder | RECOLLECTION 2026-08-03 |
| Focus position in the cell | **not the cell's mid-plane**. The 993 nm focus was placed close to the collection lens to raise the collected solid angle. The standoff from the near window is not recorded | RECOLLECTION 2026-08-09 |
| Signal chain | PMT → **pre-amplifier, G = 10⁶ V/A** → scope | DATA: the 4 July evening session's filenames record `G=10^6`, confirmed by recollection. The measured noise budget (`results/quantisation.csv`) puts the electronics floor well under the light-linked noise at operating power |
| IR receiver on the bench | **New Focus 2153 IR femtowatt photoreceiver**, gain to 2×10¹¹ V/A, DC–750 Hz | PHOTO 2025-07-29 |

The PXT1/M module houses the R636-10, so the tube and its 3 × 12 mm cathode are the ones the record assumes. The tube
sits in a commercial housing, so its orientation is set by rotating the module.

OPEN: the PMT's high-voltage supply and its setting are not on record.

The off-centre focus moves two numbers the analysis uses. The collected axial half-length is
$Z_c = L_\parallel/2M$, with $L_\parallel$ the cathode's 12 mm along the beam and $M$ the collection magnification,
which rises steeply as the source approaches the f = 18 mm lens. At an object distance of 25.2 mm, $M = 2.5$ and
$Z_c = 2.4$ mm, the value the record carries. At 21 mm, $M = 6$ and $Z_c = 1.0$ mm with 1.44 times the solid angle.
The same choice that raised the signal also shortens the axial average over the beam, so the standoff is a quantity a
new session has to set on purpose and record.

<img src="apparatus/2025-07-18_detection_region_overview.jpg" width="80%" alt="Detection region: foil-wrapped cell, Thorlabs PXT1/M PMT module, MTCD temperature controller">

*The detection region as it ran (2025-07-18, in campaign): the foil-wrapped cell at centre-right, the Thorlabs PXT1/M
module housing the R636-10 below it, lens tube toward the cell, and the dual-channel temperature controller top-right.*

---

## 4. Acquisition

| item | value | provenance |
|---|---|---|
| **Scope of record** | Agilent/Keysight **InfiniiVision DSO-X 3054A**, 500 MHz, 4 GSa/s | PHOTO 2025-06-10 + **DATA** (CSV signature) + RECOLLECTION |
| Also on the bench (not used for the dataset) | LeCroy **WaveSurfer 3104z** (1 GHz, 4 gs/s); LeCroy **WaveSurfer 10** (1 GHz, 10 gs/s) | PHOTO 2025-07-29 |
| Trace format | 2000 points, 0.5 ms step, 1.000 s window | DATA |
| Wavemeter | HighFinesse **Ångstrom ws-8** (ws/8l, unit 4039) | PHOTO |
| Wavemeter autocal | every 8 minutes | PHOTO 2025-06-08 |
| Wavemeter feed | fibre directly from the laser head | RECOLLECTION 2026-08-03 |
| Wavemeter short-term StdDev | 100 kHz (floating, 10 measurements) | PHOTO 2025-07-18 |

**The acquisition mode, and what no file recorded.** No per-trace instrument setting was stored with the archive.

* The traces were taken in **High Resolution** mode. The quantisation grid of the campaign files spans
  **11.86 bits**, which an eight-bit converter cannot write. The InfiniiVision 3000 X-Series manual gives High
  Resolution a twelve-bit ceiling at sweep speeds of 20 µs/div and slower, and the campaign ran at 100 ms/div. The one
  photograph of an acquisition mode, "Averaging 32, 12.5 kSa/s", disagrees with the archive's 2 kSa/s format and most
  likely records a different configuration.
* High Resolution on this instrument averages the raw samples inside each stored point's own interval, so adjacent
  stored points share no samples. It cannot produce the 1.9 ms correlation the campaign traces carry, and neither can
  the detection chain, which the 4 July evening session bounds as faster than 10 µs at the same gain. The leading
  candidate is the stage that produces the 2000 stored points from a deeper record, which a bench test with a known
  input would settle.
* The vertical range was changed at every rung of every power ladder and was never written down.
  [`results/digitiser_scale.csv`](../results/digitiser_scale.csv) recovers it from the traces' own quantisation grid.
  The next session stores scale, offset, coupling and mode with every trace.

OPEN: where the ws-8's fibre taps the beam is not on record.

### 4.1 Identification of the Agilent oscilloscope

The dataset was taken on the Agilent, because the LeCroy would not trigger reliably (RECOLLECTION). The files confirm
it: every CSV opens `x-axis,N` / `second,Volt`, the Keysight InfiniiVision export signature, in 398 of 400 sampled
files, and the other two carry a corrupted first line already tracked as `header_variant`.

### 4.2 The ramp-monitor channel

<img src="apparatus/2025-06-10_agilent_ramp_and_hyperfine_peaks.jpg" width="90%" alt="Agilent DSO-X 3054A: triangle ramp on channel 1 and the hyperfine fluorescence peaks on channel 2, with fold-mirror echoes at the ramp apex">

*The acquisition in one frame (2025-06-10): the Agilent DSO-X 3054A of record, channel 1 the cavity triangle,
channel 2 the fluorescence, four hyperfine peaks riding Doppler pedestals, and their mirror images folding at the ramp
apex. Averaging 32, 12.5 kSa/s.*

The ramp monitor on channel 1 was not saved with the dataset's traces (RECOLLECTION). Which output fed it, and the
trigger source, level and slope, are not on record. The EOM comb already calibrates every trace's frequency axis, so a
ramp channel adds nothing to the calibration. What it adds is the position of each trace on the triangle, which
[the methods](METHODS.md#the-measurement) has to infer and which a recorded ramp makes a measured per-trace quantity. It also witnesses the
sweep's linearity, which the odd moments of the line are sensitive to.

<img src="apparatus/2025-07-15_eom_comb_five_teeth.jpg" width="80%" alt="Five-tooth EOM comb on the scope: carrier, two sidebands, two faint outer teeth">

*The frequency ruler on the scope (2025-07-15): the two-photon comb at 200 ms/div, with carrier, first sidebands and
faint outer teeth. The comb runs to ±3 orders and the fit models seven teeth, because the sixth and seventh rise above
the noise only on the brighter traces. The spacing is Ω/2 = 6.25 MHz on the laser axis.*

<img src="apparatus/2025-07-29_lecroy_ws3104z.jpg" width="60%" alt="Teledyne LeCroy WaveSurfer 3104z with SiP fy24-06 asset tag">

*The LeCroy WaveSurfer 3104z (2025-07-29), the scope of the 4 July evening session and not of the dataset. Both
attributions rest on file signatures.*

The 4 July evening session ran on the LeCroy: its files carry `LECROYWS3104z` headers. Three of its features matter
when it is fitted beside the campaign. The LeCroy auto-triggered, so repeat traces place the line up to 0.45 s apart
within 84 s, and that session's absolute peak positions carry no frequency. Its scan ran about four times slower, the
same line spanning about 490 ms against about 140 ms, so a per-peak rate fit is needed before its time axis means
anything. And each of its files embeds a wall-clock `TrigTime` per segment, the only instrument-stamped acquisition
times in this programme's data.

---

## 5. Cell and thermal environment

| item | value | provenance |
|---|---|---|
| Cell | glass vapour cell in a copper block, Kapton-taped, foil-wrapped in operation. A cylinder of about 25 mm diameter and 100 mm length, a standard size, recalled and not measured, so ±10% on both | PHOTO 2025-07-01, 07-18 + RECOLLECTION 2026-08-09 |
| Beam position in the cell | about 2.0 ± 1.0 mm from the wall, placed there for a short escape path for the decay photons, which cuts the optical density that drives radiation trapping, and for a larger collected solid angle | the author, 2026-09-09 |
| Temperature controller | 2-channel. The 4 July evening session's filenames pair the thermocouple reading with the variac set point, `130C(90C-0.65A)`. Which positions each channel drives is not established | PHOTO 2025-07-18 |
| Operating range | 70–130 °C across the campaign's condition grid | DATA (manifest) |
| Thermocouple/heater positions | **four**, marked 1, 2 (one end) and 3, 4 (the other) | PHOTO 2025-07-01 |
| Rb condensation | visible on the cell windows when unwrapped | PHOTO 2025-07-01 |
| Oven tilt | about 3° off the beam normal, keeping window back-reflections out of the retro path | RECOLLECTION 2026-08-03 |

<img src="apparatus/2025-07-01_cell_thermocouples.jpg" width="70%" alt="Unwrapped cell in its copper block, thermocouple positions 3 and 4 annotated, Rb condensation visible on the window">

*The cell unwrapped (2025-07-01): copper block, Kapton-taped thermocouples, positions 3 and 4 annotated on the frame,
and Rb condensation on the window. In operation the assembly is foil-wrapped.*

Four monitored positions along the cell are the instrumentation that would characterise a cold spot, and the window
condensation shows where the rubidium collects. Whether the four channels were logged during the campaign is not
established.

OPEN: the cell's glass type and its seal and fill date are not on record. Helium permeation through borosilicate glass
is a documented long-term drift mechanism in two-photon vapour-cell experiments: [Feng et al. 2026](https://doi.org/10.1364/OL.589640)
bake their own cell for over 300 days to equilibrate it. Whether it matters for this cell is open. A helium component
would add a foreign-gas term beside the Rb-Rb self-broadening this programme fits.

---

## 6. Laser drift across ten wavemeter records

The wavemeter's long-term logs were not saved, so these records are read off dated screen photographs, to about ±20 per
cent, with the band centre of a swept trace estimated by eye. Two of them fall inside the 17 to 18 July campaign.

| date | span | lock state | reading |
|---|---|---|---|
| 2025-06-16 | 1 h 50 min | — | **~85 GHz of settling** after a tuning change, asymptoting to StdDev 400 kHz |
| 2025-06-11 | 53 min | etalon **+ reference cavity** | **±0.19 MHz/min** |
| 2025-06-18 | 2 min, unswept | **cavity error** (scan stopped) | RMS 0.05 MHz, drift −0.05 MHz/min (digitised) |
| 2025-06-19 | 11 min, unswept | **etalon only** (cavity lock off) | **+1.0 MHz/min** |
| 2025-06-19 | 27 min | etalon only | ~0.4 MHz/min |
| 2025-06-19 | 6 min | etalon only | +0.5 MHz/min |
| 2025-07-02 | 5.5 min, unswept | **cavity error** (scan stopped) | RMS 0.04 MHz, drift −0.005 MHz/min (digitised) |
| **2025-07-18 02:37** | **24 min** | not recorded | **in campaign, mid-acquisition.** StdDev 100 kHz, min-to-max 2 MHz over the whole record |
| **2025-07-18 17:03** | **8.5 min** | — | **~4.35 MHz/min avg**, **in campaign**, a settling tail (local slope 9.0 → 2.4 MHz/min) |
| 2025-07-23 | 3 h 30 min | — | −0.17 MHz/min |

<img src="apparatus/2025-06-11_wavemeter_drift_23min.jpg" width="49%" alt="WLM LongTerm 23-minute record, 2025-06-11 22:52"> <img src="apparatus/2025-06-11_wavemeter_drift_53min.jpg" width="49%" alt="WLM LongTerm 53-minute two-regime record, 2025-06-11 23:22">

*The two 2025-06-11 records (22:52 and 23:22): scan-modulated bands whose envelope drifts at ±0.19 MHz/min with the
reference cavity locked.*

<img src="apparatus/2025-07-18_wavemeter_relock_settling.jpg" width="80%" alt="WLM LongTerm settling record, 2025-07-18 17:03, the post-break re-lock transient, with StdDev 100 kHz in the settled tail">

*The later in-campaign record (17:03, 2025-07-18), eighteen minutes before the 90 °C dwell resumed: the re-lock
transient after the daytime break, settling toward the 100 kHz short-term StdDev in the statistics panel. It is not
the drift during acquisition.*

**The 2025-06-11 record, digitised.** `scripts/run_wavemeter_reconstruction.py` extracts the trace from the photograph
and calibrates it against the plot's own ticks. The record is a sawtooth: between re-locks the servo holds the laser
to a reference that is still settling thermally, so the frequency ramps through each interval, and each re-lock ends
the ramp with a step about 2.6 s long. About ten re-locks occur, one every five to seven minutes, and the fitted ramps
fall from −8.9 to −0.4 MHz/min across the record as the reference settles. With the steps and the ramps removed, the
laser motion that remains is
[0.620](../results/wavemeter_reconstruction.csv "ref:wavemeter_reconstruction:settled_noise_floor:2025-06-11") ±
[0.027](../results/wavemeter_reconstruction.csv "ref:wavemeter_reconstruction:settled_noise_floor:2025-06-11:err")
MHz ([`results/wavemeter_reconstruction.csv`](../results/wavemeter_reconstruction.csv)). The 2025-06-12 photograph of the cavity scan is digitised the
same way (`scripts/run_cavity_scan.py`): its eight narrow spikes are the four hyperfine lines crossed once per sweep
direction, and their up-sweep areas rank in the order the ground-state populations predict.

**What the records say together.** After a tuning change the laser settles through tens of GHz over about 1.5 h.
Thermally settled, it drifts at 0.4 to 1.0 MHz/min on the etalon lock alone and at about 0.2 MHz/min with the reference
cavity added, with a sign that varies between sessions. With the scan stopped by a cavity error it can sit still at tens
of kHz RMS for minutes. The campaign ran with the reference cavity locked, so the settled expectation is about
0.2 MHz/min, and `constants.DRIFT_RATE_LASER_HZ_PER_MIN` (4 MHz/min) is an envelope that bounds every record here.

**The campaign's own drift, from its data.** `scripts/run_drift_settling.py` differences block positions against the
recovered acquisition clock, which the 4 July session's embedded trigger times validate to a few seconds. The held-lock
drift is bounded at about 0.02 MHz/min on the laser axis across the five-hour power session. What settles is the
re-centring: a transient restarted at every re-lock, about 4.4 MHz on the laser axis decaying over about 97 min, which
matches the two-hour thermal settle of the etalon. Within a block, the positions show no trend with repeat index, so a
median five-repeat block spans less than about 70 s, a prediction made before the timestamps were recovered and passed
at a median of 34 s.

*Nothing on this page changes a result. It records what the measurement was made with, which facts are verified, and
which are inherited assumptions still to be checked.*

