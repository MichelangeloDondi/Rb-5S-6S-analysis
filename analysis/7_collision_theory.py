"""Step 7. Self-broadening coefficient of 5S -> 6S from the theory of impact broadening.

The measured rate of 5S -> 7S is scaled to 5S -> 6S with calculated van der Waals coefficients. Writes
results/collision_theory.csv. Needs no measured data of this experiment.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rb5s6s.collisions import C6_GROUND_LITERATURE, self_broadening  # noqa: E402
from rb5s6s.tables import write_table  # noqa: E402


def main():
    result = self_broadening(130.0)
    rate = "kHz per 1e12 cm^-3"
    rows = [
        {
            "quantity": "self-broadening coefficient at 130 C",
            "value": result["value"],
            "error": result["error"],
            "unit": rate,
        }
    ]
    rows += [
        {"quantity": f"error from: {name}", "value": abs(e), "error": "", "unit": rate}
        for name, e in result["errors"].items()
    ]
    rows += [
        {
            "quantity": "the same from the impact formula alone",
            "value": result["from the impact formula alone"],
            "error": "",
            "unit": rate,
        }
    ]
    rows += [
        {"quantity": f"C6 of {pair}", "value": c6, "error": "", "unit": "a.u."} for pair, c6 in result["C6"].items()
    ]
    rows += [{"quantity": "C6 of 5S+5S, literature", "value": C6_GROUND_LITERATURE, "error": "", "unit": "a.u."}]
    write_table("collision_theory", rows)
    for r in rows:
        print(
            f"{r['quantity']:<48}{r['value']:>12.3f}  {'+- %.3f  ' % r['error'] if r['error'] != '' else ''}{r['unit']}"
        )


if __name__ == "__main__":
    main()
