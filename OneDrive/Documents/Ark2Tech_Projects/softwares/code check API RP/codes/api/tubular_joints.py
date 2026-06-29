from __future__ import annotations

from dataclasses import dataclass
from math import asin, isfinite, pi, sin


@dataclass(frozen=True)
class JointGeometry:
    """
    Geometry for API RP 2A-WSD Section 4.3 tubular joint checks.

    Dimensions are expected in a consistent unit system.
    """

    chord_diameter: float
    chord_thickness: float
    brace_diameter: float
    brace_thickness: float
    brace_angle_deg: float
    gap: float = 0.0

    @property
    def beta(self) -> float:
        return self.brace_diameter / self.chord_diameter

    @property
    def gamma(self) -> float:
        return self.chord_diameter / (2.0 * self.chord_thickness)

    @property
    def tau(self) -> float:
        return self.brace_thickness / self.chord_thickness

    @property
    def theta_rad(self) -> float:
        return self.brace_angle_deg * pi / 180.0


@dataclass(frozen=True)
class ChordStressState:
    """Nominal chord stresses used for the Qf reduction factor."""

    axial: float = 0.0
    in_plane_bending: float = 0.0
    out_of_plane_bending: float = 0.0
    all_extreme_fibers_tension: bool = False


@dataclass(frozen=True)
class BraceLoads:
    """Brace nominal loads and moments."""

    axial: float = 0.0
    in_plane_bending: float = 0.0
    out_of_plane_bending: float = 0.0


@dataclass(frozen=True)
class JointCheckResult:
    utilization: float
    passed: bool


@dataclass(frozen=True)
class JointClassificationInput:
    """
    Simplified load-path description for one brace in one load case.

    The intent is to classify the brace per API RP 2A-WSD Section 4.3.1.
    """

    balanced_by_same_side_braces_ratio: float = 0.0
    transferred_to_opposite_side_ratio: float = 0.0


@dataclass(frozen=True)
class JointClassificationResult:
    joint_type: str
    k_portion: float
    ty_portion: float
    cross_portion: float
    summary: str


@dataclass(frozen=True)
class GeometryValidationResult:
    valid: bool
    warnings: tuple[str, ...]
    errors: tuple[str, ...]


def _qb(beta: float) -> float:
    if beta <= 0.6:
        return 1.0
    return 0.3 / (beta * (1.0 - 0.833 * beta))


def _qg(gap: float, chord_thickness: float, chord_diameter: float) -> float:
    ratio = gap / chord_thickness
    if ratio <= 20.0:
        return max(1.0, 1.8 - 0.1 * ratio)
    return max(1.0, 1.8 - 4.0 * gap / chord_diameter)


def _qf(
    geometry: JointGeometry,
    stress_state: ChordStressState,
    yield_strength_chord: float,
    load_component: str,
    increased_allowable: bool = False,
) -> float:
    if stress_state.all_extreme_fibers_tension:
        return 1.0

    lambda_map = {
        "axial": 0.030,
        "in_plane_bending": 0.045,
        "out_of_plane_bending": 0.021,
    }
    denom = 0.6 * yield_strength_chord
    if increased_allowable:
        denom *= 4.0 / 3.0
    _validate_positive_capacity("Qf denominator", denom)
    a_squared = (
        stress_state.axial**2
        + stress_state.in_plane_bending**2
        + stress_state.out_of_plane_bending**2
    ) / (denom**2)
    qf = 1.0 - lambda_map[load_component] * geometry.gamma * a_squared
    return max(0.0, qf)


def _validate_positive_capacity(name: str, value: float) -> None:
    if not isfinite(value) or value <= 0.0:
        raise ValueError(f"{name} must be positive and finite; got {value!r}.")


def _validate_nonnegative_utilization(name: str, value: float) -> None:
    if not isfinite(value):
        raise ValueError(f"{name} must be finite; got {value!r}.")
    if value < 0.0:
        raise ValueError(f"{name} must be non-negative; got {value!r}.")


