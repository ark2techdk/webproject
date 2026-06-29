# API RP 2A Tubular Joint Analytical / Hand-Calculation Cross-Check Report

## Executive Summary
This hand-check package covers 8 selected case groups and 11 explicit subcases. All tested subcases reproduce the Python capacities, utilization ratios, and status decisions within the requested tolerance. The result therefore validates the arithmetic of the implemented code for the tested cases, while still only partially validating the overall program because several implementation choices are code-specific rather than a verbatim transcription of API RP 2A-WSD. Flagged implementation-specific items are discussed in the discrepancy section.

## Python vs Hand Summary Table

| Case | Subcase | Python Axial | Hand Axial | Python IPB | Hand IPB | Python OPB | Hand OPB | Python Util. | Hand Util. | Python Status | Hand Status |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| A. Baseline T/Y joint | Baseline | 527.554900 | 527.554900 | 5371.578424 | 5371.578424 | 5445.638759 | 5445.638759 | 0.208758 | 0.208758 | PASS | PASS |
| B. Baseline K joint | Baseline | 527.554900 | 527.554900 | 10042.516184 | 10042.516184 | 10180.976810 | 10180.976810 | 0.190757 | 0.190757 | PASS | PASS |
| C. Baseline Cross/X joint | Baseline | 527.554900 | 527.554900 | 10042.516184 | 10042.516184 | 10180.976810 | 10180.976810 | 0.190757 | 0.190757 | PASS | PASS |
| D. K vs Cross differentiation case | K branch | 1010.533455 | 1010.533455 | 20610.512867 | 20610.512867 | 20894.679150 | 20894.679150 | 0.096561 | 0.096561 | PASS | PASS |
| D. K vs Cross differentiation case | Cross branch | 721.809611 | 721.809611 | 20610.512867 | 20610.512867 | 20894.679150 | 20894.679150 | 0.134981 | 0.134981 | PASS | PASS |
| E. Tension vs compression axial load case | Tension | 527.554900 | 527.554900 | 5371.578424 | 5371.578424 | 5445.638759 | 5445.638759 | 0.208758 | 0.208758 | PASS | PASS |
| E. Tension vs compression axial load case | Compression | 527.554900 | 527.554900 | 5371.578424 | 5371.578424 | 5445.638759 | 5445.638759 | 0.208758 | 0.208758 | PASS | PASS |
| F. Unit consistency case | Reference inch-kip-ksi | 527.554900 | 527.554900 | 5371.578424 | 5371.578424 | 5445.638759 | 5445.638759 | 0.208758 | 0.208758 | PASS | PASS |
| F. Unit consistency case | Converted mm-N-MPa | 2346681.108288 | 2346681.108288 | 606906869.864210 | 606906869.864210 | 615274564.089667 | 615274564.089667 | 0.208758 | 0.208758 | PASS | PASS |
| G. Overload FAIL case | Severe axial overload | 527.554900 | 527.554900 | 5371.578424 | 5371.578424 | 5445.638759 | 5445.638759 | 1.895537 | 1.895537 | FAIL | FAIL |
| H. Invalid geometry case | Zero chord diameter | - | - | - | - | - | - | - | - | INVALID | INVALID |

## Equations Used
- Geometry ratios: `beta = d / D`, `gamma = D / (2T)`, `tau = t / T`, `sin(theta)`, `cos(theta)`, `gap ratio = gap / T`.
- `Qb = 1.0` for `beta <= 0.6`, else `Qb = 0.3 / (beta * (1 - 0.833 beta))`.
- `Qg = max(1.0, 1.8 - 0.1 * gap/T)` for `gap/T <= 20`, else `Qg = max(1.0, 1.8 - 4 gap / D)`.
- `Qf = max(0.0, 1 - lambda * gamma * a^2)`, where `a^2 = (sa^2 + sb_ip^2 + sb_op^2) / (0.6 Fy)^2` and `lambda = 0.030` axial, `0.045` IPB, `0.021` OPB.
- Axial capacity: `P_allow = Qu * Qf * Fy * T^2 / (1.7 sin(theta))`.
- Bending capacity: `M_allow = P_allow(component) * 0.8 * d`.
- Utilization: `U = axial_term + (IPB/Mipb)^2 + (OPB/Mopb)^2`, with `axial_term = (2/pi) asin(|P|/P_allow)` when ratio `<= 1`, else `axial_term = |P|/P_allow` in the implemented overload extension.
- Status: `PASS` if `U <= 1.0`, `FAIL` if `U > 1.0`, `INVALID` if validation blocks the case.

## Implementation-Specific Deviations / Flags
- The load-path classification is a simplified surrogate based on user-supplied same-side and opposite-side transfer ratios. It is not a full topology-based classification derived directly from joint geometry and connected-member force flow.
- The axial interaction term uses (2/pi)*asin(ratio) when ratio <= 1.0, but switches to a linear extension ratio when ratio > 1.0. That extension is an implementation safeguard for overload cases and is not itself the published API expression.
- The current implementation uses only chord yield strength in the simple-joint capacity formulas. A separate brace material strength input is not part of the implemented equations.
- Geometry warnings and INVALID/WARNING thresholds are implementation policy checks layered around the equations. They are useful for verification, but they are not themselves API equations.

## A. Baseline T/Y joint

### Baseline

#### 1. Input Summary
- `D = 48.0`
- `T = 1.0`
- `d = 24.0`
- `t = 0.75`
- `theta = 45.0 deg`
- `gap = 8.0`
- `axial = 150.0`
- `IPB = 800.0`
- `OPB = 300.0`
- `yield strength chord = 50.0`
- `yield strength brace = not used by current implementation`
- `chord stress inputs = axial 4.0, IPB 2.0, OPB 1.0`
- `unit system = inch-kip-ksi`

