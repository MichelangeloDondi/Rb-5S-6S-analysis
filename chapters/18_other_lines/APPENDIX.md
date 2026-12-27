# Appendix of chapter 18

## Rubidium near a nanofiber

**Data.** The points are those of Fig. 6 of the [paper](https://doi.org/10.1088/1361-6455/ac6bd4), recorded without the light that cools the atoms. The program reads them from the image in the source of [arXiv:2201.06000](https://arxiv.org/abs/2201.06000), and they are not part of this repository. One point lies behind another one and is missing. The power is the sum of both directions.

**Errors.** The error of a point is taken as 0.10 counts plus 4% of the signal, somewhat more than the scatter of neighboring points. The bars of the figure are 2.3 to 2.6 times longer, and the paper does not say what they show. They are about as long as the shot noise of a single one of the 20 repetitions, so the points should be several times more precise. With these bars as errors $Q$ is <!--v:nanofiber, ours, bars-->77<!--/v--> with the light shift calculated here, <!--v:nanofiber, none, bars-->153<!--/v--> without one and <!--v:nanofiber, opposite, bars-->278<!--/v--> with that of Orson et al., for the 138 bars that could be read.

**Model.** The atoms are at rest in the standing wave of two equal powers, and each has the steady population of a strongly driven level. The attraction of the glass shifts the line by $-\Delta C_3 / d^3$ at the distance $d$. The dipole elements of the [library](../../rb5s6s/nanofiber.py) give $\Delta C_3$ = 4.1 kHz µm³ for a flat surface. Atoms that would have to come out of the glass are missing. The nanofiber collects the light at 795 nm in proportion to its own field at the place of the atom. The motion of the atoms is left out, and at low power the measured lines are broader than calculated. $Q$ can have several minima. Every fit therefore starts from many points, also from the results of the fits with fewer dips and a lower limit of the power.

**Direction of the frequency axis.** The paper defines the detuning as twice the frequency of the laser minus that of the transition, and a vapor cell gives its zero. The tail at low power lies at lower frequency, as expected from the attraction of the glass. With a reversed axis $Q$ is <!--v:nanofiber, axis reversed-->1244 and 2237<!--/v--> for the two light shifts, so neither describes the lines.

**Power and polarization.** An earlier nanofiber of the group [transmitted](https://doi.org/10.1103/PhysRevResearch.2.033341) 30% of the light at 993 nm. If half of the losses in decibels came before the thin part, the power there was 1.8 times that at the output. This nanofiber may have been different. The polarization is not published. The values of the page are for equal linear polarizations. For crossed and for circular ones $Q$ is <!--v:nanofiber, ours, others-->648 and 644<!--/v--> with the light shift calculated here, <!--v:nanofiber, none, others-->1320 and 1553<!--/v--> without one and <!--v:nanofiber, opposite, others-->1818 and 2068<!--/v--> with that of Orson et al.

**Loss of atoms.** With one photon at 795 nm the authors saw the same two peaks and a second, smaller dip at negative detuning. The loss of atoms can therefore make the line asymmetric without a light shift. With a second dip of this kind $Q$ is <!--v:nanofiber, ours, second dip-->377<!--/v--> with the light shift calculated here, <!--v:nanofiber, none, second dip-->574<!--/v--> without one and <!--v:nanofiber, opposite, second dip-->1454<!--/v--> with that of Orson et al. If the power may reach six times that at the output, the lines fit best without a light shift, with a $Q$ of <!--v:nanofiber, none, second dip, free power-->347<!--/v--> against <!--v:nanofiber, ours, second dip, free power-->377<!--/v--> and <!--v:nanofiber, opposite, second dip, free power-->1454<!--/v-->. The opposite sign fails in all these cases.

**An earlier line.** The paper with the transmission also shows a line at 0.6 mW, whose tail lies on the right. Its zero is the peak of the line and no reference is shown, so it is not used here.

## Ytterbium and positronium

**Rules.** The conditions of both experiments are the published ones. Success and failure were defined before the comparison, and all comparisons are given here.

**Ytterbium, model.** With one photon the coupling follows the light field and the light shift its square. On a path with the transverse Doppler shift $\nu_D$ the field is $\mathcal{E}_0 \, e^{-(v^2 t^2 + z^2) / r_0^2} \cos(2 \pi \nu_D t + \phi)$. The radius $r_0$ = 127 µm follows from the mirrors of the cavity, and the speeds are those of an oven at 500 °C. The upper level lives [329 ns](https://doi.org/10.1103/PhysRevA.86.051404), and 35% of the atoms return to the ground level through 6s6p ³P₁. The authors measured the distribution of the transverse speeds but did not publish it. It has four free parameters here, a center with free width and form and broad wings.

**Ytterbium, checks.** The eight lines that the authors calculated are reproduced with rms differences below 2% of their height. The joint fit was repeated on 40 simulated copies of the three spectra. It returns the polarizability with a bias of 0.1 ± 0.3%, and the scatter agrees with the reported error.

**Ytterbium, errors.** Near the center the residuals scatter about twice as much as white noise, and the errors of the fit contain this factor. The error of −0.31 ± 0.02 also contains 5% from the published errors of the power and of the mirrors, and half of the difference between two forms of the distribution of the speeds. Other assumptions on the speed in the oven, the lifetime, the radius and the return of the atoms change the value by at most 0.01. A distribution without wings gives −0.33, and one with nine free numbers gives the same. If the scale of each frequency axis is free as well, the value is −0.29. Without the power most of the error comes from the strength of the transition, which is known to 5%.

**Ytterbium, moments.** Four moments of the orders 2, 1/2, −1/2 (even) and 1/2 (odd) were tried in windows of 36 and 9 MHz, which are wider in proportion to the width of the lines. With a distribution of the speeds without wings their $\chi^2$ was 151 for 8 degrees of freedom, because the second moment sees the wings. The $\chi^2$ of all samples fell by only 6% when the wings were added. The moments alone give −0.38 ± 0.03, two errors away from all samples. They were made for a line with one maximum.

**Positronium, model.** The coefficients of hydrogen are multiplied by 8. The program adds the ionization, the annihilation of the atoms after 142 ns and the relativistic Doppler effect. The published simulations of atoms with one speed are six pairs of tables. In four of them the mean of the excited atoms shows the Doppler effect alone, so these were calculated without the light shift, and they are compared with a calculation without it.

**Positronium, measured line.** With a free height, background and position the $\chi^2$ is 42 for 12 degrees of freedom, for this program and for the simulation of the authors. The published errors are therefore too small by a factor of 1.9. With this factor the line gives the time of the transit only to 25%.

**What these tests do not show.** Neither atom has a second ground level, and both experiments have no vapor. The tests therefore do not touch the hyperfine pumping, the trapped light and the collisions of the rubidium model.

## The asymmetry of the measured lines

A scan of the [published data](https://doi.org/10.5281/zenodo.15874385) (L. Maisenbacher et al., CC BY 4.0) has 30 frequencies. At each of them two detectors count the light of the atoms in 16 groups of speeds. A scan therefore holds 32 lines, recorded at the same time.

The authors compare the odd part of their fit residuals with their calculation in Extended Data Fig. 1 of the [paper](https://arxiv.org/abs/2602.14980). It agrees for the light force and, at another angle of the polarization, for the interference. The analysis below gives both a size with an error bar.

The data set contains the lines that the authors calculated with the light force. A Voigt profile is fitted to each of them. What it leaves has an even part $E(\nu)$ and an odd part $O(\nu)$ around the center. The odd part is at most one thousandth of the height.

Every measured line $c$ gets a Voigt profile of its own, with five free parameters, and a free size of the even part. The counts are

$$ N_c(\nu_j) = (1 + \epsilon_j + \eta_j s_c) \left[ V_c(\nu_j) + e_c E_c(\nu_j) + \kappa O_c(\nu_j) \right] . $$

The factor $\epsilon_j$ is the flux of the atoms at the point $j$, which changes by about 1%. The factor $\eta_j$ lets the slow atoms (large $s_c$) change differently from the fast ones, by about 0.5%. Both are common to the 32 lines. They are fitted with these sizes as prior knowledge, and the sizes follow from the likelihood of the scans. The size $\kappa$ of the odd part is common to all scans. The calculation of the authors is $\kappa = 1$.

The noise of the flux is ten times larger than the asymmetry, so the lines must be fitted together. It is the same for all 32 lines, while the light force is different for slow and fast atoms. The joint fit uses this difference. With independent lines the error bars would be too small by a factor of three to five.

In place of all samples the fit then uses three odd moments of the residual of each line, for example $\sum_j (N_{cj} - V_{cj}) (\nu_j - \nu_c)^k$ with $k$ = 3, 5 and 7 within 9 MHz. The covariance of these numbers contains the counts, the fitted parameters and the noise of the flux. The error of $\kappa$ grows by only 2%.

## Tests

Simulated scans with the light force alone give 0.96 ± 0.08 for the light force and 0.8 ± 1.3 for the interference. Simulated scans with the interference alone give −0.08 ± 0.08 and 1.2 ± 1.2. The two asymmetries are therefore well separated. The measured scans at 56.5° give 1.28 ± 0.37 for the light force and 0.27 ± 0.09 for the interference that belongs to 146.5°.

The interference should be about 20 times smaller at 56.5° than at 146.5°. An odd part of about 10⁻⁴ of the height thus remains there. It is common to all speeds and has no explanation here. The light force differs between the speeds and does not depend on it.

The scans belong to 73 cooling cycles of the apparatus. The light force from the single cycles scatters as its error bars say, with a reduced $\chi^2$ of 1.1.
