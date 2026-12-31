<h1>
  <img src="lugger/data/icon.png" alt="" width="44" valign="middle">
  LUGGER
</h1>

**Desktop application for the static strength of double-shear lugs.** Enter the lug, the clevis, the pin and the load
cases; LUGGER picks the design curves, reads them and reports a reserve factor for every failure mode.

Python · PySide6 · python-docx.

Current release: **1.0.1** · **[⬇ Download LUGGER for Windows (.exe)](https://github.com/mrSpringpeace/LUGGER/releases/latest)**

**In development.** Functions, results and the project file format may still change between versions.

[![tests](https://github.com/mrSpringpeace/LUGGER/actions/workflows/tests.yml/badge.svg)](https://github.com/mrSpringpeace/LUGGER/actions/workflows/tests.yml)
[![Discord](https://img.shields.io/badge/Discord-join%20the%20chat-5865F2?logo=discord&logoColor=white)](https://discord.gg/qHYEwrkfWm)

> ⚠️ This repository is **read-only**. Issues are welcome, but external pull requests are not accepted at this time.
>
> 💬 Questions, feedback or ideas? Join the [Discord server](https://discord.gg/qHYEwrkfWm), shared with
> [BEAMER](https://github.com/mrSpringpeace/BEAMER), [SECTIONER](https://github.com/mrSpringpeace/SECTIONER) and
> [JOINTBUTION](https://github.com/mrSpringpeace/JOINTBUTION).

![LUGGER – a lug with four load cases: the dimensions and materials, the drawing with the load and the results](docs/images/window.png)

> ### ⚠️ Disclaimer
>
> LUGGER is an **engineering aid**, not a certified design tool. It is provided **as is**, without any warranty (see
> [LICENSE](LICENSE)). Results may contain errors. **Always verify any result with an independent method** before using
> it in design, analysis or certification.

---

## Features

- **Failure modes** — shear-bearing, net-section tension and yield of the lug and of each clevis arm, transverse and
  oblique load, bushing yield, pin shear and pin bending with the bearing distribution taken into account.
- **Reserve factors** — every RF includes the fitting factor and names the governing check. The required RF is
  adjustable.
- **Fitting factor by the kind of joint** — a table for fixed, detachable and moving joints, with the regulations the
  values come from.
- **Curves you can check** — each chart is shown with the reading marked. The curve follows from the alloy, the product
  form, the thickness and the grain direction, and can be overridden.
- **Materials** — 144 entries for aluminium alloys (2014, 2024, 7050, 7075) and steels (4130, 4140, 4340) from
  MIL-HDBK-5J with the table they come from, plus your own.
- **Load cases** — limit or ultimate, pasted from Excel, with separate angles for the lug and the clevis.
- **Honest about limits** — nothing is extrapolated upwards beyond a chart. Every substitution is listed in the notes,
  and a check that cannot be computed makes the analysis incomplete instead of passing.
- **Report** — PDF, Word or HTML with the drawing, all checks, intermediate results and curve readings.
- **Project files** — saved as `.lug`, a readable JSON text.
- **English and Czech** user interface, light, grey and dark theme.

Single-shear joints, fatigue, multiple lugs, hollow pins and titanium alloys are not covered.

## Running

Download `LUGGER_v1.0.1.exe` from the [latest release](https://github.com/mrSpringpeace/LUGGER/releases/latest) and
start it. No Python or installation is needed; the first start takes a few seconds. The file is not signed, so Windows
may show a warning.

## Running from source

Python 3.12 or newer on Windows:

```
py -3 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
LUGGER.bat
```

[BUILD_EXECUTABLE.md](BUILD_EXECUTABLE.md) describes how to build the `.exe`.

## Documentation

The manual is inside the program under `F1`, in [English](lugger/data/manual/en/manual.md) and in
[Czech](lugger/data/manual/cs/manual.md). *File → Examples* opens three worked examples from Niu, a steel lug without
bushings and a joint with several load cases.

## How it works

The method is that of Melcon and Hoblit as given in M. C. Y. Niu, *Airframe Stress Analysis and Sizing*, ch. 9.8, and in
[NASA TM X-73305](https://ntrs.nasa.gov/citations/19760071125), Sec. B2. Coefficients for shear-bearing, net-section
tension and transverse load are read from digitised design curves; an oblique load combines the axial and the transverse
strength by an interaction equation. The clevis arms are checked in the same way, each with half of the load.

Material strengths come from MIL-HDBK-5J, which is cancelled and superseded by MMPDS; use current values for
substantiation. The manual lists where the sources disagree and what the program does about it.

| Worked example in Niu, ch. 9.8 | Book | LUGGER |
|---|---:|---:|
| 1, axial: tension coefficient *k_t* | 0.95 | 0.95 |
| 1, axial: shear-bearing coefficient *k_br* | 0.97 | 1.03 |
| 2, transverse: RF of the lug | 0.71 | 0.69 |
| 3, oblique: RF of the lug | 0.83 | 0.83 |

The program always rounds RF down (example 2 is 0.699). The book reads *k_br* 0.97 in example 1; on the curve for its
D/t the printed chart gives 1.03.

The tests also cover two public sources by other authors:

- the lug example in ch. 9.6 of the [USAF Stress Analysis Manual](https://engineeringlibrary.org/reference/lug-analysis-air-force-stress-manual),
  AFFDL-TR-69-42. Pin shear agrees; shear-bearing agrees within 8 % once the USAF limit of 1.304 Fty is applied. NASA and
  Niu have no such limit, so for low-yield alloys such as 2024-T3 the USAF ultimate strength is clearly lower
- the lug spreadsheets AA-SM-009 by [Abbott Aerospace](https://www.abbottaerospace.com/?p=12166), whose authors digitised the
  same NASA charts independently. The curves compared in the tests agree within 0.055 for *k_br* and 0.03 for the others

## Tests

```
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest -n auto
```

## License

Apache License 2.0, see [LICENSE](LICENSE). The libraries in the executable keep their own licenses, listed in
[THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt).
