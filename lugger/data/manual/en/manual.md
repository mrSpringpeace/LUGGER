# LUGGER – manual

LUGGER checks the static strength of a double-shear joint of a lug, a clevis and a pin. It uses the method of Melcon and
Hoblit as given by Niu (*Airframe Stress Analysis and Sizing*, ch. 9.8) and NASA TM X-73305 (Sec. B2). Dimensions are in
millimetres, forces in newtons, stresses in MPa and angles in degrees.

Verify the results with an independent method before use.

## First analysis

![Program window](window.png)

The input is on the left, the drawing and the curves in the middle, the results on the right.

1. Enter the dimensions of the male lug, choose its material and the grain directions.
2. The button *Copy from the male lug* transfers the values to the clevis; change only the arm thickness.
3. Enter the pin, the gap and the load cases.
4. The lowest RF and the checks of the selected case are on the right. The failure lines of the governing check are orange in the drawing.

Ready-made projects are under *File → Examples*.

## Lug and clevis input

| Field | Meaning |
|---|---|
| Width W | width of the lug |
| Hole centre to end a | distance along the lug axis |
| Thickness | the whole male lug; one arm of the clevis |
| Lug end | round with radius W/2, or square |
| Grain along and across | stock direction (L, LT, ST) along the lug axis and normal to it in the plane of the lug |
| Bushing outer diameter | an empty field means no bushing |
| Billet cross-section | hand forgings only, the area selects the curve |
| Parting plane | die forgings only, turns on the cut-off curve B |

The hole diameter D is the outer diameter of the bushing, or the pin diameter without one. The clevis has two equal arms
and each carries half of the force.

A decimal comma and a decimal point both work. Enter or leaving the field confirms a change, Esc cancels it.

## Load cases

The angle of the force is measured from the lug axis: 0° is axial tension, 90° a transverse load, 180° a push towards the
shank. The sign does not matter. The clevis may have its own angle; an empty field means the same as for the lug.

Loads are ultimate or limit. The other kind follows from the given ratio, usually 1.5. Strength is checked at ultimate
load, yielding at limit load.

A table can be pasted from Excel with `Ctrl+V`: name, force in N, angle in degrees and optionally the clevis angle. With a header
row the columns may be in another order. The pasted cases replace the existing ones. Numbers must have no thousands separator; when a row cannot be read, nothing is pasted.

## Results and RF

RF = allowable / (fitting factor · load). An RF passes when it is not below the required one. RF is always rounded down.

| Check | Load |
|---|---|
| Shear-bearing, net-section tension | ultimate, axial |
| Lug yield | limit, axial |
| Transverse load and its yield | ultimate and limit, 90° |
| Oblique load and its yield | ultimate and limit, between 0° and 90° |
| Bushing bearing | limit |
| Pin shear and bending | ultimate |

A check that cannot be computed shows a dash instead of RF and the whole analysis is marked as incomplete, even when the
other checks pass. The reason is in the notes at the bottom.

## Fitting factor

The fitting factor raises the load of fittings and joints, because the actual stress in them is less certain than in the
rest of the structure. The button *By the kind of joint* under *Assessment* shows a table and takes over the chosen value.

| Kind of joint | Fitting factor | Total at 1.5 |
|---|---:|---:|
| Proven by limit and ultimate load tests, continuous joint | 1.00 | 1.5 |
| Permanent: rivets, press-fitted pin | 1.15 | 1.725 |
| Detachable without clearance: close-tolerance pin or bolt | 1.15 | 1.725 |
| Attachment of a seat or harness | 1.33 | 1.995 |
| With clearance, subject to pounding or vibration | 2.00 | 3 |
| Moving, in a cable control system | 1.34 | 2.01 |
| Moving, in a push-pull control system | 2.22 | 3.33 |
| Control surface hinge | 4.45 | 6.675 |

- The regulations do not ask whether a joint is detachable. What counts is clearance and motion.
- The factors are not multiplied together, the highest one applies.
- For moving joints FAR 23 relates the factor to bearing of the softest material in the joint. The program divides every RF by it, which is stricter for the lug and the pin. It does not compute ultimate bearing of the bushing; check that separately.
- The factor 1.0 holds only if the tests simulated the actual stresses in the fitting and in the surrounding structure, or if the design of the joint is based on comprehensive test data.
- Rolling and spherical bearings are checked against the rating given by their maker.

The values are from FAR 23.623, 23.625, 23.657 and 23.693 before amendment 23-64 and from the Czech rule UL 2 part I, § 303, 2019.
FAR 23.623 gives no number for a joint with clearance, only UL 2 does. Check the regulation that applies to you.

## Method

**Axial load.** Shear-bearing: `Pbru = k_br · Ftu · D · t`. Net-section tension: `Ptu = k_t · Ftu · (W − D) · t`.
Yield: `Py = C · (Fty/Ftu) · (Pu)min`, where (Pu)min is the lower of the two.

