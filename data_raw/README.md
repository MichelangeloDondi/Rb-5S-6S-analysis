# Raw data

The raw oscilloscope traces of the 2025 campaign are not included. `MANIFEST.csv` lists every file of the campaign
with its checksum and condition. For the excluded files it also gives the reason.

The scripts read the traces from the folders `data_raw/p_sweep`, `data_raw/t_sweep`, `data_raw/rulers_p`,
`data_raw/rulers_t`, `data_raw/excluded` and `data_raw/discarded`, with the file names of the manifest. The
oscilloscope did not store the acquisition time of a trace. The times were recovered from the modification times of the
files and are read from `data_recovered/CLOCK.csv`, which is not included either. `results/README.md` marks the scripts
that need these files.

The joint fit (`scripts/run_global_dataset_fit.py`) and the calibration of the session of 17 July
(`scripts/run_morning_ruler.py`) also read the traces of two sessions that the manifest does not list: 46 line traces
recorded with the LeCroy oscilloscope on 4 July 2025, and 26 line traces with their sideband traces recorded on the
morning of 17 July 2025 before the campaign. These traces are not public either. The environment variables
`RB5S6S_SESSION_20250704_DIR` and `RB5S6S_SESSION_20250717_DIR` give their folders
([`scripts/_sessions.py`](../scripts/_sessions.py)).

The traces of the campaign and of the two sessions, and the file of recovered times, are available from me on request.
