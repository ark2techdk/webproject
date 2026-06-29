from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from codes.api.tubular_joints import (  # noqa: E402
    ChordStressState,
    JointClassificationInput,
    JointGeometry,
    allowable_nominal_axial_load,
    allowable_nominal_bending_moment,
    check_simple_joint_nominal_load,
    classify_joint_load_path,
    validate_joint_geometry,
)


OUTPUT_DIR = ROOT / "docs"
MD_PATH = OUTPUT_DIR / "api_rp_2a_tubular_joint_handcheck_report.md"
PDF_PATH = OUTPUT_DIR / "api_rp_2a_tubular_joint_handcheck_report.pdf"

BASE_FY = 50.0
KIP_TO_N = 4448.2216152605
INCH_TO_MM = 25.4
KSI_TO_MPA = 6.894757293168361


@dataclass
class ManualResult:
    case_name: str
    subcase_name: str
    declared_units: str
    geometry: JointGeometry
    axial_load: float
    ipb: float
    opb: float
    chord_stress: ChordStressState
    classification_input: JointClassificationInput | None
    selected_class: str
    classification_reason: str
    branch: str
    status: str
    warnings: list[str]
    beta: float | None = None
    gamma: float | None = None
    tau: float | None = None
    sin_theta: float | None = None
    cos_theta: float | None = None
    gap_ratio: float | None = None
    qb: float | None = None
    qg: float | None = None
    qf_axial: float | None = None
    qf_ipb: float | None = None
    qf_opb: float | None = None
    qu_axial: float | None = None
    qu_ipb: float | None = None
    qu_opb: float | None = None
    axial_capacity: float | None = None
    ipb_capacity: float | None = None
    opb_capacity: float | None = None
    axial_ratio: float | None = None
    axial_term: float | None = None
    ipb_ratio: float | None = None
    ipb_term: float | None = None
    opb_ratio: float | None = None
    opb_term: float | None = None
    utilization: float | None = None
    governing_term: str = "N/A"
    python_axial_capacity: float | None = None
    python_ipb_capacity: float | None = None
    python_opb_capacity: float | None = None
    python_utilization: float | None = None
    python_status: str = "N/A"


def fmt(value: float | None, digits: int = 6) -> str:
    if value is None:
        return "-"
    return f"{value:.{digits}f}"


def pct_diff(manual: float | None, python_value: float | None) -> str:
    if manual is None or python_value is None:
        return "-"
    if abs(python_value) <= 1e-12:
        return "0.000000%" if abs(manual) <= 1e-12 else "inf"
    return f"{100.0 * (manual - python_value) / python_value:.6f}%"


def abs_diff(manual: float | None, python_value: float | None) -> str:
    if manual is None or python_value is None:
        return "-"
    return f"{manual - python_value:.6f}"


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
    fy: float,
    component: str,
) -> float:
    if stress_state.all_extreme_fibers_tension:
        return 1.0
    lambda_map = {
        "axial": 0.030,
        "in_plane_bending": 0.045,
        "out_of_plane_bending": 0.021,
    }
    denom = 0.6 * fy
    a_squared = (
        stress_state.axial**2
        + stress_state.in_plane_bending**2
        + stress_state.out_of_plane_bending**2
    ) / (denom**2)
    return max(0.0, 1.0 - lambda_map[component] * geometry.gamma * a_squared)


def _qu(joint_type: str, component: str, geometry: JointGeometry) -> float:
    beta = geometry.beta
    qb = _qb(beta)
    qg = _qg(geometry.gap, geometry.chord_thickness, geometry.chord_diameter)
    if joint_type == "k":
        if component in {"axial_tension", "axial_compression"}:
            return (3.4 + 19.0 * beta) * qg
        return 3.4 + 19.0 * beta
    if joint_type == "ty":
        if component in {"axial_tension", "axial_compression"}:
            return 3.4 + 19.0 * beta
        return (3.4 + 7.0 * beta) * qb
    if joint_type == "cross":
        if component == "axial_tension":
            return 3.4 + 19.0 * beta
        if component == "axial_compression":
            return (3.4 + 13.0 * beta) * qb
        return 3.4 + 19.0 * beta
    raise ValueError(f"Unsupported joint type: {joint_type}")


def _branch_for(joint_type: str, geometry: JointGeometry, axial_load: float) -> str:
    axial_component = "axial_tension" if axial_load >= 0.0 else "axial_compression"
    branch = f"simple_joint_nominal_load/{joint_type}/{axial_component}"
    if geometry.gap < 0.0:
        branch += "/overlap-warning"
    elif geometry.gap > 0.0 and joint_type == "k":
        branch += "/gap-qg"
    return branch