#### 2. Geometry Ratios
- `beta = d / D = 24.0 / 48.0 = 0.500000`
- `gamma = D / (2T) = 48.0 / (2 x 1.0) = 24.000000`
- `tau = t / T = 0.75 / 1.0 = 0.750000`
- `sin(theta) = sin(45.0) = 0.707107`
- `cos(theta) = cos(45.0) = 0.707107`
- `gap ratio = gap / T = 8.0 / 1.0 = 8.000000`
- `chord stress ratio a^2 = (4.0^2 + 2.0^2 + 1.0^2) / (30.000000^2) = 0.023333`

#### 3. Classification Check
- `selected class = T/Y`
- `reason = Brace load is primarily carried by chord beam shear, so the brace behaves as T/Y.`
- `API branch = simple_joint_nominal_load/ty/axial_tension`
- `axial branch = axial_tension`
- `path note = T/Y`

#### 4. Capacity Calculation
- `Qb = 1.000000`
- `Qg = 1.000000`
- `Qf_axial = 0.983200`
- `Qf_IPB = 0.974800`
- `Qf_OPB = 0.988240`
- `Qu_axial = 12.900000`
- `Qu_IPB = 6.900000`
- `Qu_OPB = 6.900000`
- `axial capacity = Qu_axial x Qf_axial x Fy x T^2 / (1.7 sin(theta)) = 12.900000 x 0.983200 x 50.000000 x 1.000000^2 / (1.7 x 0.707107) = 527.554900`
- `IPB axial-equivalent base = Qu_IPB x Qf_IPB x Fy x T^2 / (1.7 sin(theta)) = 279.769710`
- `IPB capacity = base x 0.8 x d = 279.769710 x 0.8 x 24.0 = 5371.578424`
- `OPB axial-equivalent base = Qu_OPB x Qf_OPB x Fy x T^2 / (1.7 sin(theta)) = 283.627019`
- `OPB capacity = base x 0.8 x d = 283.627019 x 0.8 x 24.0 = 5445.638759`

#### 5. Utilization Calculation
- `axial demand / capacity = |150.0| / 527.554900 = 0.284331`
- `axial interaction term = 0.183543`
- `IPB demand / capacity = 800.0 / 5371.578424 = 0.148932`
- `IPB term = (0.148932)^2 = 0.022181`
- `OPB demand / capacity = 300.0 / 5445.638759 = 0.055090`
- `OPB term = (0.055090)^2 = 0.003035`
- `final utilization = axial term + IPB term + OPB term = 0.183543 + 0.022181 + 0.003035 = 0.208758`

#### 6. Pass / Fail
- `hand status = PASS`
- `python status = PASS`
- `warnings/errors = Positive gap detected. K-joint gap effects are included through Qg where applicable.`

#### 7. Comparison Table

| Quantity | Python | Hand | Difference | Percent Difference |
|---|---:|---:|---:|---:|
| Axial capacity | 527.554900 | 527.554900 | 0.000000 | 0.000000% |
| IPB capacity | 5371.578424 | 5371.578424 | 0.000000 | 0.000000% |
| OPB capacity | 5445.638759 | 5445.638759 | 0.000000 | 0.000000% |
| Final utilization | 0.208758 | 0.208758 | 0.000000 | 0.000000% |
| Status | PASS | PASS | - | - |

#### 8. Acceptance Check
- `capacity tolerance check = pass`
- `utilization tolerance check = pass`
- `status exact match = pass`
- `branch selection exact match = pass`
- `conclusion = accepted`

## B. Baseline K joint

### Baseline

#### 1. Input Summary
- `D = 48.0`
- `T = 1.0`
- `d = 24.0`
- `t = 0.75`
- `theta = 45.0 deg`
- `gap = 8.0`
- `axial = 150.0`
- `IPB = 800.0`
- `OPB = 300.0`
- `yield strength chord = 50.0`
- `yield strength brace = not used by current implementation`
- `chord stress inputs = axial 4.0, IPB 2.0, OPB 1.0`
- `unit system = inch-kip-ksi`

#### 2. Geometry Ratios
- `beta = d / D = 24.0 / 48.0 = 0.500000`
- `gamma = D / (2T) = 48.0 / (2 x 1.0) = 24.000000`
- `tau = t / T = 0.75 / 1.0 = 0.750000`
- `sin(theta) = sin(45.0) = 0.707107`
- `cos(theta) = cos(45.0) = 0.707107`
- `gap ratio = gap / T = 8.0 / 1.0 = 8.000000`
- `chord stress ratio a^2 = (4.0^2 + 2.0^2 + 1.0^2) / (30.000000^2) = 0.023333`

#### 3. Classification Check
- `selected class = K`
- `reason = Brace load is primarily balanced by braces on the same side and same plane.`
- `API branch = simple_joint_nominal_load/k/axial_tension/gap-qg`
- `axial branch = axial_tension`
- `path note = K-gap`

#### 4. Capacity Calculation
- `Qb = 1.000000`
- `Qg = 1.000000`
- `Qf_axial = 0.983200`
- `Qf_IPB = 0.974800`
- `Qf_OPB = 0.988240`
- `Qu_axial = 12.900000`
- `Qu_IPB = 12.900000`
- `Qu_OPB = 12.900000`
- `axial capacity = Qu_axial x Qf_axial x Fy x T^2 / (1.7 sin(theta)) = 12.900000 x 0.983200 x 50.000000 x 1.000000^2 / (1.7 x 0.707107) = 527.554900`
- `IPB axial-equivalent base = Qu_IPB x Qf_IPB x Fy x T^2 / (1.7 sin(theta)) = 523.047718`
- `IPB capacity = base x 0.8 x d = 523.047718 x 0.8 x 24.0 = 10042.516184`
- `OPB axial-equivalent base = Qu_OPB x Qf_OPB x Fy x T^2 / (1.7 sin(theta)) = 530.259209`
- `OPB capacity = base x 0.8 x d = 530.259209 x 0.8 x 24.0 = 10180.976810`

