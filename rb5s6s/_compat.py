"""Compatibility layer for numpy versions with and without np.trapezoid."""

import numpy as np

trapezoid = getattr(np, "trapezoid", None) or np.trapz
