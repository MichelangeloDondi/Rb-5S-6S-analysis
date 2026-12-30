# Joint fit

The campaign of 2025 consists of 159 profiles. A joint fit describes all of them simultaneously. Properties common to several profiles are shared parameters, and properties that vary between sweeps are individual parameters.

<p align="center">
  <img src="../../figures/wiki_joint_fit.png" width="90%" alt="Parameters shared by the campaign, by the sweeps of one condition, and by none">
</p>

**Fig. 1. Shared and individual parameters.** *The campaign has one self-broadening coefficient and one width at zero density. Each of the 32 conditions of component, temperature and power has its own laser linewidth. Every sweep has its own height, center, background and frequency scale. An error of this scale that is common to the sweeps of a calibration block is not drawn.*

## Parameters shared between sweeps

A shared parameter corresponds to an assumption about the experiment. The self-broadening coefficient is a property of the atoms and is the same in every sweep (Fig. 1). The stability of the laser may vary from day to day, so its linewidth is free for each condition. The height of the line depends on the alignment and the power, so it is free in each sweep.

The assumption can be tested. With one laser linewidth for all conditions χ² increases by 268, so the laser was not equally stable. The coefficient changes by only 0.1 kHz per 10¹² cm⁻³.

## Comparison with separate fits

An alternative is a separate fit of each sweep, followed by an average of the results. In a weak sweep the height, the center and the width are then uncertain simultaneously, and the average is a poor estimate. In the joint fit a weak sweep contributes its information on the shared parameters, with the weight determined by its noise.

## Calibration uncertainties as fit parameters

The frequency scale of a sweep is known to better than 1%. This scale is also a parameter of the fit, together with a term in χ² that constrains it to its calibrated value. The fit thereby propagates the uncertainty of the calibration into the uncertainty of the result.

## Computation time

The fit has 50 shared parameters: the coefficient, the width at zero density, 32 laser linewidths and the frequency scales of 16 calibration blocks. Another 795 belong to single sweeps. The parameters of a sweep appear only in the equations of this sweep. They are eliminated first, sweep by sweep, and 50 equations remain. A fit of the complete campaign takes several seconds ([`fit.py`](../../rb5s6s/fit.py)).

## Example

The following program performs a joint fit of the simulated sweeps of one component at four temperatures:

```python
import numpy as np
from rb5s6s.campaign import fit_campaign
from rb5s6s.twin import Truth, settings_2025, simulate

settings = [s for s in settings_2025() if s.key[0] == "4192" and s.key[2] == 225]
truth = Truth()  # 5.8 kHz per 1e12 atoms per cm^3
campaign = simulate(settings, truth, np.random.default_rng(1))
fit = fit_campaign(campaign, truth.lines, density_law=True)
print(f"beta = {1e3 * fit['beta']:.1f} ± {1e3 * fit.error('beta'):.1f}")
```
