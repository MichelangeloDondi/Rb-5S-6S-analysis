# The joint fit

This page answers whether repeated measurements of one quantity should be fitted together with the physics shared, or
fitted separately and averaged.

## Definition

When an experiment records the same quantity several times, the repeats can be fitted one at a time and averaged, or
fitted together with the physics shared and the nuisances free. The second is a joint fit, and the two are not the same
operation.

The structure is the useful part. A shared parameter is one the repeats genuinely have in common, typically the physics:
a linewidth, a cross-section, a shift coefficient. A per-trace parameter is one that legitimately differs between
repeats, such as an amplitude that follows the detector gain, a center that follows drift, or a baseline that follows the
background at the time. All are fitted at once, by minimizing one objective over the whole dataset.

The gain is that every repeat contributes to the shared parameter with its full weight, while what drifted is absorbed
where it belongs. For a model linear in its parameters with Gaussian noise, the inverse-variance average of separate fits
equals the joint fit. For a nonlinear model, or at low signal-to-noise ratio, it does not: each separate fit pays for its
own nuisances with its own degrees of freedom. Its estimate can be biased or its error bar misleading, and information
about the shared quantity is lost before the averaging starts.

Deciding at which level to share is where the physics enters, and it is a modeling choice, not a technical one. Sharing
across repeats taken minutes apart is usually safe. Sharing across conditions recorded hours apart asserts that the
quantity did not change in between, and that assertion is the substance of the fit.

## The problem it addresses

It makes drifting data usable. If an instrument wanders between repeats but the physics does not, a joint fit puts the
wander in the per-trace parameters and keeps the physics in the shared ones.

## Application in this repository

The widths are extracted this way everywhere. [`linefit.fit_condition`](../../rb5s6s/linefit.py) fits the repeats of one
condition jointly. The 2025 laser drifted and the detector gain wandered, so the line shape is shared while the
amplitude, the center and a tilted baseline are free for each trace.

![One of the four hyperfine-resolved 5S-6S lines at 130 C and 225 mW, with the fitted line and its residuals](../../figures/fig0_spectrum.png)

**Fig. 1.** One of five repeats of the ⁸⁵Rb F = 3 → F′ = 3 component at 130 °C and 225 mW, fitted jointly with the other
four. The fit gives a total width of 5.310 ± 0.021 MHz and a collisional width of 0.226 ± 0.013 MHz at the adopted
43 µm waist, at a reduced χ² of 1.04 ([README](../../README.md)). The residuals are in units of the noise law measured on the bench.

The sharing continues upward, and each level is a physical claim. In
[`global_fit.fit_global`](../../rb5s6s/global_fit.py) the laser width is shared per temperature across the four
hyperfine lines by default, which asserts that the laser did not change while one temperature was recorded. A second
option frees it for each line and temperature, so the assertion can be tested. The self-broadening coefficient is shared
per isotope, not globally, so the two isotopes can be compared instead of assumed equal. On the line built atom by atom
the transit width is not fitted at all: it follows from the waist and the temperature.
[`scripts/run_global_dataset_fit.py`](../../scripts/run_global_dataset_fit.py) fits every canonical trace in one
likelihood ([methods](../METHODS.md#the-self-broadening-of-the-5s-6s-line)).

## Failure modes

**Over-sharing** is the characteristic failure of joint fitting. A large shared fit returns a small formal error, and if
the shared quantity varied between the blocks it was shared across, that variation is absorbed by whichever parameter
can imitate it. The result is a confident number that reflects instrument drift, not physics. Sharing the laser width
across blocks recorded hours apart, in a session where the laser was drifting, is exactly this failure.

**A shared parameter with a hidden dependency** is a second form of over-sharing, and a quieter one. Over-sharing a
drifting laser width is caught eventually, because the width has an independently known scale. This one is not, because
nothing in the fit is out of range. Suppose the shared quantity scales as one over the square of a beam radius, and the
groups were recorded at different, unlogged focus settings. Each group then has its own true value of the shared
parameter, and the fit returns an average of them with a small formal error. No per-trace audit or goodness of fit
reports anything, because every group is fitted well by its own free offset and gain.

The test is mechanical, not statistical. Write down what the shared parameter depends on and list the ways the groups
differ. Then look for a dependency that appears in the first list, differs between groups, and has no nuisance opposite
it in the model.

**Correlated data.** A joint fit assumes that the repeats contribute independent information, and repeats that share a
systematic do not. Within one trace, neighboring samples are correlated too, and the effective number of independent
samples is the number of points over the correlation time ([`forecast.n_eff`](../../rb5s6s/forecast.py)). This matters
for the error bars and for any information criterion computed from the same fit.

**A local optimum hidden by the total.** Adding traces grows the parameter vector, and a fit with many per-trace
nuisances can converge where one trace's parameters land somewhere unphysical while the shared value compensates. A
per-trace residual audit catches this and a global goodness of fit does not, because a joint fit must be good for every
trace, not merely on average.

**Expecting sharing to break a degeneracy.** If every repeat carries the same degenerate pair, sharing improves the
precision of the degenerate combination and leaves the split as poorly determined as before. That is the subject of
[identifiability](identifiability.md).

**Counting one trace twice.** A trace's residuals and its moments carry the same data, so adding both as independent
terms of one likelihood narrows every interval for nothing. Use one of them, let the twin supply their covariance, or
keep the two estimates apart and read their disagreement.

## Try it

Four drifted repeats of one line, fitted separately and then jointly with a single shared width. The joint estimate is
not the average of the others.

```python
import numpy as np
from scipy.optimize import least_squares

rng = np.random.default_rng(7)
x = np.linspace(-8, 8, 400)
w_true, offs = 2.0, [-1.2, -0.4, 0.5, 1.1]
traces = [1 / (1 + ((x - o) / w_true) ** 2)
          + 0.15 * rng.standard_normal(x.size) for o in offs]
lor = lambda a, c, w: a / (1 + ((x - c) / w) ** 2)

alone = [abs(least_squares(lambda p, y=y: lor(p[0], p[1], abs(p[2])) - y,
                           [1, 0, 1.5]).x[2]) for y in traces]
joint = abs(least_squares(
    lambda p: np.concatenate([lor(p[1 + 2 * i], p[2 + 2 * i], abs(p[0])) - y
                              for i, y in enumerate(traces)]),
    [1.5] + [1.0, 0.0] * len(traces)).x[0])
print("fitted alone: " + ", ".join(f"{v:.3f}" for v in alone))
print(f"fitted jointly: {joint:.3f}   truth: {w_true}")
```

## Further reading

- A. Gelman and J. Hill, *Data Analysis Using Regression and Multilevel/Hierarchical Models* (Cambridge University Press,
  2006), for the shared and free structure in its general form.
- [Identifiability](identifiability.md), for what a joint fit cannot fix.
- [The digital twin](the-digital-twin.md), for testing a joint fit on traces with a known truth before it meets data.
