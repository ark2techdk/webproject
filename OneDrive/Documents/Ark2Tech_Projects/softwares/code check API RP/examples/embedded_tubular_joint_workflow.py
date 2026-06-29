from pathlib import Path
from pprint import pprint
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from codes.api import (  # noqa: E402
    BraceLoads,
    ChordStressState,
    JointAnalysisRecord,
    JointClassificationInput,
    JointGeometry,
    JointModelRecord,
    TubularJointCheckEngine,
)


def main() -> None:
    # This mirrors a SACS-style embedded workflow:
    # 1. The structural model owns the static joint definition.
    # 2. The solver produces per-load-case brace forces and chord stresses.
    # 3. The code-check engine consumes both directly in-memory.
    model_records = [
        JointModelRecord(
            joint_id="J100",
            brace_id="BR01",
            geometry=JointGeometry(
                chord_diameter=48.0,
                chord_thickness=1.0,
                brace_diameter=24.0,
                brace_thickness=0.75,
                brace_angle_deg=45.0,
                gap=8.0,
            ),
            yield_strength_chord=50.0,
        )
    ]

    analysis_records = [
        JointAnalysisRecord(
            joint_id="J100",
            brace_id="BR01",
            load_case="OPERATING_1",
            brace_loads=BraceLoads(
                axial=150.0,
                in_plane_bending=800.0,
                out_of_plane_bending=300.0,
            ),
            chord_stress_state=ChordStressState(
                axial=4.0,
                in_plane_bending=2.0,
                out_of_plane_bending=1.0,
            ),
            classification_input=JointClassificationInput(
                balanced_by_same_side_braces_ratio=0.80,
                transferred_to_opposite_side_ratio=0.00,
            ),
        ),
        JointAnalysisRecord(
            joint_id="J100",
            brace_id="BR01",
            load_case="STORM_1",
            brace_loads=BraceLoads(
                axial=-95.0,
                in_plane_bending=420.0,
                out_of_plane_bending=180.0,
            ),
            chord_stress_state=ChordStressState(
                axial=3.5,
                in_plane_bending=1.8,
                out_of_plane_bending=0.9,
            ),
            classification_input=JointClassificationInput(
                balanced_by_same_side_braces_ratio=0.25,
                transferred_to_opposite_side_ratio=0.55,
            ),
            increased_allowable=True,
        ),
    ]

    engine = TubularJointCheckEngine()
    results = engine.run_all(model_records, analysis_records)

    for result in results:
        pprint(
            {
                "joint_id": result.joint_id,
                "brace_id": result.brace_id,
                "load_case": result.load_case,
                "governing_joint_type": result.governing_joint_type.upper(),
                "k_portion": result.k_portion,
                "ty_portion": result.ty_portion,
                "cross_portion": result.cross_portion,
                "axial_capacity": result.axial_capacity,
                "in_plane_bending_capacity": result.in_plane_bending_capacity,
                "out_of_plane_bending_capacity": result.out_of_plane_bending_capacity,
                "utilization": result.utilization,
                "passed": result.passed,
                "geometry_warnings": result.geometry_warnings,
            }
        )


if __name__ == "__main__":
    main()