def classify_joint_load_path(classification_input: JointClassificationInput) -> JointClassificationResult:
    """
    Classify a brace as K, T/Y, or cross based on load path.

    API RP 2A-WSD Section 4.3.1 classifies braces by how the punching load
    is carried for the load case, not purely by geometry.
    """

    k_ratio = max(0.0, classification_input.balanced_by_same_side_braces_ratio)
    cross_ratio = max(0.0, classification_input.transferred_to_opposite_side_ratio)

    if k_ratio + cross_ratio > 1.0:
        raise ValueError("The sum of K-path ratio and cross-path ratio cannot exceed 1.0.")

    ty_ratio = max(0.0, 1.0 - k_ratio - cross_ratio)

    portions = {
        "k": k_ratio,
        "ty": ty_ratio,
        "cross": cross_ratio,
    }
    joint_type = max(portions, key=portions.get)

    if joint_type == "k":
        summary = "Brace load is primarily balanced by braces on the same side and same plane."
    elif joint_type == "cross":
        summary = "Brace load is primarily transferred through the chord to braces on the opposite side."
    else:
        summary = "Brace load is primarily carried by chord beam shear, so the brace behaves as T/Y."

    return JointClassificationResult(
        joint_type=joint_type,
        k_portion=k_ratio,
        ty_portion=ty_ratio,
        cross_portion=cross_ratio,
        summary=summary,
    )


def validate_joint_geometry(geometry: JointGeometry) -> GeometryValidationResult:
    """
    Basic geometry validity and applicability checks for the current implementation.

    Errors indicate physically invalid input.
    Warnings indicate cases that are near or outside the practical calibration
    comfort zone of this simplified implementation.
    """

    errors: list[str] = []
    warnings: list[str] = []

    if geometry.chord_diameter <= 0.0:
        errors.append("Chord diameter must be positive.")
    if geometry.chord_thickness <= 0.0:
        errors.append("Chord thickness must be positive.")
    if geometry.brace_diameter <= 0.0:
        errors.append("Brace diameter must be positive.")
    if geometry.brace_thickness <= 0.0:
        errors.append("Brace thickness must be positive.")
    if geometry.brace_angle_deg <= 0.0 or geometry.brace_angle_deg >= 90.0:
        errors.append("Brace angle must be between 0 and 90 degrees for this implementation.")

    if errors:
        return GeometryValidationResult(valid=False, warnings=tuple(warnings), errors=tuple(errors))

    beta = geometry.beta
    gamma = geometry.gamma
    tau = geometry.tau

    if beta < 0.2:
        warnings.append("Small beta case: brace-to-chord diameter ratio is below the typical comfort range of this implementation.")
    if beta > 1.0:
        warnings.append("Beta greater than 1.0 is outside the normal simple-joint applicability range.")
    if beta >= 0.9:
        warnings.append("Large beta case: brace-to-chord diameter ratio is near unity; API commentary indicates alternative methods may be needed.")
    if gamma > 30.0:
        warnings.append("Thin chord case: high D/(2T) ratio may reduce reliability of the simplified joint formulas.")
    if tau > 1.0:
        warnings.append("Brace thickness exceeds chord thickness; this is outside the preferred simple-joint range.")
    if geometry.gap < 0.0:
        warnings.append("Negative gap indicates overlap. Simple-joint formulas are not directly applicable without overlap-specific handling.")
        if geometry.gap <= -10.0:
            warnings.append("Severe overlap detected: gap magnitude is large enough to make the simple-joint path unreliable.")
    if geometry.gap > 0.0:
        warnings.append("Positive gap detected. K-joint gap effects are included through Qg where applicable.")
        if geometry.gap / geometry.chord_thickness > 40.0:
            warnings.append("Excessive gap detected: gap is large relative to chord thickness and may be outside the intended calibration range.")
    if geometry.brace_angle_deg < 20.0:
        warnings.append("Low brace angle case: results may become sensitive because sin(theta) is small.")
    if geometry.brace_angle_deg > 75.0:
        warnings.append("High brace angle case: check applicability carefully near 90 degrees.")

    return GeometryValidationResult(valid=True, warnings=tuple(warnings), errors=tuple(errors))


def punching_shear_demand(brace_stress: float, brace_thickness: float, brace_angle_deg: float) -> float:
    """API RP 2A-WSD Eq. 4.3.1-1."""
    return brace_thickness * brace_stress * sin(brace_angle_deg * pi / 180.0)


