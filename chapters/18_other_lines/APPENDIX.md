# Appendix of chapter 18

## The asymmetry of the measured lines

A scan of the [published data](https://doi.org/10.5281/zenodo.15874385) (L. Maisenbacher et al., CC BY 4.0) has 30 frequencies. At each of them two detectors count the light of the atoms in 16 groups of speeds. A scan therefore holds 32 lines, recorded at the same time.

**What the authors show.** They compare the odd part of their fit residuals with their calculation in Extended Data Fig. 1 of the [paper](https://arxiv.org/abs/2602.14980). It agrees for the light force and, at another angle of the polarization, for the interference. The analysis below gives both a size with an error bar.

**Calculated part.** The data set contains the lines that the authors calculated with the light force. A Voigt profile is fitted to each of them. What it leaves has an even part $E(\nu)$ and an odd part $O(\nu)$ around the center. The odd part is at most one thousandth of the height.

**Measured part.** Every measured line $c$ gets a Voigt profile of its own, with five free parameters, and a free size of the even part. The counts are

$$ N_c(\nu_j) = (1 + \epsilon_j + \eta_j s_c) \left[ V_c(\nu_j) + e_c E_c(\nu_j) + \kappa O_c(\nu_j) \right] . $$

The factor $\epsilon_j$ is the flux of the atoms at the point $j$, which changes by about 1%. The factor $\eta_j$ lets the slow atoms (large $s_c$) change differently from the fast ones, by about 0.5%. Both are common to the 32 lines. They are fitted with these sizes as prior knowledge, and the sizes follow from the likelihood of the scans. The size $\kappa$ of the odd part is common to all scans. The calculation of the authors is $\kappa = 1$.

**Why the lines must be fitted together.** The noise of the flux is ten times larger than the asymmetry. It is the same for all 32 lines, while the light force is different for slow and fast atoms. The joint fit uses this difference. With independent lines the error bars would be too small by a factor of three to five.

**Moments.** In place of all samples, three odd moments of what the profile leaves are used for each line, for example $\sum_j (N_{cj} - V_{cj}) (\nu_j - \nu_c)^k$ with $k$ = 3, 5 and 7 within 9 MHz. The covariance of these numbers contains the counts, the fitted parameters and the noise of the flux. The error of $\kappa$ grows by only 2%.

## Tests

| test | light force | interference |
|:--|--:|--:|
| simulated scans with the light force alone | 0.96 ± 0.08 | 0.8 ± 1.3 |
| simulated scans with the interference alone | −0.08 ± 0.08 | 1.2 ± 1.2 |
| scans at 56.5° with the interference of 146.5° | 1.28 ± 0.37 | 0.27 ± 0.09 |

The interference should be about 20 times smaller at 56.5° than at 146.5°. The last row shows that an odd part of about 10⁻⁴ of the height remains there. It is common to all speeds and has no explanation here. The light force differs between the speeds and does not depend on it.

The scans belong to 73 cooling cycles of the apparatus. The light force from the single cycles scatters as its error bars say, with a reduced $\chi^2$ of 1.1.
