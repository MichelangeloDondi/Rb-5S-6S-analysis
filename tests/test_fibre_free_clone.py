"""The published analysis must import and run with the fibre layer deleted."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LEAF_FILES = ("fibre.py",)


@pytest.mark.slow
def test_the_record_imports_without_the_fibre_layer():
    present = [f for f in LEAF_FILES if (ROOT / "rb5s6s" / f).exists()]
    if not present:
        pytest.skip("no fibre layer present; nothing to delete")

    with tempfile.TemporaryDirectory() as td:
        clone = Path(td) / "clone"
        shutil.copytree(ROOT / "rb5s6s", clone / "rb5s6s")
        for f in present:
            (clone / "rb5s6s" / f).unlink()

        code = (
            "import sys\n"
            "sys.meta_path = [f for f in sys.meta_path\n"
            "                 if '__editable__' not in (\n"
            "                     getattr(f, '__module__', '') or '')\n"
            "                 and '__editable__' not in (\n"
            "                     getattr(type(f), '__module__', '') or '')]\n"
            "import os\n"
            "sys.path = [p for p in sys.path\n"
            "            if not os.path.isdir(os.path.join(p, 'rb5s6s'))]\n"
            "sys.path.insert(0, %r)\n"
            "import rb5s6s\n"
            "assert %r in rb5s6s.__file__, rb5s6s.__file__\n"
            "from rb5s6s.lineshape import composite_profile\n"
            "import numpy as np\n"
            "g, p = composite_profile(0.02, 0.30, 0.45)\n"
            "assert np.isfinite(p).all() and p.max() > 0\n"
            "import importlib\n"
            "try:\n"
            "    importlib.import_module('rb5s6s.fibre')\n"
            "except ModuleNotFoundError:\n"
            "    pass\n"
            "else:\n"
            "    raise SystemExit('the fibre layer was still importable')\n"
            "print('ok')\n" % (str(clone), str(clone))
        )
        r = subprocess.run([sys.executable, "-c", code],
                           capture_output=True, text=True)
        assert r.returncode == 0, (
            "the archive does not stand up without the fibre layer:\n"
            f"stdout: {r.stdout}\nstderr: {r.stderr}")
        assert "ok" in r.stdout
