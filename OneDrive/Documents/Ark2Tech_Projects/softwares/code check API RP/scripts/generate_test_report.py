from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TEST_FILE = ROOT / "tests" / "test_api_tubular_joints.py"
OUTPUT_DIR = ROOT / "docs"
DOCX_PATH = OUTPUT_DIR / "api_tubular_joint_test_report.docx"


@dataclass(frozen=True)
class TestCaseMeta:
    title: str
    purpose: str
    pass_meaning: str
    fail_meaning: str


TEST_METADATA = {
    "test_allowable_punching_shear_uses_qf_reduction": TestCaseMeta(
        title="Allowable punching shear applies Qf reduction",
        purpose="Checks that chord stress reduces allowable punching shear instead of increasing it unrealistically.",
        pass_meaning="The code correctly applies the Qf reduction, so the allowable value stays positive and below the unreduced Qq value.",
        fail_meaning="The Qf stress-reduction logic is wrong or missing, which could overestimate joint capacity.",
    ),
    "test_k_joint_axial_tension_qq": TestCaseMeta(
        title="K-joint axial tension Qq value",
        purpose="Verifies the Table 4.3.1-1 Qq factor for a representative K-joint axial tension case.",
        pass_meaning="The geometric factor calculation matches the expected API RP value for the selected joint geometry.",
        fail_meaning="The K-joint Qq implementation or geometry handling is incorrect.",
    ),
    "test_nominal_capacities_are_consistent": TestCaseMeta(
        title="Nominal axial and bending capacities are positive",
        purpose="Confirms that the simple-joint nominal load formulas produce usable positive capacities for a valid geometry.",
        pass_meaning="The nominal capacity equations return physically meaningful positive capacities.",
        fail_meaning="One or more nominal capacity formulas are producing invalid values.",
    ),
    "test_nominal_interaction_fails_for_heavy_load": TestCaseMeta(
        title="Heavy nominal load interaction fails as expected",
        purpose="Checks that an intentionally severe load combination produces utilization above 1.0 and is flagged as not passing.",
        pass_meaning="The interaction check is conservative enough to reject an overloaded joint condition.",
        fail_meaning="The interaction equation may be too lenient and could miss an unsafe overload condition.",
    ),
    "test_overlap_capacities_are_positive": TestCaseMeta(
        title="Overlap-joint capacities remain positive",
        purpose="Verifies that the overlap-joint helper equations return positive perpendicular load capacities.",
        pass_meaning="The overlap-joint formulas are producing valid positive capacities for the sample inputs.",
        fail_meaning="The overlap-joint implementation may contain sign, unit, or formula errors.",
    ),
    "test_punching_interaction_passes_for_light_load": TestCaseMeta(
        title="Light punching interaction passes",
        purpose="Checks that a moderate punching-shear load case stays below the acceptance limit.",
        pass_meaning="The punching interaction logic accepts a load case that should be within allowable limits.",
        fail_meaning="The punching interaction logic may be too strict or incorrectly assembled.",
    ),
    "test_punching_shear_demand_matches_equation": TestCaseMeta(
        title="Punching shear demand equation matches expected value",
        purpose="Verifies Eq. 4.3.1-1 using a simple hand-checkable example.",
        pass_meaning="The punching shear demand function matches the expected value from the equation.",
        fail_meaning="The basic punching shear demand formula is not being evaluated correctly.",
    ),
    "test_ty_joint_bending_qu": TestCaseMeta(
        title="T/Y-joint bending Qu value",
        purpose="Verifies the Table 4.3.1-2 Qu factor for a representative T/Y-joint in-plane bending case.",
        pass_meaning="The ultimate strength factor calculation matches the expected API RP value for the selected geometry.",
        fail_meaning="The T/Y-joint Qu implementation or geometry handling is incorrect.",
    ),
}


def _set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def _load_test_module():
    spec = importlib.util.spec_from_file_location("test_api_tubular_joints", TEST_FILE)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def collect_results():
    module = _load_test_module()
    rows = []
    for name in sorted(dir(module)):
        if not name.startswith("test_"):
            continue

        fn = getattr(module, name)
        meta = TEST_METADATA[name]
        status = "PASS"
        detail = "Assertions satisfied."
        try:
            fn()
        except AssertionError as exc:
            status = "FAIL"
            detail = str(exc) or "Assertion failed."
        except Exception as exc:  # pragma: no cover - reporting path
            status = "ERROR"
            detail = f"{type(exc).__name__}: {exc}"

        explanation = meta.pass_meaning if status == "PASS" else meta.fail_meaning
        rows.append(
            {
                "name": name,
                "title": meta.title,
                "purpose": meta.purpose,
                "status": status,
                "detail": detail,
                "explanation": explanation,
            }
        )
    return rows


