from pathlib import Path
from pprint import pprint
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from codes.api.tubular_joints import (
    ChordStressState,
    JointClassificationInput,
    JointGeometry,
    allowable_nominal_axial_load,
    allowable_nominal_bending_moment,
    allowable_punching_shear_stress,
    check_simple_joint_nominal_load,
    classify_joint_load_path,
    punching_shear_demand,
)


def main() -> None:
    geometry = JointGeometry(
        chord_diameter=48.0,
        chord_thickness=1.0,
        brace_diameter=24.0,
        brace_thickness=0.75,
        brace_angle_deg=45.0,
        gap=8.0,
    )
    chord_stress = ChordStressState(
        axial=4.0,
        in_plane_bending=2.0,
        out_of_plane_bending=1.0,
    )
    classification = classify_joint_load_path(
        JointClassificationInput(
            balanced_by_same_side_braces_ratio=0.80,
            transferred_to_opposite_side_ratio=0.00,
        )
    )
    joint_type = classification.joint_type

    print(f"Classified joint type before code check: {joint_type.upper()}")
    print(f"Classification summary: {classification.summary}")

    axial_vpa = allowable_punching_shear_stress(
        joint_type=joint_type,
        load_component="axial_tension",
        geometry=geometry,
        chord_stress_state=chord_stress,
        yield_strength_chord=50.0,
    )
    axial_vp = punching_shear_demand(
        brace_stress=12.0,
        brace_thickness=geometry.brace_thickness,
        brace_angle_deg=geometry.brace_angle_deg,
    )

    axial_capacity = allowable_nominal_axial_load(
        joint_type=joint_type,
        geometry=geometry,
        chord_stress_state=chord_stress,
        yield_strength_chord=50.0,
        load_component="axial_tension",
    )
    ipb_capacity = allowable_nominal_bending_moment(
        joint_type=joint_type,
        geometry=geometry,
        chord_stress_state=chord_stress,
        yield_strength_chord=50.0,
        load_component="in_plane_bending",
    )
    opb_capacity = allowable_nominal_bending_moment(
        joint_type=joint_type,
        geometry=geometry,
        chord_stress_state=chord_stress,
        yield_strength_chord=50.0,
        load_component="out_of_plane_bending",
    )

    result = check_simple_joint_nominal_load(
        axial_load=150.0,
        in_plane_bending_moment=800.0,
        out_of_plane_bending_moment=300.0,
        axial_capacity=axial_capacity,
        in_plane_bending_capacity=ipb_capacity,
        out_of_plane_bending_capacity=opb_capacity,
    )

    pprint(
        {
            "joint_type": joint_type,
            "k_portion": classification.k_portion,
            "ty_portion": classification.ty_portion,
            "cross_portion": classification.cross_portion,
            "axial_vp": axial_vp,
            "axial_vpa": axial_vpa,
            "axial_capacity": axial_capacity,
            "ipb_capacity": ipb_capacity,
            "opb_capacity": opb_capacity,
            "joint_utilization": result.utilization,
            "passed": result.passed,
        }
    )


if __name__ == "__main__":
    main()
