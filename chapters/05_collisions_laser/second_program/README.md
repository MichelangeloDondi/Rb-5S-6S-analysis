# Verification of the radiation trapping with a second program

[`second_program.py`](second_program.py) simulates the propagation of the fluorescence photons through the vapor. A separate instance of an AI assistant wrote it from a description of the problem alone, without access to this repository. It uses its own sampling of the atoms, and it counts the pumped atoms along the complete path of a photon. The library [`trapped.py`](../../../rb5s6s/trapped.py) counts them at the positions of the absorptions.

The table [`results.csv`](results.csv) contains, for one excitation by the beam and an area of $\pi w^2 / 4$, the atoms that leave the driven level at each distance from the axis, those that return, and the difference. In this comparison the atoms are at rest while they decay. The library also includes their motion.

The program requires the package sympy for its angular momentum algebra. One temperature takes three minutes:

```bash
python second_program.py 130 43 --sec 180 --out r.npz
```
