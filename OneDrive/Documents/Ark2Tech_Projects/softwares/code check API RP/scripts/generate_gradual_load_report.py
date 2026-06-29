from __future__ import annotations

import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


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
)


OUTPUT_DIR = ROOT / "docs"
DOCX_PATH = OUTPUT_DIR / "pass_fail_case_gradualload.docx"

CASE_DEFINITIONS = [
    (
        "K Joint",
        JointClassificationInput(
            balanced_by_same_side_braces_ratio=0.80,
            transferred_to_opposite_side_ratio=0.00,
        ),
    ),
    (
        "T/Y Joint",
        JointClassificationInput(
            balanced_by_same_side_braces_ratio=0.20,
            transferred_to_opposite_side_ratio=0.10,
        ),
    ),
    (
        "Cross Joint",
        JointClassificationInput(
            balanced_by_same_side_braces_ratio=0.10,
            transferred_to_opposite_side_ratio=0.75,
        ),
    ),
]


def _set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def _build_case(classification_input: JointClassificationInput, case_name: str):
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
    classification = classify_joint_load_path(classification_input)
    joint_type = classification.joint_type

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

    base_loads = {
        "axial_load": 150.0,
        "in_plane_bending_moment": 800.0,
        "out_of_plane_bending_moment": 300.0,
    }
    capacities = {
        "axial_capacity": axial_capacity,
        "in_plane_bending_capacity": ipb_capacity,
        "out_of_plane_bending_capacity": opb_capacity,
    }
    return {
        "case_name": case_name,
        "geometry": geometry,
        "chord_stress": chord_stress,
        "classification": classification,
        "base_loads": base_loads,
        "capacities": capacities,
    }


def run_gradual_load_case(
    classification_input: JointClassificationInput,
    case_name: str,
    start: float = 0.25,
    stop: float = 4.00,
    step: float = 0.05,
):
    case = _build_case(classification_input, case_name)
    rows = []
    factor = start
    first_fail = None
    last_pass = None

    while factor <= stop + 1e-9:
        axial = case["base_loads"]["axial_load"] * factor
        ipb = case["base_loads"]["in_plane_bending_moment"] * factor
        opb = case["base_loads"]["out_of_plane_bending_moment"] * factor
        result = check_simple_joint_nominal_load(
            axial_load=axial,
            in_plane_bending_moment=ipb,
            out_of_plane_bending_moment=opb,
            axial_capacity=case["capacities"]["axial_capacity"],
            in_plane_bending_capacity=case["capacities"]["in_plane_bending_capacity"],
            out_of_plane_bending_capacity=case["capacities"]["out_of_plane_bending_capacity"],
        )
        row = {
            "factor": round(factor, 4),
            "axial": axial,
            "ipb": ipb,
            "opb": opb,
            "utilization": result.utilization,
            "status": "PASS" if result.passed else "FAIL",
        }
        rows.append(row)
        if result.passed:
            last_pass = row
        elif first_fail is None:
            first_fail = row
            break
        factor += step

    case.update(
        {
            "rows": rows,
            "last_pass": last_pass,
            "first_fail": first_fail,
            "step": step,
        }
    )
    return case


def run_all_cases(start: float = 0.25, stop: float = 4.00, step: float = 0.05):
    cases = [
        run_gradual_load_case(
            classification_input=classification_input,
            case_name=case_name,
            start=start,
            stop=stop,
            step=step,
        )
        for case_name, classification_input in CASE_DEFINITIONS
    ]

    comparable = [case for case in cases if case["first_fail"] is not None]
    weakest_case = min(comparable, key=lambda case: case["first_fail"]["factor"]) if comparable else None
    strongest_case = max(comparable, key=lambda case: case["first_fail"]["factor"]) if comparable else None

    return {
        "cases": cases,
        "step": step,
        "weakest_case": weakest_case,
        "strongest_case": strongest_case,
    }


