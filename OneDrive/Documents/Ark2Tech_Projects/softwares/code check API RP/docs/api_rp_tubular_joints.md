# API RP 2A-WSD Tubular Joints

## Reference

Source document in this workspace:

- `API RP 2A- WSD Recommended Practice for Planning, Designing and Constructing Fixed Offshore PlatformsWorking Stress Design.pdf`

Relevant section extracted from the document:

- `4.3 Tubular Joints` starts on PDF page `60` and printed page `47`
- `4.3.1 Simple Joints` covers the main punching shear and nominal load checks
- `4.3.2 Overlapping Joints` covers overlap-joint perpendicular capacity
- `4.3.4 Load Transfer Across Chords` is noted for future extension

## Implemented Equations

Current code in `codes/api/tubular_joints.py` implements:

- Eq. `4.3.1-1` punching shear demand
- Eq. `4.3.1-2` allowable punching shear stress using `Qq` and `Qf`
- Eq. `4.3.1-3a` and `4.3.1-3b` punching shear interaction
- Eq. `4.3.1-4a` allowable nominal brace axial load
- Eq. `4.3.1-4b` allowable nominal brace bending moment
- Eq. `4.3.1-5a` and `4.3.1-5b` nominal load interaction
- Eq. `4.3.2-1` and `4.3.2-2` overlap-joint perpendicular capacity
- Table `4.3.1-1` values for `Qq`
- Table `4.3.1-2` values for `Qu`

## Notes

- Units are not hard-coded. Inputs must use one consistent unit system.
- The code is organized so a future SACS adapter can map joint geometry, member forces, and stress states into these functions.
- Complex joints from `4.3.3` to `4.3.5` are not yet fully implemented.
- Fatigue checks from Section `5.4` and stress concentration factors from Section `5.5` are good next additions.
