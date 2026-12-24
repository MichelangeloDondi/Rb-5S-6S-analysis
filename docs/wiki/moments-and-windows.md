# Moments and windows

A moment is one number that describes the shape of a line. The first moment is its mean, the second its width, the third its asymmetry.

<p align="center">
  <img src="../../figures/wiki_moments.png" width="100%" alt="A line with a window and the weights of its first three moments, and the third moment against the light shift">
</p>

**Fig. 1. A line and its moments.** *(a) The line at 225 mW with a window of 6 MHz on each side. The colored curves are the weights with which the signal enters each moment. (b) Third moment in this window against the light shift at the focus.*

## From a curve to a number

The signal $L(\nu)$ is used like a distribution. The mean of the line and its moment of order n around this mean are

$$ \mu = \frac{\int \nu L(\nu) d\nu}{\int L(\nu) d\nu} , \qquad \mu_n = \frac{\int (\nu - \mu)^n L(\nu) d\nu}{\int L(\nu) d\nu} . $$

Even moments measure the width and the wings. Odd ones vanish for a symmetric line. The light shift in a focused beam makes the line asymmetric, so the third moment follows the light shift (Fig. 1b). This is attractive because an error of the laser frequency moves the mean but not the third moment.

## Why a window

The line has wings that fall only as $1/\nu^2$. The second moment therefore never settles when the range of the integral grows, and higher moments are worse. A real sweep also ends somewhere, and its wings are mostly noise. The integral has to stop at a chosen distance from the center. This window belongs to the definition of the moment. The same line in another window has other moments.

## Moments or a fit

A fit compares every sample of the sweep with a model. It uses all the information, and no set of moments can do better. A few good ones come close. The center of each line and four moments give the polarizability to <!--n:11:polarizability, four-->3.6%<!--/n--> where the fit gives <!--n:11:polarizability, every sample-->3.4%<!--/n-->. These four are generalized moments. Their weights are cosines and a sine of the detuning in place of its powers.

Moments have other strengths. They need no model to be calculated, they react differently to different faults, and many of them side by side show a term that the model lacks. [Chapter 11](../../chapters/11_shape/README.md) compares fourteen families of such numbers.

## Example

The third moment of the line in the window of Fig. 1, for a calculated light shift and for half of it:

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

The function `read` takes the center and the four generalized moments from a sweep, without a fit of a line shape. The moments do not depend on the height, the background or the place of the line:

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
