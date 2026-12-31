<h1>
  <img src="lugger/data/icon.png" alt="" width="44" valign="middle">
  LUGGER
</h1>

**Desktop application for the static strength of double-shear lugs.** Enter the lug, the clevis, the pin and the load cases;
LUGGER picks the design curves, reads them and reports a reserve factor for every failure mode.

Python · PySide6. Companion of [BEAMER](https://github.com/mrSpringpeace/BEAMER),
[SECTIONER](https://github.com/mrSpringpeace/SECTIONER) and [JOINTBUTION](https://github.com/mrSpringpeace/JOINTBUTION).

![LUGGER – input, dimensioned drawing with the failure lines and the results](docs/images/window.png)

> ### ⚠️ Disclaimer
>
> LUGGER is an **engineering aid**, not a certified design tool. It is provided **as is**, without any warranty (see
> [LICENSE](LICENSE)). Results may contain errors. **Always verify any result with an independent method** before using
> it in design, analysis or certification.

## Features

- **Failure modes** — shear-bearing, net-section tension and yield of the lug and of each clevis arm, transverse and oblique
  load, bushing yield, pin shear and pin bending with the bearing distribution taken into account.
- **RF with a fitting factor** — every reserve factor includes the fitting factor; the required RF is adjustable.
- **Curves you can check** — each chart is shown with the reading marked. The curve follows from the alloy, the product form,
  the thickness and the grain direction, and can be overridden.
- **Honest about limits** — nothing is extrapolated upwards beyond a chart. Every substitution is listed in the notes, and
  a check that cannot be computed makes the analysis incomplete instead of passing.
- **Materials** — 100 entries for aluminium alloys and steels from MIL-HDBK-5J with the table they come from, plus your own.
- **Load cases** — limit or ultimate, pasted from Excel, with separate angles for the lug and the clevis.
- **Report** — PDF, Word or HTML with the drawing, all checks, intermediate results and curve readings.
- **English and Czech** user interface, light, grey and dark theme.

## Running from source

Python 3.12 or newer on Windows:

```
py -3 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
LUGGER.bat
```

[BUILD_EXECUTABLE.md](BUILD_EXECUTABLE.md) describes how to build the `.exe`. The manual is inside the program under `F1`, in
[English](lugger/data/manual/en/manual.md) and in [Czech](lugger/data/manual/cs/manual.md).

## Method and sources

The method of Melcon and Hoblit as given in M. C. Y. Niu, *Airframe Stress Analysis and Sizing*, ch. 9.8, and in
[NASA TM X-73305](https://ntrs.nasa.gov/citations/19760071125), Sec. B2. Material strengths come from MIL-HDBK-5J, which is
cancelled and superseded by MMPDS; use current values for substantiation. The manual lists where the sources disagree and
what the program does about it.

| Worked example in Niu, ch. 9.8 | Book | LUGGER |
|---|---:|---:|
| 1, axial: tension coefficient *k_t* | 0.95 | 0.95 |
| 1, axial: shear-bearing coefficient *k_br* | 0.97 | 1.03 |
| 2, transverse: RF of the lug | 0.71 | 0.69 |
| 3, oblique: RF of the lug | 0.83 | 0.83 |

The program always rounds RF down (example 2 is 0.699). The book reads *k_br* 0.97 in example 1; on the curve for its D/t the printed chart gives 1.03.

## Tests

```
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest -n auto
```

## License

Apache License 2.0, see [LICENSE](LICENSE). The libraries in the executable keep their own licenses, listed in
[THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt).
