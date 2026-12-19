"""Half-widths of the windows in which the moments of the line are taken."""
from __future__ import annotations

#: half-widths, in MHz, at which the Monte Carlo line is compared with the line model (scripts/run_kernel_mc.py)
VALIDATION: tuple[float, ...] = (1.0, 2.0, 5.0, 13.0)

#: default half-widths, in MHz, of the moment statistics of `rb5s6s.fullmodel`
FULL_MODEL: tuple[float, ...] = (3.25, 6.0, 12.0)
