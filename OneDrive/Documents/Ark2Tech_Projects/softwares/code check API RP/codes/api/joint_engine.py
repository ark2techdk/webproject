from __future__ import annotations

from dataclasses import dataclass

from .tubular_joints import (
    BraceLoads,
    ChordStressState,
    JointClassificationInput,
    JointGeometry,
    allowable_nominal_axial_load,
    allowable_nominal_bending_moment,
    check_simple_joint_nominal_load,
    classify_joint_load_path,
    validate_joint_geometry,
)


@dataclass(frozen=True)
class JointModelRecord:
    """
    Static joint data owned by the structural model.

    This is the part that normally lives with the solver model database.
    """

    joint_id: str
    brace_id: str
    geometry: JointGeometry
    yield_strength_chord: float
    chord_has_diaphragms: bool = False


@dataclass(frozen=True)
class JointAnalysisRecord:
    """
    Per-load-case analysis results produced by the solver/post-processor.
    """

    joint_id: str
    brace_id: str
    load_case: str
    brace_loads: BraceLoads
    chord_stress_state: ChordStressState
    classification_input: JointClassificationInput
    increased_allowable: bool = False


@dataclass(frozen=True)
class JointCodeCheckResultDetailed:
    joint_id: str
    brace_id: str
    load_case: str
    governing_joint_type: str
    k_portion: float
    ty_portion: float
    cross_portion: float
    geometry_is_valid: bool
    geometry_warnings: tuple[str, ...]
    axial_capacity: float
    in_plane_bending_capacity: float
    out_of_plane_bending_capacity: float
    utilization: float
    passed: bool


class TubularJointCheckEngine:
    """
    Embedded code-check engine for SACS-style workflows.

    The solver owns the structural model and analysis results.
    This engine reads those normalized records and executes the
    API RP 2A-WSD tubular-joint nominal-load checks.
    """

    def run_case(
        self,
        model_record: JointModelRecord,
        analysis_record: JointAnalysisRecord,
    ) -> JointCodeCheckResultDetailed:
        if model_record.joint_id != analysis_record.joint_id:
            raise ValueError("Joint ID mismatch between model and analysis records.")
        if model_record.brace_id != analysis_record.brace_id:
            raise ValueError("Brace ID mismatch between model and analysis records.")

        geometry_validation = validate_joint_geometry(model_record.geometry)
        if not geometry_validation.valid:
            joined_errors = "; ".join(geometry_validation.errors)
            raise ValueError(
                f"Invalid geometry for joint {model_record.joint_id!r}, brace "
                f"{model_record.brace_id!r}: {joined_errors}"
            )

        classification = classify_joint_load_path(analysis_record.classification_input)
        portions = {
            "k": classification.k_portion,
            "ty": classification.ty_portion,
            "cross": classification.cross_portion,
        }

        axial_component = (
            "axial_tension" if analysis_record.brace_loads.axial >= 0.0 else "axial_compression"
        )

        axial_capacity = self._weighted_axial_capacity(
            portions=portions,
            geometry=model_record.geometry,
            chord_stress_state=analysis_record.chord_stress_state,
            yield_strength_chord=model_record.yield_strength_chord,
            load_component=axial_component,
            increased_allowable=analysis_record.increased_allowable,
            chord_has_diaphragms=model_record.chord_has_diaphragms,
        )
        in_plane_bending_capacity = self._weighted_bending_capacity(
            portions=portions,
            geometry=model_record.geometry,
            chord_stress_state=analysis_record.chord_stress_state,
            yield_strength_chord=model_record.yield_strength_chord,
            load_component="in_plane_bending",
            increased_allowable=analysis_record.increased_allowable,
            chord_has_diaphragms=model_record.chord_has_diaphragms,
        )
        out_of_plane_bending_capacity = self._weighted_bending_capacity(
            portions=portions,
            geometry=model_record.geometry,
            chord_stress_state=analysis_record.chord_stress_state,
            yield_strength_chord=model_record.yield_strength_chord,
            load_component="out_of_plane_bending",
            increased_allowable=analysis_record.increased_allowable,
            chord_has_diaphragms=model_record.chord_has_diaphragms,
        )

        nominal_result = check_simple_joint_nominal_load(
            axial_load=analysis_record.brace_loads.axial,
            in_plane_bending_moment=analysis_record.brace_loads.in_plane_bending,
            out_of_plane_bending_moment=analysis_record.brace_loads.out_of_plane_bending,
            axial_capacity=axial_capacity,
            in_plane_bending_capacity=in_plane_bending_capacity,
            out_of_plane_bending_capacity=out_of_plane_bending_capacity,
        )

        return JointCodeCheckResultDetailed(
            joint_id=model_record.joint_id,
            brace_id=model_record.brace_id,
            load_case=analysis_record.load_case,
            governing_joint_type=classification.joint_type,
            k_portion=classification.k_portion,
            ty_portion=classification.ty_portion,
            cross_portion=classification.cross_portion,
            geometry_is_valid=geometry_validation.valid,
            geometry_warnings=geometry_validation.warnings,
            axial_capacity=axial_capacity,
            in_plane_bending_capacity=in_plane_bending_capacity,
            out_of_plane_bending_capacity=out_of_plane_bending_capacity,
            utilization=nominal_result.utilization,
            passed=nominal_result.passed,
        )

    def run_all(
        self,
        model_records: list[JointModelRecord],
        analysis_records: list[JointAnalysisRecord],
    ) -> list[JointCodeCheckResultDetailed]:
        model_index = {(record.joint_id, record.brace_id): record for record in model_records}
        results: list[JointCodeCheckResultDetailed] = []

        for analysis_record in analysis_records:
            key = (analysis_record.joint_id, analysis_record.brace_id)
            try:
                model_record = model_index[key]
            except KeyError as exc:
                raise KeyError(
                    "No matching joint model record for analysis record "
                    f"{analysis_record.joint_id!r}/{analysis_record.brace_id!r}."
                ) from exc
            results.append(self.run_case(model_record, analysis_record))

        return results

    def _weighted_axial_capacity(
        self,
        *,
        portions: dict[str, float],
        geometry: JointGeometry,
        chord_stress_state: ChordStressState,
        yield_strength_chord: float,
        load_component: str,
        increased_allowable: bool,
        chord_has_diaphragms: bool,
    ) -> float:
        return sum(
            portion
            * allowable_nominal_axial_load(
                joint_type=joint_type,
                geometry=geometry,
                chord_stress_state=chord_stress_state,
                yield_strength_chord=yield_strength_chord,
                load_component=load_component,
                increased_allowable=increased_allowable,
                chord_has_diaphragms=chord_has_diaphragms,
            )
            for joint_type, portion in portions.items()
            if portion > 0.0
        )

    def _weighted_bending_capacity(
        self,
        *,
        portions: dict[str, float],
        geometry: JointGeometry,
        chord_stress_state: ChordStressState,
        yield_strength_chord: float,
        load_component: str,
        increased_allowable: bool,
        chord_has_diaphragms: bool,
    ) -> float:
        return sum(
            portion
            * allowable_nominal_bending_moment(
                joint_type=joint_type,
                geometry=geometry,
                chord_stress_state=chord_stress_state,
                yield_strength_chord=yield_strength_chord,
                load_component=load_component,
                increased_allowable=increased_allowable,
                chord_has_diaphragms=chord_has_diaphragms,
            )
            for joint_type, portion in portions.items()
            if portion > 0.0
        )
