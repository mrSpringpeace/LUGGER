# Changelog

## 1.0.1

- Fixed: the tolerance of 0.05 mm at the thickness limits is gone. A 12.7 mm lug could use the strengths and the transverse
  curve of the thinner 2024-T351 stock, which was unconservative
- Fixed: the bushing wall is checked against the thickness range of its material
- Material rows show the thickness limits to 0.01 mm and the largest cross-section of extrusions, 2024 bars and hand forgings
- Fitting factors: conditions for the factor 1.0 and the source of the factor 2.0 are stated precisely
- Fixed: the name of 4130 N&T was shown without the ampersand and the regulations were cut off in the table of joints
- Tests against the lug example of the USAF Stress Analysis Manual and the Abbott Aerospace spreadsheets

## 1.0.0

- Static strength of double-shear lugs, clevises and pins under axial, transverse and oblique load, reported as RF
- Design curves selected by alloy, product form and grain direction, shown with the reading marked
- Material library from MIL-HDBK-5J with sources, and your own materials
- Fitting factor by the kind of joint, with the regulations it comes from
- Load cases with limit or ultimate loads, pasted from Excel
- Report in PDF, Word and HTML
- English and Czech, light, grey and dark theme