#### 5. Utilization Calculation
- `axial demand / capacity = |150.0| / 527.554900 = 0.284331`
- `axial interaction term = 0.183543`
- `IPB demand / capacity = 800.0 / 10042.516184 = 0.079661`
- `IPB term = (0.079661)^2 = 0.006346`
- `OPB demand / capacity = 300.0 / 10180.976810 = 0.029467`
- `OPB term = (0.029467)^2 = 0.000868`
- `final utilization = axial term + IPB term + OPB term = 0.183543 + 0.006346 + 0.000868 = 0.190757`

#### 6. Pass / Fail
- `hand status = PASS`
- `python status = PASS`
- `warnings/errors = Positive gap detected. K-joint gap effects are included through Qg where applicable.`

#### 7. Comparison Table

| Quantity | Python | Hand | Difference | Percent Difference |
|---|---:|---:|---:|---:|
| Axial capacity | 527.554900 | 527.554900 | 0.000000 | 0.000000% |
| IPB capacity | 10042.516184 | 10042.516184 | 0.000000 | 0.000000% |
| OPB capacity | 10180.976810 | 10180.976810 | 0.000000 | 0.000000% |
| Final utilization | 0.190757 | 0.190757 | 0.000000 | 0.000000% |
| Status | PASS | PASS | - | - |

#### 8. Acceptance Check
- `capacity tolerance check = pass`
- `utilization tolerance check = pass`
- `status exact match = pass`
- `branch selection exact match = pass`
- `conclusion = accepted`

## C. Baseline Cross/X joint

### Baseline

#### 1. Input Summary
- `D = 48.0`
- `T = 1.0`
- `d = 24.0`
- `t = 0.75`
- `theta = 45.0 deg`
- `gap = 8.0`
- `axial = 150.0`
- `IPB = 800.0`
- `OPB = 300.0`
- `yield strength chord = 50.0`
- `yield strength brace = not used by current implementation`
- `chord stress inputs = axial 4.0, IPB 2.0, OPB 1.0`
- `unit system = inch-kip-ksi`

#### 2. Geometry Ratios
- `beta = d / D = 24.0 / 48.0 = 0.500000`
- `gamma = D / (2T) = 48.0 / (2 x 1.0) = 24.000000`
- `tau = t / T = 0.75 / 1.0 = 0.750000`
- `sin(theta) = sin(45.0) = 0.707107`
- `cos(theta) = cos(45.0) = 0.707107`
- `gap ratio = gap / T = 8.0 / 1.0 = 8.000000`
- `chord stress ratio a^2 = (4.0^2 + 2.0^2 + 1.0^2) / (30.000000^2) = 0.023333`

#### 3. Classification Check
- `selected class = Cross`
- `reason = Brace load is primarily transferred through the chord to braces on the opposite side.`
- `API branch = simple_joint_nominal_load/cross/axial_tension`
- `axial branch = axial_tension`
- `path note = Cross`

#### 4. Capacity Calculation
- `Qb = 1.000000`
- `Qg = 1.000000`
- `Qf_axial = 0.983200`
- `Qf_IPB = 0.974800`
- `Qf_OPB = 0.988240`
- `Qu_axial = 12.900000`
- `Qu_IPB = 12.900000`
- `Qu_OPB = 12.900000`
- `axial capacity = Qu_axial x Qf_axial x Fy x T^2 / (1.7 sin(theta)) = 12.900000 x 0.983200 x 50.000000 x 1.000000^2 / (1.7 x 0.707107) = 527.554900`
- `IPB axial-equivalent base = Qu_IPB x Qf_IPB x Fy x T^2 / (1.7 sin(theta)) = 523.047718`
- `IPB capacity = base x 0.8 x d = 523.047718 x 0.8 x 24.0 = 10042.516184`
- `OPB axial-equivalent base = Qu_OPB x Qf_OPB x Fy x T^2 / (1.7 sin(theta)) = 530.259209`
- `OPB capacity = base x 0.8 x d = 530.259209 x 0.8 x 24.0 = 10180.976810`

#### 5. Utilization Calculation
- `axial demand / capacity = |150.0| / 527.554900 = 0.284331`
- `axial interaction term = 0.183543`
- `IPB demand / capacity = 800.0 / 10042.516184 = 0.079661`
- `IPB term = (0.079661)^2 = 0.006346`
- `OPB demand / capacity = 300.0 / 10180.976810 = 0.029467`
- `OPB term = (0.029467)^2 = 0.000868`
- `final utilization = axial term + IPB term + OPB term = 0.183543 + 0.006346 + 0.000868 = 0.190757`

#### 6. Pass / Fail
- `hand status = PASS`
- `python status = PASS`
- `warnings/errors = Positive gap detected. K-joint gap effects are included through Qg where applicable.`

#### 7. Comparison Table

| Quantity | Python | Hand | Difference | Percent Difference |
|---|---:|---:|---:|---:|
| Axial capacity | 527.554900 | 527.554900 | 0.000000 | 0.000000% |
| IPB capacity | 10042.516184 | 10042.516184 | 0.000000 | 0.000000% |
| OPB capacity | 10180.976810 | 10180.976810 | 0.000000 | 0.000000% |
| Final utilization | 0.190757 | 0.190757 | 0.000000 | 0.000000% |
| Status | PASS | PASS | - | - |

#### 8. Acceptance Check
- `capacity tolerance check = pass`
- `utilization tolerance check = pass`
- `status exact match = pass`
- `branch selection exact match = pass`
- `conclusion = accepted`

## D. K vs Cross differentiation case

### K branch

#### 1. Input Summary
- `D = 48.0`
- `T = 1.0`
- `d = 36.0`
- `t = 0.75`
- `theta = 45.0 deg`
- `gap = 4.0`
- `axial = 150.0`
- `IPB = 800.0`
- `OPB = 300.0`
- `yield strength chord = 50.0`
- `yield strength brace = not used by current implementation`
- `chord stress inputs = axial 4.0, IPB 2.0, OPB 1.0`
- `unit system = inch-kip-ksi`

