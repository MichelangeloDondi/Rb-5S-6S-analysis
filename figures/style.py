"""Common style of the figures of this folder. Every script writes the figure of the same name."""

import sys
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
sys.path.insert(0, str(FOLDER.parent))

from rb5s6s import style as common  # noqa: E402
from rb5s6s.style import (  # noqa: E402, F401
    BLUE,
    COLOR,
    FAINT,
    GREEN,
    INK,
    LIGHT,
    MARKER,
    MUTED,
    ORANGE,
    ORDER,
    VIOLET,
    WIDTH,
    letter,
    peak_label,
)


def save(fig, name: str) -> None:
    """Write figures/<name>.png, and the PDF with the option --pdf."""
    common.save(fig, FOLDER / f"{name}.png")
