# The second program for the trapped light

[`second_program.py`](second_program.py) follows the photons of the decay through the vapor. A separate instance of an AI assistant wrote it from a description of the problem alone and never saw this repository. It chose its own way to sample the atoms, and it counts the pumped atoms along the whole path of a photon. The library [`trapped.py`](../../../rb5s6s/trapped.py) counts them where a photon is absorbed.

The table [`results.csv`](results.csv) holds, for an excitation of the beam and an area of $\pi w^2 / 4$, the atoms that leave the driven level at each distance from the axis, those that return, and the difference. The atoms stand still while they decay in this comparison. The library also contains their motion.

The program needs the package sympy for its angular momentum algebra. One temperature takes three minutes:

```bash
python second_program.py 130 43 --sec 180 --out r.npz
```
