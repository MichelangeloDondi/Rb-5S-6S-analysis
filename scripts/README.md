# Scripts

The scripts behind the main tables and Figures 1 and 3 of the README. Those that read raw traces need data that is not
included.

| module | what it does |
|---|---|
| `make_fig0_spectrum.py` | A representative fitted line of the 2025 data: one condition fitted again end to end and drawn with its residuals. |
| `make_fig_identifiability.py` | Figure 3 of the README: what each added measurement would identify, drawn from the full study's assessment. |
| `run_beta_self.py` | Collisional self-broadening beta_self, and the checks of what could mimic it. |
| `run_beta_self_theory.py` | The theory self-broadening coefficient of the 5S-6S line, with its budget. |
| `run_beta_self_waist_scan.py` | The self-broadening at each assumed waist, one quantity per row, re-filed from the joint dataset fit. |
| `run_cavity_scan.py` | Integrates the digitized 2025-06-12 cavity-scan record into results/cavity_scan_integrals.csv: the eight spike integrals, the ramp apex and the two up-sweep ratios. |
| `run_digitiser_scale.py` | The oscilloscope's vertical scale, recovered from the traces themselves. |
| `run_drift_settling.py` | The lock disturbance vs time, from the recovered clock. |
| `run_global_dataset_fit.py` | The global dataset fit, every canonical trace, one likelihood. |
| `run_linefit.py` | Joint line fit of every canonical condition with the modulator off, from the raw traces through the noise model and the frequency ruler. |
| `run_noise.py` | The noise model of every canonical condition with the modulator off. |
| `run_polarizability.py` | Dynamic polarizabilities of 5S/6S, the independent Delta_alpha recompute, and the 5S-6S magic wavelengths. |
| `run_polarizability_deep.py` | The differential polarizability at the drive, explicit to 40P with the remainder and the continuum, with the quadrupole and magnetic-dipole channels bounded and every uncertainty propagated. |
| `run_qc.py` | Quality-control metrics for every trace in the manifest, with each trace's z-scores against its siblings, written to results/qc_metrics.csv. |
| `run_quantisation_check.py` | Is the digitizer's quantization step below the analog noise? |
| `run_ruler.py` | Calibrates the frequency axis from every block of modulator sidebands. |
| `run_stark_joint.py` | The joint Stark fit, every lineshape from every session, one kappa. |
| `run_wavemeter_reconstruction.py` | Digitizes the 2025-06-11 wavemeter drift record from its photograph, because no long-term wavemeter log was saved. |
| `simulate_campaign.py` | Generate a campaign's worth of traces, as files, from one command. |
