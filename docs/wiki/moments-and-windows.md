# Moments and windows

The moments of a line quantify its shape. The first moment is the mean, the second is a measure of the width, and the third is a measure of the asymmetry.

<p align="center">
  <img src="../../figures/wiki_moments.png" width="100%" alt="A line with a window and the weights of its first three moments, and the third moment against the light shift">
</p>

**Fig. 1. Line and weights of its moments.** *(a) Line at 225 mW with a window of 6 MHz on each side. The colored curves are the weights with which the signal enters each moment. (b) Third moment in this window against the light shift at the focus.*

## Definition of the moments

The signal $L(\nu)$ is treated as a distribution. The mean of the line and its moment of order n around this mean are

$$ \mu = \frac{\int \nu L(\nu) d\nu}{\int L(\nu) d\nu} , \qquad \mu_n = \frac{\int (\nu - \mu)^n L(\nu) d\nu}{\int L(\nu) d\nu} . $$

Even moments measure the width and the wings. Odd moments vanish for a symmetric line. The light shift in a focused beam makes the line asymmetric, so the third moment follows the light shift (Fig. 1b). An error of the laser frequency changes the mean and leaves the third moment unchanged, which makes the third moment suitable for a measurement of the light shift.

## Integration window

The wings of the line decrease only as $1/\nu^2$. The second moment therefore diverges with the range of the integral, and higher moments diverge faster. A measured sweep also has a finite range, and its wings contain mostly noise. The integral has to end at a specified distance from the center (Fig. 1a). This window belongs to the definition of the moment, and the same line in another window has different moments.

## Comparison of moments and fit

A fit compares every sample of the sweep with a model. It uses the complete information, which no set of moments can exceed. A small number of suitable moments approaches this precision. The center of each line and four moments determine the polarizability to <!--n:11:polarizability, four-->3.6%<!--/n-->, compared with <!--n:11:polarizability, every sample-->3.5%<!--/n--> for the fit. These four moments are generalized moments. Their weight functions are cosines and a sine of the detuning, whereas ordinary moments use its powers.

Moments have further advantages. Their calculation requires no model, they respond differently to different perturbations, and a comparison of many moments reveals a missing term of the model. [Chapter 11](../../chapters/11_shape/README.md) compares fourteen families of such statistics.

## Examples

The following program calculates the third moment of the line in the window of Fig. 1, for the calculated light shift and for half of it:

```python
import numpy as np
from rb5s6s.model import Line, Setting

line, x = Line(Setting()), np.linspace(-6, 6, 2001)
for share in (1.0, 0.5):
    center = 0.0
    for _ in range(20):  # the window follows the mean
        signal = line.evaluate(center + x, ["line"], alpha=share)["line"]
        center += (x @ signal) / signal.sum()
    print(f"{share}: mean {center:.3f} MHz, third moment {(x**3 @ signal) / signal.sum():.3f} MHz^3")
```

The function `read` extracts the center and the four generalized moments of a sweep without a fit of a line shape. The moments are independent of the height, the background and the position of the line:

```python
import numpy as np
from rb5s6s.model import Line, Setting
from rb5s6s.moments import FOUR, read

line, x = Line(Setting()), np.linspace(-25, 25, 1177)
for height, background, place in ((1.0, 0.0, 0.0), (3.0, 0.1, 0.4)):
    sweep = background + height * line.evaluate(x - place, ["line"])["line"]
    found = read(x, sweep, FOUR)
    print(f"center {found.center:.3f} MHz, moments {found.values.round(4)}")
```