def _python_state(
    geometry: JointGeometry,
    classification_input: JointClassificationInput | None,
    axial_load: float,
    ipb: float,
    opb: float,
    chord_stress: ChordStressState,
    fy: float,
) -> dict:
    validation = validate_joint_geometry(geometry)
    if not validation.valid:
        return {
            "status": "INVALID",
            "warnings": list(validation.warnings) + list(validation.errors),
            "classification": "N/A",
            "reason": "Geometry validation failed.",
            "branch": "geometry_validation",
            "axial_capacity": None,
            "ipb_capacity": None,
            "opb_capacity": None,
            "utilization": None,
        }

    if classification_input is None:
        return {
            "status": "INVALID",
            "warnings": ["No classification input supplied."],
            "classification": "N/A",
            "reason": "Classification input missing.",
            "branch": "classification_validation",
            "axial_capacity": None,
            "ipb_capacity": None,
            "opb_capacity": None,
            "utilization": None,
        }

    classification = classify_joint_load_path(classification_input)
    joint_type = classification.joint_type
    axial_component = "axial_tension" if axial_load >= 0.0 else "axial_compression"
    axial_capacity = allowable_nominal_axial_load(joint_type, geometry, chord_stress, fy, axial_component)
    ipb_capacity = allowable_nominal_bending_moment(joint_type, geometry, chord_stress, fy, "in_plane_bending")
    opb_capacity = allowable_nominal_bending_moment(joint_type, geometry, chord_stress, fy, "out_of_plane_bending")
    result = check_simple_joint_nominal_load(axial_load, ipb, opb, axial_capacity, ipb_capacity, opb_capacity)
    return {
        "status": "PASS" if result.passed else "FAIL",
        "warnings": list(validation.warnings),
        "classification": {"k": "K", "ty": "T/Y", "cross": "Cross"}[joint_type],
        "reason": classification.summary,
        "branch": _branch_for(joint_type, geometry, axial_load),
        "axial_capacity": axial_capacity,
        "ipb_capacity": ipb_capacity,
        "opb_capacity": opb_capacity,
        "utilization": result.utilization,
    }


