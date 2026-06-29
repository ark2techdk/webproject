from math import isclose

from codes.api.tubular_joints import (
    BraceLoads,
    ChordStressState,
    JointClassificationInput,
    JointGeometry,
    allowable_nominal_axial_load,
    allowable_nominal_bending_moment,
    allowable_punching_shear_stress,
    check_simple_joint_nominal_load,
    check_simple_joint_punching,
    classify_joint_load_path,
    overlap_joint_perpendicular_capacity_nominal,
    overlap_joint_perpendicular_capacity_punching,
    punching_shear_demand,
    simple_joint_qq,
    simple_joint_qu,
    validate_joint_geometry,
)
from codes.api.joint_engine import (
    JointAnalysisRecord,
    JointModelRecord,
    TubularJointCheckEngine,
)


def test_k_joint_axial_tension_qq():
    geometry = JointGeometry(
        chord_diameter=48.0,
        chord_thickness=1.0,
        brace_diameter=24.0,
        brace_thickness=0.75,
        brace_angle_deg=45.0,
        gap=8.0,
    )
    value = simple_joint_qq("k", "axial_tension", geometry)
    assert isclose(value, 1.5, rel_tol=1e-9)


def test_ty_joint_bending_qu():
    geometry = JointGeometry(
        chord_diameter=60.0,
        chord_thickness=1.0,
        brace_diameter=30.0,
        brace_thickness=0.75,
        brace_angle_deg=45.0,
        gap=6.0,
    )
    value = simple_joint_qu("ty", "in_plane_bending", geometry)
    assert isclose(value, 6.9, rel_tol=1e-9)


def test_allowable_punching_shear_uses_qf_reduction():
    geometry = JointGeometry(
        chord_diameter=48.0,
        chord_thickness=1.0,
        brace_diameter=24.0,
        brace_thickness=0.75,
        brace_angle_deg=45.0,
        gap=8.0,
    )
    chord = ChordStressState(axial=5.0, in_plane_bending=3.0, out_of_plane_bending=1.0)
    value = allowable_punching_shear_stress(
        joint_type="k",
        load_component="axial_tension",
        geometry=geometry,
        chord_stress_state=chord,
        yield_strength_chord=50.0,
    )
    assert value > 0.0
    assert value < simple_joint_qq("k", "axial_tension", geometry)


def test_nominal_capacities_are_consistent():
    geometry = JointGeometry(
        chord_diameter=48.0,
        chord_thickness=1.0,
        brace_diameter=24.0,
        brace_thickness=0.75,
        brace_angle_deg=45.0,
        gap=8.0,
    )
    chord = ChordStressState(all_extreme_fibers_tension=True)
    axial = allowable_nominal_axial_load(
        joint_type="k",
        geometry=geometry,
        chord_stress_state=chord,
        yield_strength_chord=50.0,
        load_component="axial_tension",
    )
    bending = allowable_nominal_bending_moment(
        joint_type="k",
        geometry=geometry,
        chord_stress_state=chord,
        yield_strength_chord=50.0,
        load_component="in_plane_bending",
    )
    assert axial > 0.0
    assert bending > 0.0


def test_punching_interaction_passes_for_light_load():
    result = check_simple_joint_punching(
        axial_vp=0.25,
        in_plane_bending_vp=0.20,
        out_of_plane_bending_vp=0.10,
        axial_vpa=1.00,
        in_plane_bending_vpa=1.00,
        out_of_plane_bending_vpa=1.00,
    )
    assert result.passed
    assert result.utilization < 1.0


def test_nominal_interaction_fails_for_heavy_load():
    result = check_simple_joint_nominal_load(
        axial_load=0.90,
        in_plane_bending_moment=0.70,
        out_of_plane_bending_moment=0.40,
        axial_capacity=1.00,
        in_plane_bending_capacity=1.00,
        out_of_plane_bending_capacity=1.00,
    )
    assert not result.passed
    assert result.utilization > 1.0


def test_overlap_capacities_are_positive():
    punching = overlap_joint_perpendicular_capacity_punching(
        allowable_punching_shear_stress_value=2.5,
        chord_thickness=1.0,
        contact_length_on_chord=20.0,
        weld_allowable_shear_stress=12.0,
        weld_effective_throat_or_thinner_brace_thickness=0.5,
        projected_overlap_length_one_side=6.0,
    )
    nominal = overlap_joint_perpendicular_capacity_nominal(
        allowable_axial_load=100.0,
        brace_angle_deg=45.0,
        weld_allowable_shear_stress=12.0,
        weld_effective_throat_or_thinner_brace_thickness=0.5,
        projected_overlap_length_one_side=6.0,
    )
    assert punching > 0.0
    assert nominal > 0.0


def test_punching_shear_demand_matches_equation():
    demand = punching_shear_demand(brace_stress=10.0, brace_thickness=0.75, brace_angle_deg=30.0)
    assert isclose(demand, 3.75, rel_tol=1e-9)