#### 2. Geometry Ratios
- `beta = d / D = 36.0 / 48.0 = 0.750000`
- `gamma = D / (2T) = 48.0 / (2 x 1.0) = 24.000000`
- `tau = t / T = 0.75 / 1.0 = 0.750000`
- `sin(theta) = sin(45.0) = 0.707107`
- `cos(theta) = cos(45.0) = 0.707107`
- `gap ratio = gap / T = 4.0 / 1.0 = 4.000000`
- `chord stress ratio a^2 = (4.0^2 + 2.0^2 + 1.0^2) / (30.000000^2) = 0.023333`

#### 3. Classification Check
- `selected class = K`
- `reason = Brace load is primarily balanced by braces on the same side and same plane.`
- `API branch = simple_joint_nominal_load/k/axial_tension/gap-qg`
- `axial branch = axial_tension`
- `path note = K-gap`

#### 4. Capacity Calculation
- `Qb = 1.065956`
- `Qg = 1.400000`
- `Qf_axial = 0.983200`
- `Qf_IPB = 0.974800`
- `Qf_OPB = 0.988240`
- `Qu_axial = 24.710000`
- `Qu_IPB = 17.650000`
- `Qu_OPB = 17.650000`
- `axial capacity = Qu_axial x Qf_axial x Fy x T^2 / (1.7 sin(theta)) = 24.710000 x 0.983200 x 50.000000 x 1.000000^2 / (1.7 x 0.707107) = 1010.533455`
- `IPB axial-equivalent base = Qu_IPB x Qf_IPB x Fy x T^2 / (1.7 sin(theta)) = 715.642808`
- `IPB capacity = base x 0.8 x d = 715.642808 x 0.8 x 36.0 = 20610.512867`
- `OPB axial-equivalent base = Qu_OPB x Qf_OPB x Fy x T^2 / (1.7 sin(theta)) = 725.509693`
- `OPB capacity = base x 0.8 x d = 725.509693 x 0.8 x 36.0 = 20894.679150`

#### 5. Utilization Calculation
- `axial demand / capacity = |150.0| / 1010.533455 = 0.148436`
- `axial interaction term = 0.094848`
- `IPB demand / capacity = 800.0 / 20610.512867 = 0.038815`
- `IPB term = (0.038815)^2 = 0.001507`
- `OPB demand / capacity = 300.0 / 20894.679150 = 0.014358`
- `OPB term = (0.014358)^2 = 0.000206`
- `final utilization = axial term + IPB term + OPB term = 0.094848 + 0.001507 + 0.000206 = 0.096561`

#### 6. Pass / Fail
- `hand status = PASS`
- `python status = PASS`
- `warnings/errors = Positive gap detected. K-joint gap effects are included through Qg where applicable.`

#### 7. Comparison Table

| Quantity | Python | Hand | Difference | Percent Difference |
|---|---:|---:|---:|---:|
| Axial capacity | 1010.533455 | 1010.533455 | 0.000000 | 0.000000% |
| IPB capacity | 20610.512867 | 20610.512867 | 0.000000 | 0.000000% |
| OPB capacity | 20894.679150 | 20894.679150 | 0.000000 | 0.000000% |
| Final utilization | 0.096561 | 0.096561 | 0.000000 | 0.000000% |
| Status | PASS | PASS | - | - |

#### 8. Acceptance Check
- `capacity tolerance check = pass`
- `utilization tolerance check = pass`
- `status exact match = pass`
- `branch selection exact match = pass`
- `conclusion = accepted`

### Cross branch

#### 1. Input Summary
- `D = 48.0`
- `T = 1.0`
- `d = 36.0`
- `t = 0.75`
- `theta = 45.0 deg`
- `gap = 4.0`
- `axial = 150.0`
- `IPB = 800.0`
- `OPB = 300.0`
- `yield strength chord = 50.0`
- `yield strength brace = not used by current implementation`
- `chord stress inputs = axial 4.0, IPB 2.0, OPB 1.0`
- `unit system = inch-kip-ksi`

#### 2. Geometry Ratios
- `beta = d / D = 36.0 / 48.0 = 0.750000`
- `gamma = D / (2T) = 48.0 / (2 x 1.0) = 24.000000`
- `tau = t / T = 0.75 / 1.0 = 0.750000`
- `sin(theta) = sin(45.0) = 0.707107`
- `cos(theta) = cos(45.0) = 0.707107`
- `gap ratio = gap / T = 4.0 / 1.0 = 4.000000`
- `chord stress ratio a^2 = (4.0^2 + 2.0^2 + 1.0^2) / (30.000000^2) = 0.023333`

#### 3. Classification Check
- `selected class = Cross`
- `reason = Brace load is primarily transferred through the chord to braces on the opposite side.`
- `API branch = simple_joint_nominal_load/cross/axial_tension`
- `axial branch = axial_tension`
- `path note = Cross`

#### 4. Capacity Calculation
- `Qb = 1.065956`
- `Qg = 1.400000`
- `Qf_axial = 0.983200`
- `Qf_IPB = 0.974800`
- `Qf_OPB = 0.988240`
- `Qu_axial = 17.650000`
- `Qu_IPB = 17.650000`
- `Qu_OPB = 17.650000`
- `axial capacity = Qu_axial x Qf_axial x Fy x T^2 / (1.7 sin(theta)) = 17.650000 x 0.983200 x 50.000000 x 1.000000^2 / (1.7 x 0.707107) = 721.809611`
- `IPB axial-equivalent base = Qu_IPB x Qf_IPB x Fy x T^2 / (1.7 sin(theta)) = 715.642808`
- `IPB capacity = base x 0.8 x d = 715.642808 x 0.8 x 36.0 = 20610.512867`
- `OPB axial-equivalent base = Qu_OPB x Qf_OPB x Fy x T^2 / (1.7 sin(theta)) = 725.509693`
- `OPB capacity = base x 0.8 x d = 725.509693 x 0.8 x 36.0 = 20894.679150`

