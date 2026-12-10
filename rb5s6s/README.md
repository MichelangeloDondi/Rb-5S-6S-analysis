# The library

The modules of the `rb5s6s` package.

| module | what it does |
|---|---|
| `amplitudes.py` | Peak areas and the degeneracy law. |
| `api.py` | The supported entry point: a trace in, a linewidth out. Every width is on the transition axis, twice the laser axis. |
| `beam_field.py` | The drive beam's real field near the focus: a Gaussian of radius w_in, hard-clipped by the EOM's bore, focused by the drive lens, and (for M2 > 1) an incoherent mode mixture, propagated by the paraxial Fresnel (Collins) diffraction integral into the whole focal region, not only the focal plane. |
| `beta.py` | Global collisional-self-broadening fit beta_self. |
| `blackbody.py` | Blackbody radiation as a campaign boundary: how hot the cell may run. |
| `bloch_full.py` | The full-model Monte Carlo line: a per-atom four-level optical-Bloch integration along each atom's chord through a focused, retro-reflected beam. |
| `cascade.py` | Hyperfine populations under repeated excitation: the cascade and what it depletes. |
| `cavity_scan.py` | The 2025-06-12 cavity-scan photograph, read through its digitization: the cavity ramp and the four hyperfine components crossed in each sweep direction. |
| `config.py` | Tunable analysis parameters and paths. |
| `constants.py` | Physical constants and fixed apparatus parameters. |
| `cooperative.py` | Two-atom (cooperative) two-photon channels, and the sublevel satellites they open that a single atom must refuse. |
| `coulomb_approx.py` | Coulomb-approximation radial integrals for Rb ns-n'p and ns-n'd channels, calibrated on the held 6s-8p pair with the step from the 6s-7p pair as its spread, every other held element a check on the class. |
| `coverage.py` | Injection-recovery coverage of the collisional bound. |
| `density.py` | Rb vapor number density vs temperature. |
| `detection.py` | Which decay branch the experiment collects, and what that choice costs. |
| `fibre.py` | The fiber twin, minimal first. |
| `fitutil.py` | Shared fit utilities. |
| `forecast.py` | The digital twin: simulate the experiment you have not built, then read its precision. |
| `fringe_tail.py` | Fringe-tail Monte Carlo of the standing-wave AC-Stark ramp. |
| `fullmodel.py` | The full forward model for the joint maximum-likelihood fit across every trace. |
| `global_fit.py` | Hierarchical cross-peak + cross-temperature fit. |
| `hyperpolarizability.py` | Trap-design corrections at the 5S-6S magic crossings: the fourth-order (hyperpolarizability) differential shift, the vector shift under imperfect polarization, and trap-photon scattering. |
| `identifiability.py` | Identifiability of the width decomposition. |
| `ingest.py` | Trace loading and format validation. |
| `instruments.py` | The oscilloscopes as objects the twin can acquire with. |
| `kernel_gate.py` | A node of the full model is used only after its Monte Carlo agrees with it. |
| `ladder_gate.py` | The real traces are read only after the estimator has passed on synthetic traces at increasing noise. |
| `lever_crosscheck.py` | Lever cross-check for beta_self, a lever-limited cross-check, not the headline. |
| `linefit.py` | Joint lineshape fit per condition. |
| `lineshape.py` | Line-shape kernels (natural, collisional, laser, transit, light shift), the separable approximation, and the pieces the atom-by-atom line builds on. |
| `model_compare.py` | Model comparison as an evidence vector, never as a verdict. |
| `model_ladder.py` | Nested model ladder: is each physical component statistically warranted? |
| `model_potential.py` | A Numerov model-potential solver for rubidium: bound radial functions at the measured energies and energy-normalized continuum p waves, for the polarizability sums. |
| `model_registry.py` | One registry of which physical terms of the forward model each computation path (fit, Monte Carlo, twin) carries. |
| `modelform.py` | Model-form comparison: Voigt vs the Lehmann cusp. |
| `moment_coords.py` | Coordinates built from the windowed moments of the line (ratios and window derivatives), and the choice of which to use in a likelihood by the information each carries per bias measured on the twin. |
| `moments.py` | Windowed, self-centered moments of a line, converged to a tolerance and taken on the pedestal-subtracted trace. |
| `noise.py` | The empirical noise law sigma(V) of each condition, with the residual correlation that sets the fits' weights and error inflation. |
| `orientation.py` | The sweep direction of a trace as a latent sign, and the likelihood that carries it. |
| `platforms.py` | Where the atoms are, and how the signal leaves: the platform layer. |
| `pmfmt.py` | One place for the value-uncertainty cell format. |
| `polarisation.py` | What an imperfect polarization does to this line, and what it cannot do. |
| `polarizability.py` | Dynamic scalar polarizabilities of Rb 5S1/2 and 6S1/2. |
| `qc.py` | Per-trace objective quality metrics and the curation audit. |
| `ramp_transit.py` | Does atomic motion wash out the AC-Stark ramp? |
| `rate_model.py` | Time-resolved sweep-rate model, which replaces bracket averages with rate(t). |
| `reference_point.py` | The reference condition of the 2025 line and its widths, derived from the tables, never typed. |
| `report.py` | Prints a bias only together with its uncertainty and the coverage of the error bar behind it. |
| `resolving.py` | Resolving power: can an observable answer the question being asked of it? |
| `ruler.py` | Frequency-axis calibration from EOM ruler traces. |
| `scenario.py` | The campaign scenario: every knob of a session, loadable, refusing nonsense. |
| `sharing_bic.py` | Is the per-T sigma_laser sharing statistically warranted? |
| `stark.py` | AC-Stark power-sweep analysis. |
| `transit_mc.py` | Transit-broadening lineshape by Monte Carlo. |
| `trim.py` | Residual-tail trimming. |
| `twin.py` | The digital twin: what an instrument would record, for either platform. |
| `twin_bias.py` | The twin's bias on a windowed statistic, read from the window surface and never interpolated. |
| `twin_bloch.py` | The twin's clean line from the full-model line: one path for the twin and the Monte Carlo. |
| `twin_volume.py` | Synthetic traces drawn from the atom-sampled line of volume_line.joint_spectrum, so that a fit is tested against a world built independently of its own form. |
| `vanderwaals.py` | Van der Waals C6 for the 5S+6S asymptote, and the beta_self it implies. |
| `volume_line.py` | The non-convolving joint per-path line: the atom sampler, the beam interface, the two-time correlation spectrum, and its fast tabulated form. |
| `windows.py` | The half-widths of the windows in which the moments of the line are taken, defined once. |
| `workers.py` | How many worker processes a producer may use, read in one place. |