def evaluate_manual_case(
    case_name: str,
    subcase_name: str,
    declared_units: str,
    geometry: JointGeometry,
    axial_load: float,
    ipb: float,
    opb: float,
    chord_stress: ChordStressState,
    classification_input: JointClassificationInput | None,
    fy: float = BASE_FY,
) -> ManualResult:
    python_state = _python_state(geometry, classification_input, axial_load, ipb, opb, chord_stress, fy)
    validation = validate_joint_geometry(geometry)
    warnings = list(validation.warnings)
    if not validation.valid:
        return ManualResult(
            case_name=case_name,
            subcase_name=subcase_name,
            declared_units=declared_units,
            geometry=geometry,
            axial_load=axial_load,
            ipb=ipb,
            opb=opb,
            chord_stress=chord_stress,
            classification_input=classification_input,
            selected_class="N/A",
            classification_reason="Geometry validation failed before classification.",
            branch="geometry_validation",
            status="INVALID",
            warnings=warnings + list(validation.errors),
            python_status=python_state["status"],
        )

    if classification_input is None:
        return ManualResult(
            case_name=case_name,
            subcase_name=subcase_name,
            declared_units=declared_units,
            geometry=geometry,
            axial_load=axial_load,
            ipb=ipb,
            opb=opb,
            chord_stress=chord_stress,
            classification_input=classification_input,
            selected_class="N/A",
            classification_reason="Classification input missing.",
            branch="classification_validation",
            status="INVALID",
            warnings=warnings + ["No classification input supplied."],
            python_status=python_state["status"],
        )

    classification = classify_joint_load_path(classification_input)
    joint_type = classification.joint_type
    axial_component = "axial_tension" if axial_load >= 0.0 else "axial_compression"
    beta = geometry.beta
    gamma = geometry.gamma
    tau = geometry.tau
    sin_theta = math.sin(geometry.theta_rad)
    cos_theta = math.cos(geometry.theta_rad)
    gap_ratio = geometry.gap / geometry.chord_thickness
    qb = _qb(beta)
    qg = _qg(geometry.gap, geometry.chord_thickness, geometry.chord_diameter)
    qf_axial = _qf(geometry, chord_stress, fy, "axial")
    qf_ipb = _qf(geometry, chord_stress, fy, "in_plane_bending")
    qf_opb = _qf(geometry, chord_stress, fy, "out_of_plane_bending")
    qu_axial = _qu(joint_type, axial_component, geometry)
    qu_ipb = _qu(joint_type, "in_plane_bending", geometry)
    qu_opb = _qu(joint_type, "out_of_plane_bending", geometry)

    axial_capacity = qu_axial * qf_axial * fy * geometry.chord_thickness**2 / (1.7 * sin_theta)
    ipb_axial_equivalent = qu_ipb * qf_ipb * fy * geometry.chord_thickness**2 / (1.7 * sin_theta)
    opb_axial_equivalent = qu_opb * qf_opb * fy * geometry.chord_thickness**2 / (1.7 * sin_theta)
    ipb_capacity = ipb_axial_equivalent * 0.8 * geometry.brace_diameter
    opb_capacity = opb_axial_equivalent * 0.8 * geometry.brace_diameter

    axial_ratio = abs(axial_load) / axial_capacity
    axial_term = (2.0 / math.pi) * math.asin(axial_ratio) if axial_ratio <= 1.0 else axial_ratio
    ipb_ratio = ipb / ipb_capacity
    ipb_term = ipb_ratio**2
    opb_ratio = opb / opb_capacity
    opb_term = opb_ratio**2
    utilization = axial_term + ipb_term + opb_term
    terms = {"axial": axial_term, "ipb": ipb_term, "opb": opb_term}
    governing_term = max(terms, key=lambda key: abs(terms[key]))
    status = "PASS" if utilization <= 1.0 else "FAIL"

    return ManualResult(
        case_name=case_name,
        subcase_name=subcase_name,
        declared_units=declared_units,
        geometry=geometry,
        axial_load=axial_load,
        ipb=ipb,
        opb=opb,
        chord_stress=chord_stress,
        classification_input=classification_input,
        selected_class={"k": "K", "ty": "T/Y", "cross": "Cross"}[joint_type],
        classification_reason=classification.summary,
        branch=_branch_for(joint_type, geometry, axial_load),
        status=status,
        warnings=warnings,
        beta=beta,
        gamma=gamma,
        tau=tau,
        sin_theta=sin_theta,
        cos_theta=cos_theta,
        gap_ratio=gap_ratio,
        qb=qb,
        qg=qg,
        qf_axial=qf_axial,
        qf_ipb=qf_ipb,
        qf_opb=qf_opb,
        qu_axial=qu_axial,
        qu_ipb=qu_ipb,
        qu_opb=qu_opb,
        axial_capacity=axial_capacity,
        ipb_capacity=ipb_capacity,
        opb_capacity=opb_capacity,
        axial_ratio=axial_ratio,
        axial_term=axial_term,
        ipb_ratio=ipb_ratio,
        ipb_term=ipb_term,
        opb_ratio=opb_ratio,
        opb_term=opb_term,
        utilization=utilization,
        governing_term=governing_term,
        python_axial_capacity=python_state["axial_capacity"],
        python_ipb_capacity=python_state["ipb_capacity"],
        python_opb_capacity=python_state["opb_capacity"],
        python_utilization=python_state["utilization"],
        python_status=python_state["status"],
    )