#### 5. Utilization Calculation
- `axial demand / capacity = |150.0| / 721.809611 = 0.207811`
- `axial interaction term = 0.133268`
- `IPB demand / capacity = 800.0 / 20610.512867 = 0.038815`
- `IPB term = (0.038815)^2 = 0.001507`
- `OPB demand / capacity = 300.0 / 20894.679150 = 0.014358`
- `OPB term = (0.014358)^2 = 0.000206`
- `final utilization = axial term + IPB term + OPB term = 0.133268 + 0.001507 + 0.000206 = 0.134981`

#### 6. Pass / Fail
- `hand status = PASS`
- `python status = PASS`
- `warnings/errors = Positive gap detected. K-joint gap effects are included through Qg where applicable.`

#### 7. Comparison Table

| Quantity | Python | Hand | Difference | Percent Difference |
|---|---:|---:|---:|---:|
| Axial capacity | 721.809611 | 721.809611 | 0.000000 | 0.000000% |
| IPB capacity | 20610.512867 | 20610.512867 | 0.000000 | 0.000000% |
| OPB capacity | 20894.679150 | 20894.679150 | 0.000000 | 0.000000% |
| Final utilization | 0.134981 | 0.134981 | 0.000000 | 0.000000% |
| Status | PASS | PASS | - | - |

#### 8. Acceptance Check
- `capacity tolerance check = pass`
- `utilization tolerance check = pass`
- `status exact match = pass`
- `branch selection exact match = pass`
- `conclusion = accepted`

## E. Tension vs compression axial load case

### Tension

#### 1. Input Summary
- `D = 48.0`
- `T = 1.0`
- `d = 24.0`
- `t = 0.75`
- `theta = 45.0 deg`
- `gap = 8.0`
- `axial = 150.0`
- `IPB = 800.0`
- `OPB = 300.0`
- `yield strength chord = 50.0`
- `yield strength brace = not used by current implementation`
- `chord stress inputs = axial 4.0, IPB 2.0, OPB 1.0`
- `unit system = inch-kip-ksi`

#### 2. Geometry Ratios
- `beta = d / D = 24.0 / 48.0 = 0.500000`
- `gamma = D / (2T) = 48.0 / (2 x 1.0) = 24.000000`
- `tau = t / T = 0.75 / 1.0 = 0.750000`
- `sin(theta) = sin(45.0) = 0.707107`
- `cos(theta) = cos(45.0) = 0.707107`
- `gap ratio = gap / T = 8.0 / 1.0 = 8.000000`
- `chord stress ratio a^2 = (4.0^2 + 2.0^2 + 1.0^2) / (30.000000^2) = 0.023333`

#### 3. Classification Check
- `selected class = T/Y`
- `reason = Brace load is primarily carried by chord beam shear, so the brace behaves as T/Y.`
- `API branch = simple_joint_nominal_load/ty/axial_tension`
- `axial branch = axial_tension`
- `path note = T/Y`

#### 4. Capacity Calculation
- `Qb = 1.000000`
- `Qg = 1.000000`
- `Qf_axial = 0.983200`
- `Qf_IPB = 0.974800`
- `Qf_OPB = 0.988240`
- `Qu_axial = 12.900000`
- `Qu_IPB = 6.900000`
- `Qu_OPB = 6.900000`
- `axial capacity = Qu_axial x Qf_axial x Fy x T^2 / (1.7 sin(theta)) = 12.900000 x 0.983200 x 50.000000 x 1.000000^2 / (1.7 x 0.707107) = 527.554900`
- `IPB axial-equivalent base = Qu_IPB x Qf_IPB x Fy x T^2 / (1.7 sin(theta)) = 279.769710`
- `IPB capacity = base x 0.8 x d = 279.769710 x 0.8 x 24.0 = 5371.578424`
- `OPB axial-equivalent base = Qu_OPB x Qf_OPB x Fy x T^2 / (1.7 sin(theta)) = 283.627019`
- `OPB capacity = base x 0.8 x d = 283.627019 x 0.8 x 24.0 = 5445.638759`

#### 5. Utilization Calculation
- `axial demand / capacity = |150.0| / 527.554900 = 0.284331`
- `axial interaction term = 0.183543`
- `IPB demand / capacity = 800.0 / 5371.578424 = 0.148932`
- `IPB term = (0.148932)^2 = 0.022181`
- `OPB demand / capacity = 300.0 / 5445.638759 = 0.055090`
- `OPB term = (0.055090)^2 = 0.003035`
- `final utilization = axial term + IPB term + OPB term = 0.183543 + 0.022181 + 0.003035 = 0.208758`

#### 6. Pass / Fail
- `hand status = PASS`
- `python status = PASS`
- `warnings/errors = Positive gap detected. K-joint gap effects are included through Qg where applicable.`

#### 7. Comparison Table

| Quantity | Python | Hand | Difference | Percent Difference |
|---|---:|---:|---:|---:|
| Axial capacity | 527.554900 | 527.554900 | 0.000000 | 0.000000% |
| IPB capacity | 5371.578424 | 5371.578424 | 0.000000 | 0.000000% |
| OPB capacity | 5445.638759 | 5445.638759 | 0.000000 | 0.000000% |
| Final utilization | 0.208758 | 0.208758 | 0.000000 | 0.000000% |
| Status | PASS | PASS | - | - |

#### 8. Acceptance Check
- `capacity tolerance check = pass`
- `utilization tolerance check = pass`
- `status exact match = pass`
- `branch selection exact match = pass`
- `conclusion = accepted`

### Compression

#### 1. Input Summary
- `D = 48.0`
- `T = 1.0`
- `d = 24.0`
- `t = 0.75`
- `theta = 45.0 deg`
- `gap = 8.0`
- `axial = -150.0`
- `IPB = 800.0`
- `OPB = 300.0`
- `yield strength chord = 50.0`
- `yield strength brace = not used by current implementation`
- `chord stress inputs = axial 4.0, IPB 2.0, OPB 1.0`
- `unit system = inch-kip-ksi`

