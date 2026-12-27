# Analysis

<p align="center">
  <img src="../figures/workflow.png" width="100%" alt="The seven steps of the analysis with their results and modules">
</p>

The steps run in the order of their numbers, for example with `python analysis/6_polarizability.py`. Each takes between a second and two minutes. The gray names are the modules of the library [`rb5s6s/`](../rb5s6s).

Each step reads the tables of the earlier ones and writes its own to [`results/`](../results), with the units in the column names. It replaces the tables that are there. The environment variable `RB5S6S_RESULTS` gives another folder for them.

## Raw traces

Steps 1 to 3 need the raw traces, which are available on request. The environment variable `RB5S6S_TRACES` gives their folder. A trace is a text file with two header lines and 2000 lines with the time in seconds and the signal in volts.

The [acquisition log](../data/acquisition_log.csv) lists the files. A `peak` is named by the last digits of its wavelength: 4192 stands for 993.4192 nm. The `kind` is a line profile or a calibration sweep with the modulator on, and `power_mW` is the power of the forward beam. The `block` tells whether a calibration was recorded before or after a power series.

## Figures

Each script in [`figures/`](../figures) draws the figure of the same name, and with the option `--pdf` also a version for print. The scripts `style.py`, `optics.py` and `layout.py` contain parts that several figures share. The figures `spectra`, `calibration` and `noise_and_signal` need the raw traces.