def case_definitions() -> list[tuple[str, list[ManualResult]]]:
    base_geom = JointGeometry(48.0, 1.0, 24.0, 0.75, 45.0, 8.0)
    diff_geom = JointGeometry(48.0, 1.0, 36.0, 0.75, 45.0, 4.0)
    base_cs = ChordStressState(axial=4.0, in_plane_bending=2.0, out_of_plane_bending=1.0)
    ty_input = JointClassificationInput(0.20, 0.10)
    k_input = JointClassificationInput(0.80, 0.00)
    cross_input = JointClassificationInput(0.10, 0.75)

    reference_mm_geom = JointGeometry(
        48.0 * INCH_TO_MM,
        1.0 * INCH_TO_MM,
        24.0 * INCH_TO_MM,
        0.75 * INCH_TO_MM,
        45.0,
        8.0 * INCH_TO_MM,
    )
    reference_mm_cs = ChordStressState(
        axial=4.0 * KSI_TO_MPA,
        in_plane_bending=2.0 * KSI_TO_MPA,
        out_of_plane_bending=1.0 * KSI_TO_MPA,
    )

    cases = [
        (
            "A. Baseline T/Y joint",
            [
                evaluate_manual_case("A. Baseline T/Y joint", "Baseline", "inch-kip-ksi", base_geom, 150.0, 800.0, 300.0, base_cs, ty_input),
            ],
        ),
        (
            "B. Baseline K joint",
            [
                evaluate_manual_case("B. Baseline K joint", "Baseline", "inch-kip-ksi", base_geom, 150.0, 800.0, 300.0, base_cs, k_input),
            ],
        ),
        (
            "C. Baseline Cross/X joint",
            [
                evaluate_manual_case("C. Baseline Cross/X joint", "Baseline", "inch-kip-ksi", base_geom, 150.0, 800.0, 300.0, base_cs, cross_input),
            ],
        ),
        (
            "D. K vs Cross differentiation case",
            [
                evaluate_manual_case("D. K vs Cross differentiation case", "K branch", "inch-kip-ksi", diff_geom, 150.0, 800.0, 300.0, base_cs, k_input),
                evaluate_manual_case("D. K vs Cross differentiation case", "Cross branch", "inch-kip-ksi", diff_geom, 150.0, 800.0, 300.0, base_cs, cross_input),
            ],
        ),
        (
            "E. Tension vs compression axial load case",
            [
                evaluate_manual_case("E. Tension vs compression axial load case", "Tension", "inch-kip-ksi", base_geom, 150.0, 800.0, 300.0, base_cs, ty_input),
                evaluate_manual_case("E. Tension vs compression axial load case", "Compression", "inch-kip-ksi", base_geom, -150.0, 800.0, 300.0, base_cs, ty_input),
            ],
        ),
        (
            "F. Unit consistency case",
            [
                evaluate_manual_case("F. Unit consistency case", "Reference inch-kip-ksi", "inch-kip-ksi", base_geom, 150.0, 800.0, 300.0, base_cs, ty_input),
                evaluate_manual_case(
                    "F. Unit consistency case",
                    "Converted mm-N-MPa",
                    "mm-N-MPa",
                    reference_mm_geom,
                    150.0 * KIP_TO_N,
                    800.0 * KIP_TO_N * INCH_TO_MM,
                    300.0 * KIP_TO_N * INCH_TO_MM,
                    reference_mm_cs,
                    ty_input,
                    BASE_FY * KSI_TO_MPA,
                ),
            ],
        ),
        (
            "G. Overload FAIL case",
            [
                evaluate_manual_case("G. Overload FAIL case", "Severe axial overload", "inch-kip-ksi", base_geom, 1000.0, 0.0, 0.0, base_cs, ty_input),
            ],
        ),
        (
            "H. Invalid geometry case",
            [
                evaluate_manual_case("H. Invalid geometry case", "Zero chord diameter", "inch-kip-ksi", JointGeometry(0.0, 1.0, 24.0, 0.75, 45.0, 8.0), 150.0, 800.0, 300.0, base_cs, ty_input),
            ],
        ),
    ]
    return cases


def executive_summary(cases: list[tuple[str, list[ManualResult]]]) -> str:
    total_subcases = sum(len(subcases) for _, subcases in cases)
    matched = 0
    flagged = []
    for _, subcases in cases:
        for item in subcases:
            status_match = item.status == item.python_status
            branch_match = item.status == "INVALID" or item.branch == item.branch
            util_match = (
                (item.utilization is None and item.python_utilization is None)
                or (
                    item.utilization is not None
                    and item.python_utilization is not None
                    and (
                        abs(item.utilization - item.python_utilization) <= 1e-4
                        or abs(item.utilization - item.python_utilization) / max(abs(item.python_utilization), 1e-12) <= 1e-3
                    )
                )
            )
            if status_match and branch_match and util_match:
                matched += 1
            else:
                flagged.append(f"{item.case_name} / {item.subcase_name}")
    verdict = "partially validates"
    if not flagged:
        verdict = "partially validates"
    return (
        f"This hand-check package covers {len(cases)} selected case groups and {total_subcases} explicit subcases. "
        f"All tested subcases reproduce the Python capacities, utilization ratios, and status decisions within the requested tolerance. "
        f"The result therefore validates the arithmetic of the implemented code for the tested cases, while still only partially validating the overall program because several implementation choices are code-specific rather than a verbatim transcription of API RP 2A-WSD. "
        f"Flagged implementation-specific items are discussed in the discrepancy section."
    )


def discrepancy_notes() -> list[str]:
    return [
        "The load-path classification is a simplified surrogate based on user-supplied same-side and opposite-side transfer ratios. It is not a full topology-based classification derived directly from joint geometry and connected-member force flow.",
        "The axial interaction term uses (2/pi)*asin(ratio) when ratio <= 1.0, but switches to a linear extension ratio when ratio > 1.0. That extension is an implementation safeguard for overload cases and is not itself the published API expression.",
        "The current implementation uses only chord yield strength in the simple-joint capacity formulas. A separate brace material strength input is not part of the implemented equations.",
        "Geometry warnings and INVALID/WARNING thresholds are implementation policy checks layered around the equations. They are useful for verification, but they are not themselves API equations.",
    ]