#### 2. Geometry Ratios
- `beta = d / D = 24.0 / 48.0 = 0.500000`
- `gamma = D / (2T) = 48.0 / (2 x 1.0) = 24.000000`
- `tau = t / T = 0.75 / 1.0 = 0.750000`
- `sin(theta) = sin(45.0) = 0.707107`
- `cos(theta) = cos(45.0) = 0.707107`
- `gap ratio = gap / T = 8.0 / 1.0 = 8.000000`
- `chord stress ratio a^2 = (4.0^2 + 2.0^2 + 1.0^2) / (30.000000^2) = 0.023333`

#### 3. Classification Check
- `selected class = T/Y`
- `reason = Brace load is primarily carried by chord beam shear, so the brace behaves as T/Y.`
- `API branch = simple_joint_nominal_load/ty/axial_compression`
- `axial branch = axial_compression`
- `path note = T/Y`

#### 4. Capacity Calculation
- `Qb = 1.000000`
- `Qg = 1.000000`
- `Qf_axial = 0.983200`
- `Qf_IPB = 0.974800`
- `Qf_OPB = 0.988240`
- `Qu_axial = 12.900000`
- `Qu_IPB = 6.900000`
- `Qu_OPB = 6.900000`
- `axial capacity = Qu_axial x Qf_axial x Fy x T^2 / (1.7 sin(theta)) = 12.900000 x 0.983200 x 50.000000 x 1.000000^2 / (1.7 x 0.707107) = 527.554900`
- `IPB axial-equivalent base = Qu_IPB x Qf_IPB x Fy x T^2 / (1.7 sin(theta)) = 279.769710`
- `IPB capacity = base x 0.8 x d = 279.769710 x 0.8 x 24.0 = 5371.578424`
- `OPB axial-equivalent base = Qu_OPB x Qf_OPB x Fy x T^2 / (1.7 sin(theta)) = 283.627019`
- `OPB capacity = base x 0.8 x d = 283.627019 x 0.8 x 24.0 = 5445.638759`

#### 5. Utilization Calculation
- `axial demand / capacity = |-150.0| / 527.554900 = 0.284331`
- `axial interaction term = 0.183543`
- `IPB demand / capacity = 800.0 / 5371.578424 = 0.148932`
- `IPB term = (0.148932)^2 = 0.022181`
- `OPB demand / capacity = 300.0 / 5445.638759 = 0.055090`
- `OPB term = (0.055090)^2 = 0.003035`
- `final utilization = axial term + IPB term + OPB term = 0.183543 + 0.022181 + 0.003035 = 0.208758`

#### 6. Pass / Fail
- `hand status = PASS`
- `python status = PASS`
- `warnings/errors = Positive gap detected. K-joint gap effects are included through Qg where applicable.`

#### 7. Comparison Table

| Quantity | Python | Hand | Difference | Percent Difference |
|---|---:|---:|---:|---:|
| Axial capacity | 527.554900 | 527.554900 | 0.000000 | 0.000000% |
| IPB capacity | 5371.578424 | 5371.578424 | 0.000000 | 0.000000% |
| OPB capacity | 5445.638759 | 5445.638759 | 0.000000 | 0.000000% |
| Final utilization | 0.208758 | 0.208758 | 0.000000 | 0.000000% |
| Status | PASS | PASS | - | - |

#### 8. Acceptance Check
- `capacity tolerance check = pass`
- `utilization tolerance check = pass`
- `status exact match = pass`
- `branch selection exact match = pass`
- `conclusion = accepted`

## F. Unit consistency case

### Reference inch-kip-ksi

#### 1. Input Summary
- `D = 48.0`
- `T = 1.0`
- `d = 24.0`
- `t = 0.75`
- `theta = 45.0 deg`
- `gap = 8.0`
- `axial = 150.0`
- `IPB = 800.0`
- `OPB = 300.0`
- `yield strength chord = 50.0`
- `yield strength brace = not used by current implementation`
- `chord stress inputs = axial 4.0, IPB 2.0, OPB 1.0`
- `unit system = inch-kip-ksi`

#### 2. Geometry Ratios
- `beta = d / D = 24.0 / 48.0 = 0.500000`
- `gamma = D / (2T) = 48.0 / (2 x 1.0) = 24.000000`
- `tau = t / T = 0.75 / 1.0 = 0.750000`
- `sin(theta) = sin(45.0) = 0.707107`
- `cos(theta) = cos(45.0) = 0.707107`
- `gap ratio = gap / T = 8.0 / 1.0 = 8.000000`
- `chord stress ratio a^2 = (4.0^2 + 2.0^2 + 1.0^2) / (30.000000^2) = 0.023333`

#### 3. Classification Check
- `selected class = T/Y`
- `reason = Brace load is primarily carried by chord beam shear, so the brace behaves as T/Y.`
- `API branch = simple_joint_nominal_load/ty/axial_tension`
- `axial branch = axial_tension`
- `path note = T/Y`

#### 4. Capacity Calculation
- `Qb = 1.000000`
- `Qg = 1.000000`
- `Qf_axial = 0.983200`
- `Qf_IPB = 0.974800`
- `Qf_OPB = 0.988240`
- `Qu_axial = 12.900000`
- `Qu_IPB = 6.900000`
- `Qu_OPB = 6.900000`
- `axial capacity = Qu_axial x Qf_axial x Fy x T^2 / (1.7 sin(theta)) = 12.900000 x 0.983200 x 50.000000 x 1.000000^2 / (1.7 x 0.707107) = 527.554900`
- `IPB axial-equivalent base = Qu_IPB x Qf_IPB x Fy x T^2 / (1.7 sin(theta)) = 279.769710`
- `IPB capacity = base x 0.8 x d = 279.769710 x 0.8 x 24.0 = 5371.578424`
- `OPB axial-equivalent base = Qu_OPB x Qf_OPB x Fy x T^2 / (1.7 sin(theta)) = 283.627019`
- `OPB capacity = base x 0.8 x d = 283.627019 x 0.8 x 24.0 = 5445.638759`

