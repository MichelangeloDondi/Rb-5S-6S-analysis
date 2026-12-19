"""Clean line of the digital twin from the full-model line: one path for the twin and the Monte
Carlo.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
from typing import Dict, List, Optional, Tuple

import numpy as np

from . import constants as K
from . import code_digest as _CD

__all__ = ["clean_line", "synthetic_traces", "code_digest", "cache_dir", "LINE_STEP_MHZ"]

#: Step of the line grid. The cubic spline that interpolates the line onto the trace axis is exact
#: on the grid and its error between nodes is fourth order in the step over the width, so 0.25 MHz
#: against a core of about 5 MHz is far below any noise level the twin draws (the tests compare
#: it with a direct solve on a finer axis).
LINE_STEP_MHZ = 0.25
#: modules whose edits do not change a line: they check a line and do not compute it
_NOT_THE_LINE = frozenset({"kernel_validation", "model_registry"})


def cache_dir() -> pathlib.Path:
    """Directory of the cached lines (RB5S6S_TWIN_LINE_CACHE, or ~/.cache/rb5s6s/twin_lines)."""
    d = os.environ.get("RB5S6S_TWIN_LINE_CACHE")
    return pathlib.Path(d) if d else pathlib.Path.home() / ".cache" / "rb5s6s" / "twin_lines"


def code_digest() -> str:
    """Digest of the code that a full-model line is computed with, from the imports of `bloch_full`."""
    return _CD.digest(_CD.import_closure(["bloch_full"], exclude=_NOT_THE_LINE)) or "no-code"


def _key(grid: np.ndarray, params: Dict) -> str:
    """Cache key from the code digest, the grid and the parameters."""
    h = hashlib.sha256()
    h.update(code_digest().encode())
    h.update(np.ascontiguousarray(grid, dtype=float).tobytes())
    h.update(json.dumps(params, sort_keys=True, default=str).encode())
    return h.hexdigest()[:24]


def clean_line(grid, *, peak: str, P_W: float, T_C: float, w0_m: float, M2: float = 1.0,
               rho: float = K.RHO_RETRO, n_path: int = 4000, seed: int = 0,
               terms: Optional[Dict[str, float]] = None, intensity_scale: float = 1.0,
               registry: Optional[str] = None, use_cache: bool = True, **numerics) -> Tuple[np.ndarray, Dict]:
    """Full-model line on `grid` (MHz), normalized to a peak of 1, and the information on the run."""
    from .bloch_full import full_line
    grid = np.asarray(grid, dtype=float)
    params = dict(peak=str(peak), P_W=float(P_W), T_C=float(T_C), w0_m=float(w0_m), M2=float(M2), rho=float(rho),
                  n_path=int(n_path), seed=int(seed), terms=dict(terms or {}), intensity_scale=float(intensity_scale),
                  registry=registry, numerics={k: numerics[k] for k in sorted(numerics)})
    key = _key(grid, params)
    f = cache_dir() / f"{key}.npz"
    if use_cache and f.is_file():
        with np.load(f, allow_pickle=False) as z:
            line = np.asarray(z["line"], float)
            info = json.loads(str(z["info"]))
        info["cache"] = "hit"
        return line, info
    signal, info = full_line(grid, peak=str(peak), P_W=float(P_W), T_C=float(T_C), w0_m=float(w0_m), M2=float(M2),
                             rho=float(rho), n_path=int(n_path), seed=int(seed), terms=terms,
                             intensity_scale=float(intensity_scale), consumer="twin", registry=registry, **numerics)
    signal = np.asarray(signal, float)
    top = float(np.max(signal))
    if not top > 0.0:
        raise ValueError("twin_bloch.clean_line: the full-model line vanished on this grid")
    line = signal / top
    info = {k: (sorted(v) if isinstance(v, (set, frozenset)) else v) for k, v in info.items() if k != "registry"}
    info = json.loads(json.dumps(info, default=str))
    info.update(code_digest=code_digest(), key=key)
    if use_cache:
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix(".tmp.npz")
        np.savez(tmp, line=line, info=json.dumps(info))
        tmp.replace(f)
    info["cache"] = "miss"
    return line, info


def synthetic_traces(*, peak: str, P_W: float, T_C: float, w0_m: float, M2: float = 1.0,
                     rho: float = K.RHO_RETRO, span_mhz: float = 60.0, n_points: int = 2000,
                     center_mhz: float = 0.0, n_traces: int = 5, noise: object = 0.004, amp: float = 1.0,
                     amp_spread: float = 0.05, offset: float = 0.010, offset_spread: float = 0.002,
                     halo_fraction: float = 0.0, tau_int: Optional[float] = None, residual_source=None,
                     rng: Optional[np.random.Generator] = None, n_path: int = 4000, seed: int = 0,
                     terms: Optional[Dict[str, float]] = None, intensity_scale: float = 1.0,
                     registry: Optional[str] = None, line_step_mhz: float = LINE_STEP_MHZ,
                     use_cache: bool = True, **numerics) -> Tuple[List[np.ndarray], List[np.ndarray]]:
    """Traces that the instrument would record at this condition, drawn from the full-model line."""
    from scipy.interpolate import CubicSpline
    from .forecast import _traces_from_shape
    nu = np.linspace(-float(span_mhz), float(span_mhz), int(n_points))
    n_grid = int(round(2.0 * float(span_mhz) / float(line_step_mhz))) + 1
    grid = np.linspace(-float(span_mhz), float(span_mhz), n_grid)
    line, _info = clean_line(grid, peak=peak, P_W=P_W, T_C=T_C, w0_m=w0_m, M2=M2, rho=rho, n_path=n_path, seed=seed,
                             terms=terms, intensity_scale=intensity_scale, registry=registry, use_cache=use_cache,
                             **numerics)
    x = nu - float(center_mhz)
    shape = np.where((x >= grid[0]) & (x <= grid[-1]), CubicSpline(grid, line)(np.clip(x, grid[0], grid[-1])), 0.0)
    shape = shape / float(np.max(shape))
    if rng is None:
        rng = np.random.default_rng(np.random.SeedSequence([int(seed), 2]))
    return _traces_from_shape(nu, shape, n_traces=n_traces, noise=noise, amp=amp, amp_spread=amp_spread,
                              offset=offset, offset_spread=offset_spread, halo_fraction=halo_fraction,
                              tau_int=tau_int, residual_source=residual_source, rng=rng)