def simple_joint_qq(
    joint_type: str,
    load_component: str,
    geometry: JointGeometry,
    chord_has_diaphragms: bool = False,
) -> float:
    """
    API RP 2A-WSD Table 4.3.1-1 and Table 4.3.1-2 helpers.

    Supported joint types: `k`, `ty`, `cross`.
    Supported load components:
    - `axial_tension`
    - `axial_compression`
    - `in_plane_bending`
    - `out_of_plane_bending`
    """

    joint = joint_type.lower()
    component = load_component.lower()
    beta = geometry.beta
    qb = _qb(beta)
    qg = _qg(geometry.gap, geometry.chord_thickness, geometry.chord_diameter)

    if joint == "k":
        if component in {"axial_tension", "axial_compression"}:
            return (1.10 + 0.20 / beta) * qg
        if component in {"in_plane_bending", "out_of_plane_bending"}:
            return 1.8
    elif joint == "ty":
        if component == "axial_tension":
            return 1.10 + 0.20 / beta
        if component == "axial_compression":
            return 3.72 + 0.67 / beta
        if component in {"in_plane_bending", "out_of_plane_bending"}:
            return (1.37 + 0.67 / beta) * qb
    elif joint == "cross":
        if chord_has_diaphragms:
            return 1.10 + 0.20 / beta
        if component == "axial_tension":
            return 1.10 + 0.20 / beta
        if component == "axial_compression":
            return (0.75 + 0.20 / beta) * qb
        if component in {"in_plane_bending", "out_of_plane_bending"}:
            return 1.8

    raise ValueError(f"Unsupported joint_type/load_component combination: {joint_type}/{load_component}")


def simple_joint_qu(
    joint_type: str,
    load_component: str,
    geometry: JointGeometry,
    chord_has_diaphragms: bool = False,
) -> float:
    """API RP 2A-WSD Table 4.3.1-2."""

    joint = joint_type.lower()
    component = load_component.lower()
    beta = geometry.beta
    qb = _qb(beta)
    qg = _qg(geometry.gap, geometry.chord_thickness, geometry.chord_diameter)

    if joint == "k":
        if component in {"axial_tension", "axial_compression"}:
            return (3.4 + 19.0 * beta) * qg
        if component in {"in_plane_bending", "out_of_plane_bending"}:
            return 3.4 + 19.0 * beta
    elif joint == "ty":
        if component in {"axial_tension", "axial_compression"}:
            return 3.4 + 19.0 * beta
        if component in {"in_plane_bending", "out_of_plane_bending"}:
            return (3.4 + 7.0 * beta) * qb
    elif joint == "cross":
        if chord_has_diaphragms:
            return 3.4 + 19.0 * beta
        if component == "axial_tension":
            return 3.4 + 19.0 * beta
        if component == "axial_compression":
            return (3.4 + 13.0 * beta) * qb
        if component in {"in_plane_bending", "out_of_plane_bending"}:
            return 3.4 + 19.0 * beta

    raise ValueError(f"Unsupported joint_type/load_component combination: {joint_type}/{load_component}")


def allowable_punching_shear_stress(
    joint_type: str,
    load_component: str,
    geometry: JointGeometry,
    chord_stress_state: ChordStressState,
    yield_strength_chord: float,
    increased_allowable: bool = False,
    chord_has_diaphragms: bool = False,
) -> float:
    """API RP 2A-WSD Eq. 4.3.1-2."""

    qq = simple_joint_qq(joint_type, load_component, geometry, chord_has_diaphragms)
    qf = _qf(
        geometry=geometry,
        stress_state=chord_stress_state,
        yield_strength_chord=yield_strength_chord,
        load_component={
            "axial_tension": "axial",
            "axial_compression": "axial",
            "in_plane_bending": "in_plane_bending",
            "out_of_plane_bending": "out_of_plane_bending",
        }[load_component.lower()],
        increased_allowable=increased_allowable,
    )
    allowable = qq * qf
    if increased_allowable:
        allowable *= 4.0 / 3.0
    return allowable


def allowable_nominal_axial_load(
    joint_type: str,
    geometry: JointGeometry,
    chord_stress_state: ChordStressState,
    yield_strength_chord: float,
    load_component: str,
    increased_allowable: bool = False,
    chord_has_diaphragms: bool = False,
) -> float:
    """API RP 2A-WSD Eq. 4.3.1-4a."""

    qu = simple_joint_qu(joint_type, load_component, geometry, chord_has_diaphragms)
    qf = _qf(
        geometry=geometry,
        stress_state=chord_stress_state,
        yield_strength_chord=yield_strength_chord,
        load_component={
            "axial_tension": "axial",
            "axial_compression": "axial",
            "in_plane_bending": "in_plane_bending",
            "out_of_plane_bending": "out_of_plane_bending",
        }[load_component.lower()],
        increased_allowable=increased_allowable,
    )
    capacity = qu * qf * yield_strength_chord * geometry.chord_thickness**2 / (1.7 * sin(geometry.theta_rad))
    if increased_allowable:
        capacity *= 4.0 / 3.0
    return capacity


