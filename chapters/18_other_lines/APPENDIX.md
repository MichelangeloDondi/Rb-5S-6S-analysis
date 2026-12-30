# Appendix 18. Data, models and uncertainties of the tests

## Rubidium near a nanofiber

**Data.** The points are those of Fig. 6 of the [paper](https://doi.org/10.1088/1361-6455/ac6bd4), recorded without the cooling light. The program reads them from the image in the source of [arXiv:2201.06000](https://arxiv.org/abs/2201.06000), and they are not part of this repository. One point is hidden behind another one and is therefore absent. The power is the sum of both directions.

**Uncertainties.** The uncertainty of a point is taken as 0.10 counts plus 4% of the signal, slightly more than the scatter of neighboring points. The bars of the figure are 2.3 to 2.6 times longer, and the paper does not define them. They are about as long as the shot noise of a single one of the 20 repetitions, so the points should be several times more precise. With these bars as uncertainties $Q$ is <!--v:nanofiber, ours, bars-->77<!--/v--> with the light shift calculated here, <!--v:nanofiber, none, bars-->153<!--/v--> without a light shift and <!--v:nanofiber, opposite, bars-->278<!--/v--> with that of Orson et al., for the 138 bars that could be read.

**Model.** The atoms are at rest in the standing wave of two equal powers, and each has the steady-state population of a strongly driven level. The van der Waals interaction with the surface shifts the line by $-\Delta C_3 / d^3$ at the distance $d$. The dipole matrix elements of the [library](../../rb5s6s/nanofiber.py) give $\Delta C_3$ = 4.1 kHz µm³ for a flat surface. Atoms that would have to originate from the silica are excluded. The nanofiber collects the light at 795 nm in proportion to its own field at the position of the atom. The motion of the atoms is neglected, and at low power the measured lines are broader than calculated. $Q$ can have several minima. Every fit therefore starts from many points, including the results of the fits with fewer dips and a lower limit of the power.

**Direction of the frequency axis.** The paper defines the detuning as twice the frequency of the laser minus that of the transition, and a vapor cell determines its zero. The tail at low power lies at lower frequency, as expected from the van der Waals interaction. With a reversed axis $Q$ is <!--v:nanofiber, axis reversed-->1244 and 2237<!--/v--> for the two light shifts, so neither describes the lines.

**Power and polarization.** An earlier nanofiber of the group [transmitted](https://doi.org/10.1103/PhysRevResearch.2.033341) 30% of the light at 993 nm. If half of the losses in decibels occurred before the waist of the nanofiber, the power at the waist was 1.8 times that at the output. The present nanofiber may have been different. The polarization is not published. The values of the chapter apply to equal linear polarizations. For crossed and for circular polarizations $Q$ is <!--v:nanofiber, ours, others-->648 and 644<!--/v--> with the light shift calculated here, <!--v:nanofiber, none, others-->1320 and 1553<!--/v--> without a light shift and <!--v:nanofiber, opposite, others-->1818 and 2068<!--/v--> with that of Orson et al.

**Loss of atoms.** With one photon at 795 nm the authors observed the same two maxima and a second, smaller dip at negative detuning. The loss of atoms can therefore cause an asymmetry without a light shift. With a second dip of this kind $Q$ is <!--v:nanofiber, ours, second dip-->377<!--/v--> with the light shift calculated here, <!--v:nanofiber, none, second dip-->574<!--/v--> without a light shift and <!--v:nanofiber, opposite, second dip-->1454<!--/v--> with that of Orson et al. If the power may reach six times that at the output, the best description has no light shift, with $Q$ = <!--v:nanofiber, none, second dip, free power-->347<!--/v--> compared with <!--v:nanofiber, ours, second dip, free power-->377<!--/v--> and <!--v:nanofiber, opposite, second dip, free power-->1454<!--/v-->. The opposite sign does not describe the data in any of these cases.

**Earlier spectrum.** The paper that reports the transmission also contains a spectrum at 0.6 mW, whose tail lies at positive detuning. Its zero is the maximum of the line and no reference is shown, so it is not used here.

## Ytterbium and positronium

**Rules.** The conditions of both experiments are the published ones. The criteria of success and failure were defined before the comparison, and all comparisons are reported here.

**Ytterbium, model.** For one photon the Rabi frequency is proportional to the light field and the light shift to its square. On a trajectory with the transverse Doppler shift $\nu_D$ the field is $\mathcal{E}_0 \, e^{-(v^2 t^2 + z^2) / r_0^2} \cos(2 \pi \nu_D t + \phi)$. The radius $r_0$ = 127 µm follows from the mirrors of the cavity, and the velocities are those of an oven at 500 °C. The lifetime of the upper level is [329 ns](https://doi.org/10.1103/PhysRevA.86.051404), and 35% of the atoms return to the ground level through 6s6p ³P₁. The authors measured the distribution of the transverse velocities but did not publish it. It has four free parameters here, a center with free width and form and broad wings.

**Ytterbium, verification.** The eight lines that the authors calculated are reproduced with rms differences below 2% of their height. The joint fit was repeated on 40 simulated copies of the three spectra. It returns the polarizability with a bias of 0.1 ± 0.3%, and the scatter agrees with the reported uncertainty.

**Ytterbium, uncertainties.** Near the center the residuals scatter about twice as much as white noise, and the uncertainties of the fit contain this factor. The uncertainty of −0.31 ± 0.02 also contains 5% from the published uncertainties of the power and of the mirrors, and half of the difference between two forms of the velocity distribution. Other assumptions on the velocity in the oven, the lifetime, the radius and the return of the atoms change the value by at most 0.01. A distribution without wings gives −0.33, and one with nine free parameters gives the same. If the scale of each frequency axis is free as well, the value is −0.29. Without the power most of the uncertainty originates from the transition strength, which is known to 5%.

**Ytterbium, moments.** Four moments of the orders 2, 1/2, −1/2 (even) and 1/2 (odd) were tested in windows of 36 and 9 MHz, which are wider in proportion to the width of the lines. With a velocity distribution without wings their $\chi^2$ was 151 for 8 degrees of freedom, because the second moment is sensitive to the wings. The $\chi^2$ of all samples decreased by only 6% when the wings were added. The moments alone give −0.38 ± 0.03, which differs by two uncertainties from the result of all samples. They were designed for a line with one maximum.

**Positronium, model.** The coefficients of hydrogen are multiplied by 8. The program adds the ionization, the annihilation of the atoms after 142 ns and the relativistic Doppler effect. The published simulations of atoms with a single velocity consist of six pairs of tables. In four of them the mean of the excited atoms shows the Doppler effect alone, so these were calculated without the light shift, and they are compared with a calculation without it.

**Positronium, measured line.** With a free height, background and position the $\chi^2$ is 42 for 12 degrees of freedom, for this program and for the simulation of the authors. The published uncertainties are therefore too small by a factor of 1.9. With this factor the line determines the transit time only to 25%.

**Limits of these tests.** Neither atom has a second ground level, and both experiments use no vapor. The tests therefore do not concern the hyperfine pumping, the radiation trapping and the collisions of the rubidium model.

## Asymmetry of the hydrogen 2S-6P line

A scan of the [published data](https://doi.org/10.5281/zenodo.15874385) (L. Maisenbacher et al., CC BY 4.0) has 30 frequencies. At each of them two detectors count the fluorescence of the atoms in 16 velocity groups. A scan therefore contains 32 lines, recorded simultaneously.

The authors compare the odd part of their fit residuals with their calculation in Extended Data Fig. 1 of the [paper](https://arxiv.org/abs/2602.14980). It agrees for the light force and, at another angle of the polarization, for the interference. The analysis below determines the magnitude of both with an uncertainty.

The data set contains the lines that the authors calculated with the light force. A Voigt profile is fitted to each of them. The residual has an even part $E(\nu)$ and an odd part $O(\nu)$ around the center. The odd part is at most one thousandth of the height.

Every measured line $c$ has a Voigt profile of its own, with five free parameters, and a free magnitude of the even part. The counts are

$$ N_c(\nu_j) = (1 + \epsilon_j + \eta_j s_c) \left[ V_c(\nu_j) + e_c E_c(\nu_j) + \kappa O_c(\nu_j) \right] . $$

The factor $\epsilon_j$ is the variation of the atomic flux at the point $j$, about 1%. The factor $\eta_j$ allows a different variation of the slow atoms (large $s_c$) and the fast ones, by about 0.5%. Both are common to the 32 lines. They are fitted with these magnitudes as prior uncertainties, which follow from the likelihood of the scans. The magnitude $\kappa$ of the odd part is common to all scans. The calculation of the authors corresponds to $\kappa = 1$.

The noise of the flux is ten times larger than the asymmetry, so the lines must be fitted jointly. This noise is the same for all 32 lines, while the light force differs between slow and fast atoms. The joint fit uses this difference. For independent lines the uncertainties would be underestimated by a factor of three to five.

As an alternative to all samples the fit uses three odd moments of the residual of each line, for example $\sum_j (N_{cj} - V_{cj}) (\nu_j - \nu_c)^k$ with $k$ = 3, 5 and 7 within 9 MHz. The covariance of these moments contains the counts, the fitted parameters and the noise of the flux. The uncertainty of $\kappa$ increases by only 2%.

## Testing on simulated scans

Simulated scans with the light force alone yield 0.96 ± 0.08 for the light force and 0.8 ± 1.3 for the interference. Simulated scans with the interference alone yield −0.08 ± 0.08 and 1.2 ± 1.2. The two asymmetries are therefore well separated. The measured scans at 56.5° yield 1.28 ± 0.37 for the light force and 0.27 ± 0.09 for the interference that belongs to 146.5°.

The interference should be about 20 times smaller at 56.5° than at 146.5°. An odd part of about 10⁻⁴ of the height thus remains there. It is common to all velocities and has no explanation here. The light force differs between the velocities and does not depend on this residual.

The scans belong to 73 cooling cycles of the apparatus. The scatter of the light force between the individual cycles agrees with the reported uncertainties, with a reduced $\chi^2$ of 1.1.