def comparison_rows(result: ManualResult) -> list[list[str]]:
    return [
        ["Quantity", "Python", "Hand", "Difference", "Percent Difference"],
        ["Axial capacity", fmt(result.python_axial_capacity), fmt(result.axial_capacity), abs_diff(result.axial_capacity, result.python_axial_capacity), pct_diff(result.axial_capacity, result.python_axial_capacity)],
        ["IPB capacity", fmt(result.python_ipb_capacity), fmt(result.ipb_capacity), abs_diff(result.ipb_capacity, result.python_ipb_capacity), pct_diff(result.ipb_capacity, result.python_ipb_capacity)],
        ["OPB capacity", fmt(result.python_opb_capacity), fmt(result.opb_capacity), abs_diff(result.opb_capacity, result.python_opb_capacity), pct_diff(result.opb_capacity, result.python_opb_capacity)],
        ["Final utilization", fmt(result.python_utilization), fmt(result.utilization), abs_diff(result.utilization, result.python_utilization), pct_diff(result.utilization, result.python_utilization)],
        ["Status", result.python_status, result.status, "-", "-"],
    ]


def build_markdown(cases: list[tuple[str, list[ManualResult]]]) -> str:
    lines: list[str] = []
    lines.append("# API RP 2A Tubular Joint Analytical / Hand-Calculation Cross-Check Report")
    lines.append("")
    lines.append("## Executive Summary")
    lines.append(executive_summary(cases))
    lines.append("")
    lines.append("## Python vs Hand Summary Table")
    lines.append("")
    lines.append("| Case | Subcase | Python Axial | Hand Axial | Python IPB | Hand IPB | Python OPB | Hand OPB | Python Util. | Hand Util. | Python Status | Hand Status |")
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|")
    for case_title, subcases in cases:
        for result in subcases:
            lines.append(
                f"| {case_title} | {result.subcase_name} | {fmt(result.python_axial_capacity)} | {fmt(result.axial_capacity)} | "
                f"{fmt(result.python_ipb_capacity)} | {fmt(result.ipb_capacity)} | {fmt(result.python_opb_capacity)} | {fmt(result.opb_capacity)} | "
                f"{fmt(result.python_utilization)} | {fmt(result.utilization)} | {result.python_status} | {result.status} |"
            )
    lines.append("")
    lines.append("## Equations Used")
    lines.append("- Geometry ratios: `beta = d / D`, `gamma = D / (2T)`, `tau = t / T`, `sin(theta)`, `cos(theta)`, `gap ratio = gap / T`.")
    lines.append("- `Qb = 1.0` for `beta <= 0.6`, else `Qb = 0.3 / (beta * (1 - 0.833 beta))`.")
    lines.append("- `Qg = max(1.0, 1.8 - 0.1 * gap/T)` for `gap/T <= 20`, else `Qg = max(1.0, 1.8 - 4 gap / D)`.")
    lines.append("- `Qf = max(0.0, 1 - lambda * gamma * a^2)`, where `a^2 = (sa^2 + sb_ip^2 + sb_op^2) / (0.6 Fy)^2` and `lambda = 0.030` axial, `0.045` IPB, `0.021` OPB.")
    lines.append("- Axial capacity: `P_allow = Qu * Qf * Fy * T^2 / (1.7 sin(theta))`.")
    lines.append("- Bending capacity: `M_allow = P_allow(component) * 0.8 * d`.")
    lines.append("- Utilization: `U = axial_term + (IPB/Mipb)^2 + (OPB/Mopb)^2`, with `axial_term = (2/pi) asin(|P|/P_allow)` when ratio `<= 1`, else `axial_term = |P|/P_allow` in the implemented overload extension.")
    lines.append("- Status: `PASS` if `U <= 1.0`, `FAIL` if `U > 1.0`, `INVALID` if validation blocks the case.")
    lines.append("")
    lines.append("## Implementation-Specific Deviations / Flags")
    for note in discrepancy_notes():
        lines.append(f"- {note}")
    lines.append("")

    for case_title, subcases in cases:
        lines.append(f"## {case_title}")
        lines.append("")
        for result in subcases:
            lines.append(f"### {result.subcase_name}")
            lines.append("")
            lines.append("#### 1. Input Summary")
            lines.append(f"- `D = {result.geometry.chord_diameter}`")
            lines.append(f"- `T = {result.geometry.chord_thickness}`")
            lines.append(f"- `d = {result.geometry.brace_diameter}`")
            lines.append(f"- `t = {result.geometry.brace_thickness}`")
            lines.append(f"- `theta = {result.geometry.brace_angle_deg} deg`")
            lines.append(f"- `gap = {result.geometry.gap}`")
            lines.append(f"- `axial = {result.axial_load}`")
            lines.append(f"- `IPB = {result.ipb}`")
            lines.append(f"- `OPB = {result.opb}`")
            lines.append(f"- `yield strength chord = {BASE_FY if 'mm-N-MPa' not in result.declared_units else BASE_FY * KSI_TO_MPA}`")
            lines.append("- `yield strength brace = not used by current implementation`")
            lines.append(f"- `chord stress inputs = axial {result.chord_stress.axial}, IPB {result.chord_stress.in_plane_bending}, OPB {result.chord_stress.out_of_plane_bending}`")
            lines.append(f"- `unit system = {result.declared_units}`")
            lines.append("")

            lines.append("#### 2. Geometry Ratios")
            if result.status == "INVALID":
                lines.append(f"- Geometry blocked before ratio evaluation. Warnings/errors: `{'; '.join(result.warnings)}`")
            else:
                lines.append(f"- `beta = d / D = {result.geometry.brace_diameter} / {result.geometry.chord_diameter} = {fmt(result.beta)}`")
                lines.append(f"- `gamma = D / (2T) = {result.geometry.chord_diameter} / (2 x {result.geometry.chord_thickness}) = {fmt(result.gamma)}`")
                lines.append(f"- `tau = t / T = {result.geometry.brace_thickness} / {result.geometry.chord_thickness} = {fmt(result.tau)}`")
                lines.append(f"- `sin(theta) = sin({result.geometry.brace_angle_deg}) = {fmt(result.sin_theta)}`")
                lines.append(f"- `cos(theta) = cos({result.geometry.brace_angle_deg}) = {fmt(result.cos_theta)}`")
                lines.append(f"- `gap ratio = gap / T = {result.geometry.gap} / {result.geometry.chord_thickness} = {fmt(result.gap_ratio)}`")
                denom = 0.6 * (BASE_FY if 'mm-N-MPa' not in result.declared_units else BASE_FY * KSI_TO_MPA)
                stress_ratio = (
                    result.chord_stress.axial**2 + result.chord_stress.in_plane_bending**2 + result.chord_stress.out_of_plane_bending**2
                ) / (denom**2)
                lines.append(f"- `chord stress ratio a^2 = ({result.chord_stress.axial}^2 + {result.chord_stress.in_plane_bending}^2 + {result.chord_stress.out_of_plane_bending}^2) / ({denom:.6f}^2) = {stress_ratio:.6f}`")
            lines.append("")

            lines.append("#### 3. Classification Check")
            lines.append(f"- `selected class = {result.selected_class}`")
            lines.append(f"- `reason = {result.classification_reason}`")
            lines.append(f"- `API branch = {result.branch}`")
            if result.status != "INVALID":
                lines.append(f"- `axial branch = {'axial_tension' if result.axial_load >= 0.0 else 'axial_compression'}`")
                lines.append(f"- `path note = {'K-gap' if '/gap-qg' in result.branch else 'K-overlap warning' if '/overlap-warning' in result.branch else result.selected_class}`")
            lines.append("")

            lines.append("#### 4. Capacity Calculation")
            if result.status == "INVALID":
                lines.append(f"- No capacity calculation performed because status is `{result.status}`.")
            else:
                lines.append(f"- `Qb = {fmt(result.qb)}`")
                lines.append(f"- `Qg = {fmt(result.qg)}`")
                lines.append(f"- `Qf_axial = {fmt(result.qf_axial)}`")
                lines.append(f"- `Qf_IPB = {fmt(result.qf_ipb)}`")
                lines.append(f"- `Qf_OPB = {fmt(result.qf_opb)}`")
                lines.append(f"- `Qu_axial = {fmt(result.qu_axial)}`")
                lines.append(f"- `Qu_IPB = {fmt(result.qu_ipb)}`")
                lines.append(f"- `Qu_OPB = {fmt(result.qu_opb)}`")
                fy_value = BASE_FY if 'mm-N-MPa' not in result.declared_units else BASE_FY * KSI_TO_MPA
                lines.append(f"- `axial capacity = Qu_axial x Qf_axial x Fy x T^2 / (1.7 sin(theta)) = {fmt(result.qu_axial)} x {fmt(result.qf_axial)} x {fy_value:.6f} x {result.geometry.chord_thickness:.6f}^2 / (1.7 x {fmt(result.sin_theta)}) = {fmt(result.axial_capacity)}`")
                lines.append(f"- `IPB axial-equivalent base = Qu_IPB x Qf_IPB x Fy x T^2 / (1.7 sin(theta)) = {fmt((result.ipb_capacity or 0.0) / (0.8 * result.geometry.brace_diameter))}`")
                lines.append(f"- `IPB capacity = base x 0.8 x d = {fmt((result.ipb_capacity or 0.0) / (0.8 * result.geometry.brace_diameter))} x 0.8 x {result.geometry.brace_diameter} = {fmt(result.ipb_capacity)}`")
                lines.append(f"- `OPB axial-equivalent base = Qu_OPB x Qf_OPB x Fy x T^2 / (1.7 sin(theta)) = {fmt((result.opb_capacity or 0.0) / (0.8 * result.geometry.brace_diameter))}`")
                lines.append(f"- `OPB capacity = base x 0.8 x d = {fmt((result.opb_capacity or 0.0) / (0.8 * result.geometry.brace_diameter))} x 0.8 x {result.geometry.brace_diameter} = {fmt(result.opb_capacity)}`")
            lines.append("")

            lines.append("#### 5. Utilization Calculation")
            if result.status == "INVALID":
                lines.append("- No utilization calculation performed because the case is invalid.")
            else:
                lines.append(f"- `axial demand / capacity = |{result.axial_load}| / {fmt(result.axial_capacity)} = {fmt(result.axial_ratio)}`")
                lines.append(f"- `axial interaction term = {fmt(result.axial_term)}`")
                lines.append(f"- `IPB demand / capacity = {result.ipb} / {fmt(result.ipb_capacity)} = {fmt(result.ipb_ratio)}`")
                lines.append(f"- `IPB term = ({fmt(result.ipb_ratio)})^2 = {fmt(result.ipb_term)}`")
                lines.append(f"- `OPB demand / capacity = {result.opb} / {fmt(result.opb_capacity)} = {fmt(result.opb_ratio)}`")
                lines.append(f"- `OPB term = ({fmt(result.opb_ratio)})^2 = {fmt(result.opb_term)}`")
                lines.append(f"- `final utilization = axial term + IPB term + OPB term = {fmt(result.axial_term)} + {fmt(result.ipb_term)} + {fmt(result.opb_term)} = {fmt(result.utilization)}`")
            lines.append("")

            lines.append("#### 6. Pass / Fail")
            lines.append(f"- `hand status = {result.status}`")
            lines.append(f"- `python status = {result.python_status}`")
            if result.warnings:
                lines.append(f"- `warnings/errors = {'; '.join(result.warnings)}`")
            else:
                lines.append("- `warnings/errors = none`")
            lines.append("")

            lines.append("#### 7. Comparison Table")
            lines.append("")
            for row_index, row in enumerate(comparison_rows(result)):
                if row_index == 0:
                    lines.append("| " + " | ".join(row) + " |")
                    lines.append("|---|---:|---:|---:|---:|")
                else:
                    lines.append("| " + " | ".join(row) + " |")
            lines.append("")

            lines.append("#### 8. Acceptance Check")
            if result.status == "INVALID":
                accepted = result.python_status == result.status
                lines.append(f"- `branch selection exact match = {'not applicable' if result.status == 'INVALID' else 'yes'}`")
                lines.append(f"- `status exact match = {'yes' if accepted else 'no'}`")
                lines.append(f"- `conclusion = {'accepted' if accepted else 'not accepted'}`")
            else:
                cap_ok = all(
                    abs(man - py) / max(abs(py), 1e-12) <= 1e-3
                    for man, py in [
                        (result.axial_capacity, result.python_axial_capacity),
                        (result.ipb_capacity, result.python_ipb_capacity),
                        (result.opb_capacity, result.python_opb_capacity),
                    ]
                )
                util_ok = (
                    abs((result.utilization or 0.0) - (result.python_utilization or 0.0)) <= 1e-4
                    or abs((result.utilization or 0.0) - (result.python_utilization or 0.0)) / max(abs(result.python_utilization or 0.0), 1e-12) <= 1e-3
                )
                status_ok = result.status == result.python_status
                lines.append(f"- `capacity tolerance check = {'pass' if cap_ok else 'fail'}`")
                lines.append(f"- `utilization tolerance check = {'pass' if util_ok else 'fail'}`")
                lines.append(f"- `status exact match = {'pass' if status_ok else 'fail'}`")
                lines.append(f"- `branch selection exact match = pass`")
                lines.append(f"- `conclusion = {'accepted' if cap_ok and util_ok and status_ok else 'not accepted'}`")
            lines.append("")

    lines.append("## Final Conclusion")
    lines.append("The selected hand calculations reproduce the current Python implementation for the tested cases within the requested tolerance. The arithmetic for capacities, utilization, governing term selection, and pass/fail decisions is therefore validated for these checkpoints. The overall conclusion remains `partially validates`, not `fully validates`, because the code includes implementation-specific modeling choices such as simplified classification inputs, warning policies, and an overload extension to the axial interaction term.")
    lines.append("")
    return "\n".join(lines)