def allowable_nominal_bending_moment(
    joint_type: str,
    geometry: JointGeometry,
    chord_stress_state: ChordStressState,
    yield_strength_chord: float,
    load_component: str,
    increased_allowable: bool = False,
    chord_has_diaphragms: bool = False,
) -> float:
    """API RP 2A-WSD Eq. 4.3.1-4b."""

    axial_capacity = allowable_nominal_axial_load(
        joint_type=joint_type,
        geometry=geometry,
        chord_stress_state=chord_stress_state,
        yield_strength_chord=yield_strength_chord,
        load_component=load_component,
        increased_allowable=increased_allowable,
        chord_has_diaphragms=chord_has_diaphragms,
    )
    return axial_capacity * 0.8 * geometry.brace_diameter


def check_simple_joint_punching(
    axial_vp: float,
    in_plane_bending_vp: float,
    out_of_plane_bending_vp: float,
    axial_vpa: float,
    in_plane_bending_vpa: float,
    out_of_plane_bending_vpa: float,
    use_axial_interaction_form: bool = True,
) -> JointCheckResult:
    """
    API RP 2A-WSD Eq. 4.3.1-3a and Eq. 4.3.1-3b.

    `use_axial_interaction_form=True` uses the explicit axial term form.
    """

    _validate_positive_capacity("axial_vpa", axial_vpa)
    _validate_positive_capacity("in_plane_bending_vpa", in_plane_bending_vpa)
    _validate_positive_capacity("out_of_plane_bending_vpa", out_of_plane_bending_vpa)

    ipb_term = (in_plane_bending_vp / in_plane_bending_vpa) ** 2
    opb_term = (out_of_plane_bending_vp / out_of_plane_bending_vpa) ** 2

    if use_axial_interaction_form:
        ratio = abs(axial_vp) / axial_vpa
        axial_term = (2.0 / pi) * asin(ratio) if ratio <= 1.0 else ratio
        utilization = axial_term + ipb_term + opb_term
    else:
        utilization = (abs(axial_vp) / axial_vpa) ** 2 + ipb_term + opb_term

    _validate_nonnegative_utilization("punching utilization", utilization)

    return JointCheckResult(utilization=utilization, passed=utilization <= 1.0)


def check_simple_joint_nominal_load(
    axial_load: float,
    in_plane_bending_moment: float,
    out_of_plane_bending_moment: float,
    axial_capacity: float,
    in_plane_bending_capacity: float,
    out_of_plane_bending_capacity: float,
    use_axial_interaction_form: bool = True,
) -> JointCheckResult:
    """
    API RP 2A-WSD Eq. 4.3.1-5a and Eq. 4.3.1-5b.
    """

    _validate_positive_capacity("axial_capacity", axial_capacity)
    _validate_positive_capacity("in_plane_bending_capacity", in_plane_bending_capacity)
    _validate_positive_capacity("out_of_plane_bending_capacity", out_of_plane_bending_capacity)

    ipb_term = (in_plane_bending_moment / in_plane_bending_capacity) ** 2
    opb_term = (out_of_plane_bending_moment / out_of_plane_bending_capacity) ** 2

    if use_axial_interaction_form:
        ratio = abs(axial_load) / axial_capacity
        axial_term = (2.0 / pi) * asin(ratio) if ratio <= 1.0 else ratio
        utilization = axial_term + ipb_term + opb_term
    else:
        utilization = (abs(axial_load) / axial_capacity) ** 2 + ipb_term + opb_term

    _validate_nonnegative_utilization("nominal load utilization", utilization)

    return JointCheckResult(utilization=utilization, passed=utilization <= 1.0)


def overlap_joint_perpendicular_capacity_punching(
    allowable_punching_shear_stress_value: float,
    chord_thickness: float,
    contact_length_on_chord: float,
    weld_allowable_shear_stress: float,
    weld_effective_throat_or_thinner_brace_thickness: float,
    projected_overlap_length_one_side: float,
) -> float:
    """API RP 2A-WSD Eq. 4.3.2-1."""

    return (
        allowable_punching_shear_stress_value * chord_thickness * contact_length_on_chord
        + 2.0
        * weld_allowable_shear_stress
        * weld_effective_throat_or_thinner_brace_thickness
        * projected_overlap_length_one_side
    )


def overlap_joint_perpendicular_capacity_nominal(
    allowable_axial_load: float,
    brace_angle_deg: float,
    weld_allowable_shear_stress: float,
    weld_effective_throat_or_thinner_brace_thickness: float,
    projected_overlap_length_one_side: float,
) -> float:
    """API RP 2A-WSD Eq. 4.3.2-2."""

    return (
        allowable_axial_load * sin(brace_angle_deg * pi / 180.0)
        + 2.0
        * weld_allowable_shear_stress
        * weld_effective_throat_or_thinner_brace_thickness
        * projected_overlap_length_one_side
    )