def test_classify_joint_as_k():
    result = classify_joint_load_path(
        JointClassificationInput(
            balanced_by_same_side_braces_ratio=0.85,
            transferred_to_opposite_side_ratio=0.00,
        )
    )
    assert result.joint_type == "k"
    assert isclose(result.k_portion, 0.85, rel_tol=1e-9)
    assert isclose(result.ty_portion, 0.15, rel_tol=1e-9)


def test_classify_joint_as_cross():
    result = classify_joint_load_path(
        JointClassificationInput(
            balanced_by_same_side_braces_ratio=0.10,
            transferred_to_opposite_side_ratio=0.75,
        )
    )
    assert result.joint_type == "cross"
    assert isclose(result.cross_portion, 0.75, rel_tol=1e-9)
    assert isclose(result.ty_portion, 0.15, rel_tol=1e-9)


def test_classify_joint_as_ty():
    result = classify_joint_load_path(
        JointClassificationInput(
            balanced_by_same_side_braces_ratio=0.20,
            transferred_to_opposite_side_ratio=0.10,
        )
    )
    assert result.joint_type == "ty"
    assert isclose(result.ty_portion, 0.70, rel_tol=1e-9)


def test_nominal_interaction_compression_is_nonnegative():
    result = check_simple_joint_nominal_load(
        axial_load=-0.90,
        in_plane_bending_moment=0.70,
        out_of_plane_bending_moment=0.40,
        axial_capacity=1.00,
        in_plane_bending_capacity=1.00,
        out_of_plane_bending_capacity=1.00,
    )
    assert result.utilization >= 0.0


def test_nominal_interaction_rejects_nonpositive_capacity():
    try:
        check_simple_joint_nominal_load(
            axial_load=0.10,
            in_plane_bending_moment=0.20,
            out_of_plane_bending_moment=0.10,
            axial_capacity=0.0,
            in_plane_bending_capacity=1.00,
            out_of_plane_bending_capacity=1.00,
        )
    except ValueError as exc:
        assert "axial_capacity" in str(exc)
    else:
        raise AssertionError("Expected ValueError for nonpositive axial capacity.")


def test_validate_joint_geometry_accepts_normal_case():
    geometry = JointGeometry(
        chord_diameter=48.0,
        chord_thickness=1.0,
        brace_diameter=24.0,
        brace_thickness=0.75,
        brace_angle_deg=45.0,
        gap=8.0,
    )
    result = validate_joint_geometry(geometry)
    assert result.valid
    assert not result.errors


def test_validate_joint_geometry_rejects_invalid_angle():
    geometry = JointGeometry(
        chord_diameter=48.0,
        chord_thickness=1.0,
        brace_diameter=24.0,
        brace_thickness=0.75,
        brace_angle_deg=95.0,
        gap=0.0,
    )
    result = validate_joint_geometry(geometry)
    assert not result.valid
    assert result.errors


def test_embedded_joint_engine_runs_case():
    model_record = JointModelRecord(
        joint_id="J100",
        brace_id="B1",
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
    analysis_record = JointAnalysisRecord(
        joint_id="J100",
        brace_id="B1",
        load_case="LC1",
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
    )

    result = TubularJointCheckEngine().run_case(model_record, analysis_record)

    assert result.joint_id == "J100"
    assert result.brace_id == "B1"
    assert result.load_case == "LC1"
    assert result.governing_joint_type == "k"
    assert result.geometry_is_valid
    assert result.axial_capacity > 0.0
    assert result.in_plane_bending_capacity > 0.0
    assert result.out_of_plane_bending_capacity > 0.0
    assert result.utilization >= 0.0


def test_embedded_joint_engine_runs_multiple_cases():
    model_records = [
        JointModelRecord(
            joint_id="J100",
            brace_id="B1",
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
            brace_id="B1",
            load_case="LC1",
            brace_loads=BraceLoads(axial=120.0, in_plane_bending=500.0, out_of_plane_bending=200.0),
            chord_stress_state=ChordStressState(axial=3.0, in_plane_bending=1.5, out_of_plane_bending=0.5),
            classification_input=JointClassificationInput(
                balanced_by_same_side_braces_ratio=0.70,
                transferred_to_opposite_side_ratio=0.10,
            ),
        ),
        JointAnalysisRecord(
            joint_id="J100",
            brace_id="B1",
            load_case="LC2",
            brace_loads=BraceLoads(axial=-90.0, in_plane_bending=300.0, out_of_plane_bending=150.0),
            chord_stress_state=ChordStressState(axial=2.0, in_plane_bending=1.0, out_of_plane_bending=0.5),
            classification_input=JointClassificationInput(
                balanced_by_same_side_braces_ratio=0.20,
                transferred_to_opposite_side_ratio=0.60,
            ),
        ),
    ]

    results = TubularJointCheckEngine().run_all(model_records, analysis_records)

    assert len(results) == 2
    assert {result.load_case for result in results} == {"LC1", "LC2"}
