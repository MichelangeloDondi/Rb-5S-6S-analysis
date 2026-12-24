# Joint fit

The campaign of 2025 consists of 159 profiles. A joint fit describes all of them at once. What the profiles have in common is one parameter for all, and what differs from sweep to sweep is free in each.

<p align="center">
  <img src="../../figures/wiki_joint_fit.png" width="90%" alt="Parameters shared by the campaign, by the sweeps of one condition, and by none">
</p>

**Fig. 1. Shared and free parameters.** *The campaign has one self-broadening coefficient and one width at zero density. Each of the 32 conditions of component, temperature and power has its own laser linewidth. Every sweep has its own height, center, background and frequency scale. An error of this scale that is common to the sweeps of a calibration block is not drawn.*

## What is shared

To share a parameter is a statement about the experiment. The self-broadening coefficient is a property of the atoms and is the same in every sweep. The laser may be more stable on one day than on another, so its linewidth is free for each condition. The height of the line follows the alignment and the power, so it is free in each sweep.

The statement can be tested. With one laser linewidth for all conditions χ² grows by 268, so the laser was not equally stable. The coefficient changes by only 0.1 kHz per 10¹² cm⁻³.

## Comparison with separate fits

One could fit each sweep alone and average the results. In a weak sweep the height, the center and the width are then uncertain together, and the average gives a poor estimate. In the joint fit a weak sweep adds what it knows about the shared parameters, with the weight that its noise allows.

## Known errors as parameters

The frequency scale of a sweep is known to better than 1 percent. This scale is also a parameter of the fit, together with a term in χ² that holds it near its calibrated value. The fit then carries the error of the calibration into the error of the result.

## Speed

The fit has 50 shared parameters: the coefficient, the width at zero density, 32 laser linewidths and the frequency scales of 16 calibration blocks. Another 795 belong to single sweeps. The parameters of a sweep appear only in the equations of this sweep. They can be eliminated first, sweep by sweep, and 50 equations remain. A fit of the whole campaign takes a few seconds ([`fit.py`](../../rb5s6s/fit.py)).

## Example

A joint fit of the simulated sweeps of one component at four temperatures:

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