**Transverse load.** `Ptru = k_tru · Ftu · D · t` and `Pty = k_try · Fty · D · t` with the strength across the lug. The
coefficients depend on Aav/Abr, where `Aav = 6 / (3/A1 + 1/A2 + 1/A3 + 1/A4)`. The program derives the areas A1 to A4 for
a lug with parallel sides, symmetric about its axis. The result does not hold for another shape.

**Oblique load.** The force is resolved along and across the lug and `Ra^1.6 + Rtr^1.6 = 1` applies.

**Bushing.** `Pbry = 1.85 · Fcy · Dp · t` on the pin diameter.

**Pin.** Shear in two planes. Bending with the arm `b = t1/2 + δ + γ · t2/4` and the moment `M = P · b/2`. The coefficient γ
expresses that bearing concentrates near the faces of the lug. The allowable bending stress Fb contains the plastic reserve of
a solid round and is derived from Ftu of the steel; it can be overridden in the input.

## Curves

![A curve with the reading](curves.png)

The *Curves* tab shows the charts with the reading marked. The program selects the curves by alloy, product form, thickness
and grain direction. Another curve can be chosen in the input; a change of material cancels the manual choice.

Outside a chart nothing is extrapolated upwards: the value stays at the edge of the chart, or the check is not computed. Both
are reported in the notes.

The curves were read from printed charts. The reading error is usually within 0.01, for the cut-off curves A and B within 0.02.

## Where the sources disagree

- **Ftu for shear-bearing.** NASA uses the strength across the lug, the equation of Niu the strength along the axis. The program
  uses the lower one; the choice can be changed under *Assessment*.
- **D/t below 2.** The k_br chart ends with the curve for D/t = 2, which also serves thicker lugs.
- **7075-T73, 7050-T74 and 2024-T8.** The legends do not list them. The program uses the curve for 7075-T6, for 2024-T8 that for 2024-T6, and says so.
- **Pin bending against yield.** NASA does not require it, Niu recommends it elsewhere. The check is optional and off at first;
  exceeding Fty at limit load is always reported in the notes.
- **Steel above 1241 MPa.** There are no k_tru curves for it. The transverse strength is computed only with a curve chosen by hand.

## What the program does not check

- the force component that pushes the pin towards the shank,
- single-shear joints, fatigue, multiple lugs and eccentric loads,
- hollow pins, pins under combined tension and shear, and clamping of the clevis by a nut,
- titanium alloys,
- an aluminium lug under transverse load with the ST direction in the plane of the lug.

## Materials

*Edit → Materials* opens the library. The strengths come from MIL-HDBK-5J; every row states the table and the basis (A, B
or S). Clad 2024 sheet has Alclad in its name. The handbook is cancelled and superseded by MMPDS; use current values for substantiation.

The names of 4130, 4140 and 4340 give the strength after heat treatment in ksi (1 ksi = 6.895 MPa); N&T is normalized and
tempered. The thickness is the limit of through hardening, for 4340 quenched in oil. The values of heat-treated steels have
no statistical basis; the strength of the part has to be proven by test. A pin thicker than this limit is not computed.

The button *Edit a copy* creates your own material, marked with an asterisk in the list. A project stores the whole
material, so a later change of the library does not affect it.

For extrusions, 2024 bars and hand forgings the thickness is followed by the largest cross-section of the stock. The program
does not check it. The handbook gives lower values for larger sections: above 161 cm² Fty of 2024-T3511 across the grain drops
from 269 to 248 MPa. 7075-T651 bar holds up to a diameter of 101.6 mm, a square of 88.9 mm, a rectangle of 76 × 152 mm, or a width
of 254 mm for thinner bar.

The thickness limits are sharp. A lug 12.7 mm thick belongs to the row that starts at 12.7 mm, even though the previous one
ends only hundredths below. The wall of a bushing is checked against its material in the same way.

For heat-treated steel the size at heat treatment decides. The program knows the finished part only. When a lug or a bushing
is machined after heat treatment, compare the limit with the diameter or thickness of the original stock.

The lug has to fit into the chosen stock, so give the stock thickness of your own aluminium materials too. A lug thicker than the range of its material is not computed, because the strength
and the curves would be too favourable.

## Report and files

*File → Save report* writes PDF, Word or HTML: the input, the drawing, RF of all cases, intermediate results, curve readings
and notes. *File → Print report* sends it to a printer. The *Copy* button of the results puts all checks on the
clipboard for Excel.

A project is saved to a `.lug` file. The appearance and the language are in the *View* menu.

## Keyboard shortcuts

| Shortcut | Command |
|---|---|
| `Ctrl+N`, `Ctrl+O`, `Ctrl+S` | new project, open, save |
| `Ctrl+Z`, `Ctrl+Y` | undo, redo |
| `Ctrl+D` | add a load case |
| `Ctrl+K` | materials |
| `Ctrl+R`, `Ctrl+P` | save report, print |
| `F1` | manual |