#### 5. Utilization Calculation
- `axial demand / capacity = |150.0| / 527.554900 = 0.284331`
- `axial interaction term = 0.183543`
- `IPB demand / capacity = 800.0 / 5371.578424 = 0.148932`
- `IPB term = (0.148932)^2 = 0.022181`
- `OPB demand / capacity = 300.0 / 5445.638759 = 0.055090`
- `OPB term = (0.055090)^2 = 0.003035`
- `final utilization = axial term + IPB term + OPB term = 0.183543 + 0.022181 + 0.003035 = 0.208758`

#### 6. Pass / Fail
- `hand status = PASS`
- `python status = PASS`
- `warnings/errors = Positive gap detected. K-joint gap effects are included through Qg where applicable.`

#### 7. Comparison Table

| Quantity | Python | Hand | Difference | Percent Difference |
|---|---:|---:|---:|---:|
| Axial capacity | 527.554900 | 527.554900 | 0.000000 | 0.000000% |
| IPB capacity | 5371.578424 | 5371.578424 | 0.000000 | 0.000000% |
| OPB capacity | 5445.638759 | 5445.638759 | 0.000000 | 0.000000% |
| Final utilization | 0.208758 | 0.208758 | 0.000000 | 0.000000% |
| Status | PASS | PASS | - | - |

#### 8. Acceptance Check
- `capacity tolerance check = pass`
- `utilization tolerance check = pass`
- `status exact match = pass`
- `branch selection exact match = pass`
- `conclusion = accepted`

### Converted mm-N-MPa

#### 1. Input Summary
- `D = 1219.1999999999998`
- `T = 25.4`
- `d = 609.5999999999999`
- `t = 19.049999999999997`
- `theta = 45.0 deg`
- `gap = 203.2`
- `axial = 667233.2422890749`
- `IPB = 90387863.22209334`
- `OPB = 33895448.708285004`
- `yield strength chord = 344.73786465841806`
- `yield strength brace = not used by current implementation`
- `chord stress inputs = axial 27.579029172673444, IPB 13.789514586336722, OPB 6.894757293168361`
- `unit system = mm-N-MPa`

#### 2. Geometry Ratios
- `beta = d / D = 609.5999999999999 / 1219.1999999999998 = 0.500000`
- `gamma = D / (2T) = 1219.1999999999998 / (2 x 25.4) = 24.000000`
- `tau = t / T = 19.049999999999997 / 25.4 = 0.750000`
- `sin(theta) = sin(45.0) = 0.707107`
- `cos(theta) = cos(45.0) = 0.707107`
- `gap ratio = gap / T = 203.2 / 25.4 = 8.000000`
- `chord stress ratio a^2 = (27.579029172673444^2 + 13.789514586336722^2 + 6.894757293168361^2) / (206.842719^2) = 0.023333`

#### 3. Classification Check
- `selected class = T/Y`
- `reason = Brace load is primarily carried by chord beam shear, so the brace behaves as T/Y.`
- `API branch = simple_joint_nominal_load/ty/axial_tension`
- `axial branch = axial_tension`
- `path note = T/Y`

#### 4. Capacity Calculation
- `Qb = 1.000000`
- `Qg = 1.000000`
- `Qf_axial = 0.983200`
- `Qf_IPB = 0.974800`
- `Qf_OPB = 0.988240`
- `Qu_axial = 12.900000`
- `Qu_IPB = 6.900000`
- `Qu_OPB = 6.900000`
- `axial capacity = Qu_axial x Qf_axial x Fy x T^2 / (1.7 sin(theta)) = 12.900000 x 0.983200 x 344.737865 x 25.400000^2 / (1.7 x 0.707107) = 2346681.108288`
- `IPB axial-equivalent base = Qu_IPB x Qf_IPB x Fy x T^2 / (1.7 sin(theta)) = 1244477.669505`
- `IPB capacity = base x 0.8 x d = 1244477.669505 x 0.8 x 609.5999999999999 = 606906869.864210`
- `OPB axial-equivalent base = Qu_OPB x Qf_OPB x Fy x T^2 / (1.7 sin(theta)) = 1261635.835158`
- `OPB capacity = base x 0.8 x d = 1261635.835158 x 0.8 x 609.5999999999999 = 615274564.089667`

#### 5. Utilization Calculation
- `axial demand / capacity = |667233.2422890749| / 2346681.108288 = 0.284331`
- `axial interaction term = 0.183543`
- `IPB demand / capacity = 90387863.22209334 / 606906869.864210 = 0.148932`
- `IPB term = (0.148932)^2 = 0.022181`
- `OPB demand / capacity = 33895448.708285004 / 615274564.089667 = 0.055090`
- `OPB term = (0.055090)^2 = 0.003035`
- `final utilization = axial term + IPB term + OPB term = 0.183543 + 0.022181 + 0.003035 = 0.208758`

#### 6. Pass / Fail
- `hand status = PASS`
- `python status = PASS`
- `warnings/errors = Positive gap detected. K-joint gap effects are included through Qg where applicable.`

#### 7. Comparison Table

| Quantity | Python | Hand | Difference | Percent Difference |
|---|---:|---:|---:|---:|
| Axial capacity | 2346681.108288 | 2346681.108288 | 0.000000 | 0.000000% |
| IPB capacity | 606906869.864210 | 606906869.864210 | 0.000000 | 0.000000% |
| OPB capacity | 615274564.089667 | 615274564.089667 | 0.000000 | 0.000000% |
| Final utilization | 0.208758 | 0.208758 | 0.000000 | 0.000000% |
| Status | PASS | PASS | - | - |

#### 8. Acceptance Check
- `capacity tolerance check = pass`
- `utilization tolerance check = pass`
- `status exact match = pass`
- `branch selection exact match = pass`
- `conclusion = accepted`

## G. Overload FAIL case

### Severe axial overload

