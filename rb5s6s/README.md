# Spectroscopy analysis library

The modules of the `rb5s6s` package.

| module | what it does |
|---|---|
| `_compat.py` | Compatibility layer for numpy versions with and without np.trapezoid. |
| `amplitudes.py` | Peak areas and the degeneracy law. |
| `api.py` | Entry point of the package: fits one trace and returns its linewidth. Every width is on the transition frequency axis, which is twice the laser frequency axis. |
| `beam_field.py` | Field of the drive beam near the focus: a Gaussian of radius w_in, hard-clipped by the EOM's bore, focused by the drive lens, and (for M2 > 1) an incoherent mode mixture, propagated by the paraxial Fresnel (Collins) diffraction integral throughout the focal region. |
| `beta.py` | Global collisional-self-broadening fit beta_self. |
| `blackbody.py` | Blackbody radiation as a limit on the cell temperature of a campaign. |
| `bloch_full.py` | The full-model Monte Carlo line: a per-atom four-level optical-Bloch integration along each atom's chord through a focused, retro-reflected beam. |
| `cascade.py` | Hyperfine populations under repeated excitation, and the depletion caused by the decay cascade. |
| `cavity_scan.py` | The 2025-06-12 cavity-scan photograph, read through its digitization: the cavity ramp and the four hyperfine components crossed in each sweep direction. |
| `code_digest.py` | Digest of the code of a set of package modules, used as a cache key. |
| `config.py` | Tunable analysis parameters and paths. |
| `constants.py` | Physical constants and fixed apparatus parameters. |
| `cooperative.py` | Two-atom (cooperative) two-photon channels, and the sublevel satellites they open, which are forbidden for a single atom. |
| `coulomb_approx.py` | Coulomb-approximation radial integrals for the Rb ns-n'p and ns-n'd channels, calibrated on the 6s-8p pair. The step from the 6s-7p pair gives the spread, and the other known elements are checks. |
| `coverage.py` | Injection-recovery coverage of the collisional bound. |
| `density.py` | Rb vapor number density vs temperature. |
| `detection.py` | The decay branch that the experiment collects, and its consequences for the signal and for radiation trapping. |
| `fiber.py` | The nanofiber configuration: refractive index of silica and the guided HE11 mode. |
| `fitutil.py` | Shared fit utilities. |
| `forecast.py` | The digital twin: synthetic traces of a planned experiment and the precision that their fit reaches. |
| `fringe_tail.py` | Fringe-tail Monte Carlo of the standing-wave AC-Stark ramp. |
| `fullmodel.py` | The full forward model for the joint maximum-likelihood fit across every trace. |
| `global_fit.py` | Hierarchical cross-peak + cross-temperature fit. |
| `hyperpolarizability.py` | Trap-design corrections at the 5S-6S magic crossings: the fourth-order (hyperpolarizability) differential shift, the vector shift under imperfect polarization, and trap-photon scattering. |
| `identifiability.py` | Identifiability of the width decomposition. |
| `ingest.py` | Trace loading and format validation. |
| `instruments.py` | The oscilloscopes as objects the twin can acquire with. |
| `kernel_validation.py` | Validation readings of the atom Monte Carlo and the depletion factor taken from its table. |
| `lever_crosscheck.py` | Cross-check of beta_self over the density range of the temperature series, limited by that range. |
| `linefit.py` | Joint lineshape fit per condition. |
| `lineshape.py` | Line-shape kernels (natural, collisional, laser, transit, light shift), the separable approximation, and the pieces the trajectory-resolved line builds on. |
| `model_compare.py` | Model comparison reported as a vector of evidence, with no single decision. |
| `model_potential.py` | A Numerov model-potential solver for rubidium: bound radial functions at the measured energies and energy-normalized continuum p waves, for the polarizability sums. |
| `model_registry.py` | One registry of which physical terms of the forward model each computation path (fit, Monte Carlo, twin) carries. |
| `modelform.py` | Model-form comparison: Voigt vs the Lehmann cusp. |
| `moment_coords.py` | Coordinates built from the windowed moments of the line (ratios and window derivatives), and the choice of which to use in a likelihood by the information each carries per bias measured on the twin. |
| `moments.py` | Windowed, self-centered moments of a line, converged to a tolerance and taken on the pedestal-subtracted trace. |
| `noise.py` | The empirical noise model sigma(V) of each condition, with the residual correlation that sets the fits' weights and error inflation. |
| `orientation.py` | The sweep direction of a trace as a latent sign, and the likelihood that carries it. |
| `platforms.py` | The platform layer: where the atoms are, in a vapor cell or near a nanofiber, and how the fluorescence is collected. |
| `pmfmt.py` | Format of a value with its uncertainty in a table cell. |
| `polarizability.py` | Dynamic scalar polarizabilities of Rb 5S1/2 and 6S1/2. |
| `polarization.py` | Effects of an imperfect polarization on this line. |
| `qc.py` | Per-trace objective quality metrics and the curation audit. |
| `ramp_transit.py` | Effect of atomic motion on the distribution of light shifts of the line. |
| `rate_model.py` | Time-resolved sweep-rate model, which replaces bracket averages with rate(t). |
| `reference_point.py` | The reference condition of the 2025 line and its widths, read from the tables. |
| `report.py` | Prints a bias only together with its uncertainty and the coverage of the error bar behind it. |
| `resolving.py` | Resolving power of an observable for the quantity that it is used to determine. |
| `ruler.py` | Frequency-axis calibration from the EOM sideband traces. |
| `sharing_bic.py` | Test of whether one sigma_laser shared across temperatures is statistically warranted. |
| `stark.py` | AC-Stark power-sweep analysis. |
| `transit_mc.py` | Transit-broadening lineshape by Monte Carlo. |
| `trim.py` | Residual-tail trimming. |
| `twin.py` | The digital twin: the trace that a named instrument would record, for the vapor cell or the nanofiber. |
| `twin_bloch.py` | Noiseless line of the digital twin from the full-model line, shared with the Monte Carlo. |
| `twin_volume.py` | Synthetic traces drawn from the atom-sampled line of volume_line.joint_spectrum, so that a fit is tested on traces generated independently of its own form. |
| `vanderwaals.py` | Van der Waals C6 for the 5S+6S asymptote, and the beta_self it implies. |
| `volume_line.py` | The joint per-path line: the atom sampler, the beam interface, the two-time correlation spectrum, and its fast tabulated form. |
| `windows.py` | The half-widths of the windows in which the moments of the line are taken, defined once. |
| `workers.py` | Number of worker processes that a script may use. |
