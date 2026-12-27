"""The apparatus of 2025 with the model of every part."""

import matplotlib.pyplot as plt
from layout import setup
from style import WIDTH, save


def main():
    fig = plt.figure(figsize=(WIDTH, 2.65))
    ax = fig.add_axes((0, 0, 1, 1))
    setup(ax, models=True)
    save(fig, "apparatus")


if __name__ == "__main__":
    main()