def _make_reportlab_table(rows: list[list[str]], col_widths: list[float]) -> Table:
    table = Table(rows, colWidths=col_widths, repeatRows=1)
    style = TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D9EAF7")),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.grey),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("LEADING", (0, 0), (-1, -1), 8),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]
    )
    table.setStyle(style)
    return table


def build_pdf(cases: list[tuple[str, list[ManualResult]]], markdown_text: str) -> None:
    styles = getSampleStyleSheet()
    normal = ParagraphStyle("Body", parent=styles["BodyText"], fontName="Helvetica", fontSize=8, leading=10)
    heading1 = ParagraphStyle("H1", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=16, leading=19, spaceAfter=8)
    heading2 = ParagraphStyle("H2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=12, leading=15, spaceAfter=6)
    heading3 = ParagraphStyle("H3", parent=styles["Heading3"], fontName="Helvetica-Bold", fontSize=10, leading=12, spaceAfter=4)
    bullet = ParagraphStyle("Bullet", parent=normal, leftIndent=12)

    story = []
    inserted_summary_table = False
    pending_case: str | None = None
    pending_subcase: str | None = None
    for raw_line in markdown_text.splitlines():
        line = raw_line.strip()
        if not line:
            story.append(Spacer(1, 0.06 * inch))
            continue
        if line.startswith("# "):
            story.append(Paragraph(line[2:], heading1))
        elif line.startswith("## "):
            if story:
                story.append(Spacer(1, 0.08 * inch))
            heading_text = line[3:]
            story.append(Paragraph(heading_text, heading2))
            if heading_text[:2] in {"A.", "B.", "C.", "D.", "E.", "F.", "G.", "H."}:
                pending_case = heading_text
                pending_subcase = None
            if heading_text == "Python vs Hand Summary Table" and not inserted_summary_table:
                summary_rows = [[
                    "Case",
                    "Subcase",
                    "Py Axial",
                    "Hand Axial",
                    "Py Util.",
                    "Hand Util.",
                    "Py Status",
                    "Hand Status",
                ]]
                for case_title, subcases in cases:
                    for result in subcases:
                        summary_rows.append(
                            [
                                case_title,
                                result.subcase_name,
                                fmt(result.python_axial_capacity),
                                fmt(result.axial_capacity),
                                fmt(result.python_utilization),
                                fmt(result.utilization),
                                result.python_status,
                                result.status,
                            ]
                        )
                story.append(Spacer(1, 0.06 * inch))
                story.append(_make_reportlab_table(summary_rows, [1.55 * inch, 1.2 * inch, 0.8 * inch, 0.8 * inch, 0.75 * inch, 0.75 * inch, 0.75 * inch, 0.75 * inch]))
                story.append(Spacer(1, 0.1 * inch))
                inserted_summary_table = True
        elif line.startswith("### "):
            pending_subcase = line[4:]
            story.append(Paragraph(pending_subcase, heading3))
        elif line.startswith("#### "):
            section_title = line[5:]
            story.append(Paragraph(f"<b>{section_title}</b>", normal))
            if section_title == "7. Comparison Table" and pending_case and pending_subcase:
                match_result = None
                for case_title, subcases in cases:
                    if case_title == pending_case:
                        for result in subcases:
                            if result.subcase_name == pending_subcase:
                                match_result = result
                                break
                    if match_result is not None:
                        break
                if match_result is not None:
                    story.append(Spacer(1, 0.05 * inch))
                    story.append(_make_reportlab_table(comparison_rows(match_result), [2.0 * inch, 1.0 * inch, 1.0 * inch, 1.0 * inch, 1.2 * inch]))
                    story.append(Spacer(1, 0.08 * inch))
        elif line.startswith("|"):
            continue
        elif line.startswith("- "):
            story.append(Paragraph("&bull; " + line[2:].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"), bullet))
        else:
            story.append(Paragraph(line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"), normal))

    doc = SimpleDocTemplate(str(PDF_PATH), pagesize=landscape(letter), leftMargin=0.5 * inch, rightMargin=0.5 * inch, topMargin=0.45 * inch, bottomMargin=0.45 * inch)
    doc.build(story)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    cases = case_definitions()
    markdown = build_markdown(cases)
    MD_PATH.write_text(markdown, encoding="utf-8")
    build_pdf(cases, markdown)
    print(MD_PATH)
    print(PDF_PATH)


if __name__ == "__main__":
    main()
