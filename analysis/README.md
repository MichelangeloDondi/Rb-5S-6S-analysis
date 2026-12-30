# Analyzing the spectra of 2025 in seven steps

<p align="center">
  <img src="../figures/workflow.png" width="100%" alt="The seven steps of the analysis with their results and modules">
</p>

The steps run in numerical order, for example with `python analysis/6_polarizability.py`. Each step takes between one second and two minutes. The gray names are the modules of the library [`rb5s6s/`](../rb5s6s).

Each step reads the tables of the previous steps and writes its own table to [`results/`](../results), with the units in the column names. Existing tables are replaced. The environment variable `RB5S6S_RESULTS` selects another folder for the tables.

## Raw traces

Steps 1 to 3 require the raw traces, which are available on request. The environment variable `RB5S6S_TRACES` specifies their folder. A trace is a text file with two header lines and 2000 lines that contain the time in seconds and the signal in volts.

The [acquisition log](../data/acquisition_log.csv) lists the files. The column `peak` contains the last digits of the wavelength of a line: 4192 denotes 993.4192 nm. The column `kind` distinguishes line profiles from calibration sweeps with the modulator on, and `power_mW` is the power of the forward beam. The column `block` specifies whether a calibration was recorded before or after a power series.

## Figures

Each script in [`figures/`](../figures) draws the figure of the same name, and the option `--pdf` adds a version for print. The scripts `style.py`, `optics.py` and `layout.py` contain elements that several figures share. The figures `spectra`, `calibration` and `noise_and_signal` require the raw traces.