def build_docx(data) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)

    normal = document.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(10.5)

    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = title.add_run("Pass / Fail Case: Gradual Load Increase")
    run.bold = True
    run.font.name = "Arial"
    run.font.size = Pt(20)
    title.paragraph_format.space_after = Pt(6)

    subtitle = document.add_paragraph()
    subtitle.add_run("File name target: pass_fail_case_gradualload").italic = True
    subtitle.paragraph_format.space_after = Pt(12)

    case = document.add_paragraph()
    case.add_run("Study method: ").bold = True
    case.add_run(
        "The example joint loads were multiplied by a uniform load factor that increased in fixed steps until the nominal joint interaction check first failed. "
        "This updated report repeats that sweep for K, T/Y, and cross joint classifications using the same base geometry and load pattern."
    )
    case.paragraph_format.space_after = Pt(12)

    base = data["cases"][0]["base_loads"]
    bullets = [
        f"Base axial load = {base['axial_load']:.2f}",
        f"Base in-plane bending moment = {base['in_plane_bending_moment']:.2f}",
        f"Base out-of-plane bending moment = {base['out_of_plane_bending_moment']:.2f}",
        f"Load-factor increment = {data['step']:.2f}",
    ]
    for text in bullets:
        document.add_paragraph(text, style=None)

    document.add_paragraph().paragraph_format.space_after = Pt(4)

    summary_heading = document.add_paragraph()
    summary_heading.add_run("Detailed Summary").bold = True
    summary_heading.paragraph_format.space_after = Pt(6)

    weakest_case = data["weakest_case"]
    strongest_case = data["strongest_case"]
    if weakest_case is not None and strongest_case is not None:
        document.add_paragraph(
            f"The earliest code-check failure occurs for the {weakest_case['case_name']} at load factor "
            f"{weakest_case['first_fail']['factor']:.2f}, making it the most critical of the compared cases."
        )
        document.add_paragraph(
            f"The highest failure load occurs for the {strongest_case['case_name']} at load factor "
            f"{strongest_case['first_fail']['factor']:.2f}, making it the strongest among the compared cases."
        )
    else:
        document.add_paragraph("Not all cases reached failure inside the investigated factor range.")

    comparison_table = document.add_table(rows=1, cols=6)
    comparison_table.style = "Table Grid"
    comparison_table.autofit = False
    comp_widths = [Inches(1.2), Inches(0.9), Inches(1.0), Inches(1.0), Inches(1.1), Inches(2.3)]
    comp_headers = ["Case", "Type", "Last Pass", "First Fail", "Fail Util.", "Summary"]
    for idx, text in enumerate(comp_headers):
        cell = comparison_table.rows[0].cells[idx]
        cell.width = comp_widths[idx]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        _set_cell_shading(cell, "D9EAF7")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(text)
        r.bold = True
        r.font.name = "Arial"
        r.font.size = Pt(9.2)

    for case_data in data["cases"]:
        row = comparison_table.add_row().cells
        first_fail = case_data["first_fail"]
        last_pass = case_data["last_pass"]
        fail_factor = f"{first_fail['factor']:.2f}" if first_fail is not None else "Not reached"
        fail_util = f"{first_fail['utilization']:.4f}" if first_fail is not None else "-"
        case_summary = (
            f"Fails first at factor {fail_factor}."
            if first_fail is not None
            else "No failure inside investigated range."
        )
        values = [
            case_data["case_name"],
            case_data["classification"].joint_type.upper(),
            f"{last_pass['factor']:.2f}" if last_pass is not None else "-",
            fail_factor,
            fail_util,
            case_summary,
        ]
        highlight = None
        if weakest_case is not None and case_data["case_name"] == weakest_case["case_name"]:
            highlight = "FDE9E7"
        elif strongest_case is not None and case_data["case_name"] == strongest_case["case_name"]:
            highlight = "E7F4E4"

        for idx, value in enumerate(values):
            cell = row[idx]
            cell.width = comp_widths[idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if highlight:
                _set_cell_shading(cell, highlight)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if idx < 5 else WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(value)
            r.font.name = "Arial"
            r.font.size = Pt(9)

    document.add_paragraph().paragraph_format.space_after = Pt(8)

    for case_data in data["cases"]:
        capacities = case_data["capacities"]
        last_pass = case_data["last_pass"]
        first_fail = case_data["first_fail"]
        first_row = case_data["rows"][0]
        reserve_to_failure_pct = None
        fail_overrun_pct = None
        if first_fail is not None:
            reserve_to_failure_pct = (first_fail["factor"] - 1.0) * 100.0
            fail_overrun_pct = (first_fail["utilization"] - 1.0) * 100.0

        heading = document.add_paragraph()
        heading.add_run(case_data["case_name"]).bold = True
        heading.paragraph_format.space_after = Pt(4)

        joint_info = document.add_paragraph()
        joint_info.add_run("Joint classification: ").bold = True
        joint_info.add_run(case_data["classification"].joint_type.upper())
        joint_info.add_run(" | ")
        joint_info.add_run(case_data["classification"].summary)
        joint_info.paragraph_format.space_after = Pt(4)

        caps = [
            f"Axial capacity = {capacities['axial_capacity']:.3f}",
            f"In-plane bending capacity = {capacities['in_plane_bending_capacity']:.3f}",
            f"Out-of-plane bending capacity = {capacities['out_of_plane_bending_capacity']:.3f}",
        ]
        for text in caps:
            document.add_paragraph(text, style=None)

        if first_fail is None:
            summary_points = [
                f"The study started at load factor {first_row['factor']:.2f}, where utilization was {first_row['utilization']:.4f} and the joint passed comfortably.",
                f"No failure was observed up to the maximum investigated factor of {case_data['rows'][-1]['factor']:.2f}.",
            ]
        else:
            summary_points = [
                f"The joint continued to pass through factor {last_pass['factor']:.2f}, where utilization reached {last_pass['utilization']:.4f}.",
                f"The first failure occurred at factor {first_fail['factor']:.2f}, where utilization increased to {first_fail['utilization']:.4f}.",
                f"This corresponds to about {reserve_to_failure_pct:.1f}% additional load above the original example case before failing the nominal interaction check.",
                f"The first failing step exceeds the allowable interaction limit by about {fail_overrun_pct:.2f}%.",
            ]
        for point in summary_points:
            document.add_paragraph(point)

        table = document.add_table(rows=1, cols=6)
        table.style = "Table Grid"
        table.autofit = False
        widths = [Inches(0.7), Inches(1.1), Inches(1.25), Inches(1.55), Inches(1.0), Inches(1.0)]
        headers = ["#", "Factor", "Axial Load", "IPB / OPB", "Util.", "Status"]
        for idx, text in enumerate(headers):
            cell = table.rows[0].cells[idx]
            cell.width = widths[idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            _set_cell_shading(cell, "D9EAF7")
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(text)
            r.bold = True
            r.font.name = "Arial"
            r.font.size = Pt(9.5)

        for index, row in enumerate(case_data["rows"], start=1):
            cells = table.add_row().cells
            values = [
                str(index),
                f"{row['factor']:.2f}",
                f"{row['axial']:.2f}",
                f"{row['ipb']:.2f} / {row['opb']:.2f}",
                f"{row['utilization']:.4f}",
                row["status"],
            ]
            highlight = None
            if first_fail is not None and abs(row["factor"] - first_fail["factor"]) < 1e-9:
                highlight = "FDE9E7"
            elif last_pass is not None and abs(row["factor"] - last_pass["factor"]) < 1e-9:
                highlight = "E7F4E4"
            for idx, value in enumerate(values):
                cell = cells[idx]
                cell.width = widths[idx]
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                if highlight:
                    _set_cell_shading(cell, highlight)
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                r = p.add_run(value)
                r.font.name = "Arial"
                r.font.size = Pt(9)
                if idx == 5:
                    r.bold = True
                    if row["status"] == "PASS":
                        r.font.color.rgb = RGBColor(0, 102, 51)
                    else:
                        r.font.color.rgb = RGBColor(156, 0, 6)

        note = document.add_paragraph()
        note.paragraph_format.space_before = Pt(6)
        note.paragraph_format.space_after = Pt(10)
        note.add_run("Row highlighting: ").bold = True
        note.add_run(
            "green marks the last passing load step and red marks the first failing load step."
        )

    document.save(DOCX_PATH)


def main() -> None:
    data = run_all_cases()
    build_docx(data)
    print(DOCX_PATH)
    for case_data in data["cases"]:
        first_fail = case_data["first_fail"]
        last_pass = case_data["last_pass"]
        if last_pass is not None:
            print(
                f"{case_data['case_name']}: last_pass_factor={last_pass['factor']:.2f}, "
                f"utilization={last_pass['utilization']:.4f}"
            )
        if first_fail is not None:
            print(
                f"{case_data['case_name']}: first_fail_factor={first_fail['factor']:.2f}, "
                f"utilization={first_fail['utilization']:.4f}"
            )


if __name__ == "__main__":
    main()
