# Tables

Each table is written by a script of the analysis. Most carry a `status` column, so that the caveat travels with the
number:

| status | means |
|---|---|
| `MEASURED` | a value with an error, from data, with no open systematic |
| `CALCULATED` | a value computed from atomic theory and published data, with its propagated uncertainty |
| `BOUND` | a one-sided limit, not a measurement |
| `NULL` | tested and not found, at a stated sensitivity |
| `PRELIM` | a fit conditional on an input the data cannot pin, such as the beam waist |
| `CALIB` | an instrument calibration |
| `DIAGNOSTIC` | an internal check, a count or an error on another row, never a result |
| `ENVELOPE` | an order of magnitude, or a value at an assumed waist |
| `ARTIFACT` | identified as an instrumental or statistical artifact, kept so the identification stays visible |
| `WITHDRAWN` | a value no longer claimed, kept so that its script stays reproducible |

The waist assumed by the waist-conditional rows is calculated for the beam clipped by the modulator's 3 mm aperture.
It was not measured.