#### 1. Input Summary
- `D = 48.0`
- `T = 1.0`
- `d = 24.0`
- `t = 0.75`
- `theta = 45.0 deg`
- `gap = 8.0`
- `axial = 1000.0`
- `IPB = 0.0`
- `OPB = 0.0`
- `yield strength chord = 50.0`
- `yield strength brace = not used by current implementation`
- `chord stress inputs = axial 4.0, IPB 2.0, OPB 1.0`
- `unit system = inch-kip-ksi`

#### 2. Geometry Ratios
- `beta = d / D = 24.0 / 48.0 = 0.500000`
- `gamma = D / (2T) = 48.0 / (2 x 1.0) = 24.000000`
- `tau = t / T = 0.75 / 1.0 = 0.750000`
- `sin(theta) = sin(45.0) = 0.707107`
- `cos(theta) = cos(45.0) = 0.707107`
- `gap ratio = gap / T = 8.0 / 1.0 = 8.000000`
- `chord stress ratio a^2 = (4.0^2 + 2.0^2 + 1.0^2) / (30.000000^2) = 0.023333`

#### 3. Classification Check
- `selected class = T/Y`
- `reason = Brace load is primarily carried by chord beam shear, so the brace behaves as T/Y.`
- `API branch = simple_joint_nominal_load/ty/axial_tension`
- `axial branch = axial_tension`
- `path note = T/Y`

#### 4. Capacity Calculation
- `Qb = 1.000000`
- `Qg = 1.000000`
- `Qf_axial = 0.983200`
- `Qf_IPB = 0.974800`
- `Qf_OPB = 0.988240`
- `Qu_axial = 12.900000`
- `Qu_IPB = 6.900000`
- `Qu_OPB = 6.900000`
- `axial capacity = Qu_axial x Qf_axial x Fy x T^2 / (1.7 sin(theta)) = 12.900000 x 0.983200 x 50.000000 x 1.000000^2 / (1.7 x 0.707107) = 527.554900`
- `IPB axial-equivalent base = Qu_IPB x Qf_IPB x Fy x T^2 / (1.7 sin(theta)) = 279.769710`
- `IPB capacity = base x 0.8 x d = 279.769710 x 0.8 x 24.0 = 5371.578424`
- `OPB axial-equivalent base = Qu_OPB x Qf_OPB x Fy x T^2 / (1.7 sin(theta)) = 283.627019`
- `OPB capacity = base x 0.8 x d = 283.627019 x 0.8 x 24.0 = 5445.638759`

#### 5. Utilization Calculation
- `axial demand / capacity = |1000.0| / 527.554900 = 1.895537`
- `axial interaction term = 1.895537`
- `IPB demand / capacity = 0.0 / 5371.578424 = 0.000000`
- `IPB term = (0.000000)^2 = 0.000000`
- `OPB demand / capacity = 0.0 / 5445.638759 = 0.000000`
- `OPB term = (0.000000)^2 = 0.000000`
- `final utilization = axial term + IPB term + OPB term = 1.895537 + 0.000000 + 0.000000 = 1.895537`

#### 6. Pass / Fail
- `hand status = FAIL`
- `python status = FAIL`
- `warnings/errors = Positive gap detected. K-joint gap effects are included through Qg where applicable.`

#### 7. Comparison Table

| Quantity | Python | Hand | Difference | Percent Difference |
|---|---:|---:|---:|---:|
| Axial capacity | 527.554900 | 527.554900 | 0.000000 | 0.000000% |
| IPB capacity | 5371.578424 | 5371.578424 | 0.000000 | 0.000000% |
| OPB capacity | 5445.638759 | 5445.638759 | 0.000000 | 0.000000% |
| Final utilization | 1.895537 | 1.895537 | 0.000000 | 0.000000% |
| Status | FAIL | FAIL | - | - |

#### 8. Acceptance Check
- `capacity tolerance check = pass`
- `utilization tolerance check = pass`
- `status exact match = pass`
- `branch selection exact match = pass`
- `conclusion = accepted`

## H. Invalid geometry case

### Zero chord diameter

#### 1. Input Summary
- `D = 0.0`
- `T = 1.0`
- `d = 24.0`
- `t = 0.75`
- `theta = 45.0 deg`
- `gap = 8.0`
- `axial = 150.0`
- `IPB = 800.0`
- `OPB = 300.0`
- `yield strength chord = 50.0`
- `yield strength brace = not used by current implementation`
- `chord stress inputs = axial 4.0, IPB 2.0, OPB 1.0`
- `unit system = inch-kip-ksi`

#### 2. Geometry Ratios
- Geometry blocked before ratio evaluation. Warnings/errors: `Chord diameter must be positive.`

#### 3. Classification Check
- `selected class = N/A`
- `reason = Geometry validation failed before classification.`
- `API branch = geometry_validation`

#### 4. Capacity Calculation
- No capacity calculation performed because status is `INVALID`.

#### 5. Utilization Calculation
- No utilization calculation performed because the case is invalid.

#### 6. Pass / Fail
- `hand status = INVALID`
- `python status = INVALID`
- `warnings/errors = Chord diameter must be positive.`

#### 7. Comparison Table

| Quantity | Python | Hand | Difference | Percent Difference |
|---|---:|---:|---:|---:|
| Axial capacity | - | - | - | - |
| IPB capacity | - | - | - | - |
| OPB capacity | - | - | - | - |
| Final utilization | - | - | - | - |
| Status | INVALID | INVALID | - | - |

#### 8. Acceptance Check
- `branch selection exact match = not applicable`
- `status exact match = yes`
- `conclusion = accepted`

## Final Conclusion
The selected hand calculations reproduce the current Python implementation for the tested cases within the requested tolerance. The arithmetic for capacities, utilization, governing term selection, and pass/fail decisions is therefore validated for these checkpoints. The overall conclusion remains `partially validates`, not `fully validates`, because the code includes implementation-specific modeling choices such as simplified classification inputs, warning policies, and an overload extension to the axial interaction term.
