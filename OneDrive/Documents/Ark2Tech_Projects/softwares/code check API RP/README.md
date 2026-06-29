# Code Check API RP

Starter project for offshore code-check development with a focus on API RP 2A-WSD tubular joints for SACS-style workflows.

## Structure

- `codes/api`: API-based code checks
- `codes/aisc`: AISC-based code checks
- `tests`: automated tests
- `docs`: implementation notes and references
- `examples`: runnable examples

## Current Scope

The first implemented module covers API RP 2A-WSD Section 4.3 tubular joint checks:

- simple tubular joints
- punching shear format
- nominal brace load format
- overlap-joint perpendicular load helper
- embedded joint check engine for solver-owned model/results

## Embedded Workflow

The repo now supports a SACS-style embedded pattern:

- the structural model owns joint geometry and material data
- the solver produces brace forces and chord stresses per load case
- the code-check engine consumes those records directly in-memory

Core embedded entry points:

- `codes/api/joint_engine.py`
- `examples/embedded_tubular_joint_workflow.py`

## Next Steps

- add more joint classes and complex joint handling
- add full solver-side extraction of joint classification and local axis mapping
- extend AISC checks in the parallel folder