def build_docx(rows) -> None:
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
    run = title.add_run("API Tubular Joint Test Report")
    run.font.name = "Arial"
    run.font.size = Pt(22)
    run.font.bold = True
    run.font.color.rgb = RGBColor(0, 0, 0)
    title.paragraph_format.space_after = Pt(6)

    subtitle = document.add_paragraph()
    subtitle_run = subtitle.add_run("Source: tests/test_api_tubular_joints.py")
    subtitle_run.font.name = "Arial"
    subtitle_run.font.size = Pt(10.5)
    subtitle.paragraph_format.space_after = Pt(3)

    total = len(rows)
    passed = sum(1 for row in rows if row["status"] == "PASS")
    failed = sum(1 for row in rows if row["status"] == "FAIL")
    errored = sum(1 for row in rows if row["status"] == "ERROR")

    summary = document.add_paragraph()
    summary.add_run(f"Total tests: {total}").bold = True
    summary.add_run(f" | Passed: {passed} | Failed: {failed} | Errors: {errored}")
    summary.paragraph_format.space_after = Pt(12)

    intro = document.add_paragraph()
    intro.add_run("Interpretation: ").bold = True
    intro.add_run(
        "A PASS means the implemented equation or behavior matched the expected result for that test case. "
        "A FAIL means the code did not meet the assertion and should be reviewed before relying on that check."
    )
    intro.paragraph_format.space_after = Pt(12)

    table = document.add_table(rows=1, cols=5)
    table.style = "Table Grid"
    table.autofit = False
    widths = [Inches(0.55), Inches(2.0), Inches(1.0), Inches(2.0), Inches(2.45)]
    headers = ["#", "Test Case", "Result", "What It Checks", "Meaning Of Result"]

    header_cells = table.rows[0].cells
    for idx, (cell, text) in enumerate(zip(header_cells, headers)):
        cell.width = widths[idx]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        _set_cell_shading(cell, "D9EAF7")
        para = cell.paragraphs[0]
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = para.add_run(text)
        run.bold = True
        run.font.name = "Arial"
        run.font.size = Pt(10)

    for index, row in enumerate(rows, start=1):
        cells = table.add_row().cells
        values = [
            str(index),
            f"{row['title']}\n{row['name']}",
            row["status"],
            row["purpose"],
            f"{row['explanation']}\nDetail: {row['detail']}",
        ]
        for idx, (cell, value) in enumerate(zip(cells, values)):
            cell.width = widths[idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            para = cell.paragraphs[0]
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER if idx in {0, 2} else WD_ALIGN_PARAGRAPH.LEFT
            run = para.add_run(value)
            run.font.name = "Arial"
            run.font.size = Pt(9.5)
            if idx == 2:
                run.bold = True
                if row["status"] == "PASS":
                    run.font.color.rgb = RGBColor(0, 102, 51)
                    _set_cell_shading(cell, "E7F4E4")
                elif row["status"] == "FAIL":
                    run.font.color.rgb = RGBColor(156, 0, 6)
                    _set_cell_shading(cell, "FDE9E7")
                else:
                    run.font.color.rgb = RGBColor(153, 101, 21)
                    _set_cell_shading(cell, "FFF4D6")

    document.add_paragraph().paragraph_format.space_after = Pt(6)
    note = document.add_paragraph()
    note.add_run("Current outcome: ").bold = True
    if failed == 0 and errored == 0:
        note.add_run(
            "All listed test cases passed. This means the current tubular-joint helper functions are behaving as expected for the covered scenarios."
        )
    else:
        note.add_run(
            "One or more tests did not pass. The failed or errored rows above show which checks need review."
        )

    document.save(DOCX_PATH)


def main() -> None:
    rows = collect_results()
    build_docx(rows)
    print(DOCX_PATH)


if __name__ == "__main__":
    main()
