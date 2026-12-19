# Examples

- `synthetic_recovery.py`: the injection-recovery test of Fig. 2. It draws simulated repeats of one 2025 condition from the trajectory-resolved line with the measured noise model, fits them with the same model and compares the fitted widths with the injected ones. Run time about 25 seconds.
- `full_model_tour.py`: three modules of the line model run from a fresh clone without data: optical pumping between the hyperfine levels through the radiative cascade, the blackbody shift, and the comparison of model variants.
