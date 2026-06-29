from __future__ import annotations

import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUTPUT_DIR = ROOT / "docs"
DOCX_PATH = OUTPUT_DIR / "api_tubular_joint_technical_note.docx"


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def add_page_number(section) -> None:
    paragraph = section.footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run("Page ")
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    run._r.addnext(fld)


def configure_styles(document: Document) -> None:
    normal = document.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11)

    for style_name, size in [("Heading 1", 16), ("Heading 2", 13), ("Heading 3", 11.5)]:
        style = document.styles[style_name]
        style.font.name = "Times New Roman"
        style.font.size = Pt(size)
        style.font.bold = True

    title = document.styles["Title"]
    title.font.name = "Times New Roman"
    title.font.size = Pt(22)
    title.font.bold = True


def add_title_block(document: Document) -> None:
    p = document.add_paragraph(style="Title")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("API RP 2A-WSD Tubular Joint Code Check").bold = True

    p2 = document.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.add_run("Technical Note and Implementation Explanation").italic = True
    p2.paragraph_format.space_after = Pt(6)

    p3 = document.add_paragraph()
    p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p3.add_run("Based on Section 4.3 of API RP 2A-WSD")
    p3.paragraph_format.space_after = Pt(18)


def add_paragraph(document: Document, text: str, *, bold_lead: str | None = None) -> None:
    p = document.add_paragraph()
    if bold_lead:
        p.add_run(bold_lead).bold = True
        p.add_run(text)
    else:
        p.add_run(text)


def add_equation(document: Document, equation: str, number: str) -> None:
    table = document.add_table(rows=1, cols=2)
    table.autofit = False
    left, right = table.rows[0].cells
    left.width = Inches(5.8)
    right.width = Inches(0.8)
    left.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    right.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p_left = left.paragraphs[0]
    p_left.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p_left.add_run(equation)
    run.font.name = "Cambria Math"
    run.font.size = Pt(11)
    p_right = right.paragraphs[0]
    p_right.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_right.add_run(f"({number})").italic = True


def add_caption(document: Document, text: str) -> None:
    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.italic = True
    p.paragraph_format.space_after = Pt(8)


def add_schematic(document: Document, title: str, art: str) -> None:
    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.add_run(title).bold = True
    p.paragraph_format.space_after = Pt(4)

    for line in art.strip("\n").splitlines():
        lp = document.add_paragraph()
        lp.paragraph_format.left_indent = Inches(0.65)
        lp.paragraph_format.space_after = Pt(0)
        run = lp.add_run(line.rstrip())
        run.font.name = "Consolas"
        run.font.size = Pt(9)


def add_function_table(document: Document) -> None:
    table = document.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    table.autofit = False
    widths = [Inches(2.5), Inches(2.0), Inches(2.2)]
    headers = ["Function", "What It Computes", "Why It Matters"]

    for idx, text in enumerate(headers):
        cell = table.rows[0].cells[idx]
        cell.width = widths[idx]
        set_cell_shading(cell, "EAEAEA")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(text)
        run.bold = True

    rows = [
        ("JointGeometry", "Derived geometric ratios", "Provides beta, gamma, tau, and angle data used by the code formulas."),
        ("simple_joint_qq", "Qq factor", "Captures joint-type and geometry effects for punching shear capacity."),
        ("simple_joint_qu", "Qu factor", "Captures joint-type and geometry effects for nominal brace load capacity."),
        ("allowable_punching_shear_stress", "vpa", "Produces allowable punching shear stress for each load component."),
        ("allowable_nominal_axial_load", "Pa", "Produces allowable brace axial load."),
        ("allowable_nominal_bending_moment", "Ma", "Produces allowable brace bending moment capacity."),
        ("check_simple_joint_punching", "Interaction ratio", "Checks whether combined punching demand is within the API limit."),
        ("check_simple_joint_nominal_load", "Interaction ratio", "Checks whether combined nominal load demand is within the API limit."),
        ("overlap_joint_*", "Perpendicular overlap capacity", "Adds overlapping-joint support from Section 4.3.2."),
    ]

    for row in rows:
        cells = table.add_row().cells
        for idx, value in enumerate(row):
            cells[idx].width = widths[idx]
            cells[idx].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            cells[idx].paragraphs[0].add_run(value)


def build_document() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    document = Document()
    configure_styles(document)

    section = document.sections[0]
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    add_page_number(section)

    add_title_block(document)

    add_paragraph(
        document,
        "This technical note explains what the current tubular-joint code implementation solves, how the calculations are structured, and how the implemented functions map to API RP 2A-WSD Section 4.3. The intent is to make the code base understandable for engineering review and easier to connect later with SACS-style data pipelines.",
    )

    document.add_heading("1. Scope of the Current Code", level=1)
    add_paragraph(document, "The implemented module focuses on simple tubular joint checks and overlap-joint helper checks from API RP 2A-WSD.")
    for item in [
        "Supported simple joint families: K joints, T and Y joints, and cross joints.",
        "Supported load components: axial tension, axial compression, in-plane bending, and out-of-plane bending.",
        "Supported check formats: punching shear format and nominal brace load format.",
        "Supported special case: overlapping-joint perpendicular load capacity from Section 4.3.2.",
        "Not yet fully implemented: congested joints, load transfer across chords, and other complex joints from Sections 4.3.3 to 4.3.5.",
    ]:
        document.add_paragraph(item, style=None)

    document.add_heading("2. Engineering Problem Being Solved", level=1)
    add_paragraph(
        document,
        "A tubular joint connects one or more brace members to a chord member. In offshore jackets and similar framed structures, these joints are often more critical than the member bodies because local wall yielding, punching shear, or ovalization can control the strength. The code therefore evaluates whether the local joint region has enough capacity for the applied brace forces and moments.",
    )
    add_paragraph(
        document,
        "In practical terms, the code answers three main questions. First, how strong is the joint for a given geometry and stress state? Second, how much is the existing chord stress reducing that joint strength? Third, when axial and bending actions act together, does the combined utilization stay within the API acceptance limit?",
    )

    document.add_heading("3. Joint Geometry and Terminology", level=1)
    add_schematic(
        document,
        "Schematic A: Basic simple tubular joint idealization",
        r"""
                    brace
                      /
                     /   theta
                    /
                   /
        -----------/------------------- chord centerline
                  /|
                 / |
                /  |
               /   |
              /    |

        D = chord diameter
        T = chord thickness
        d = brace diameter
        t = brace thickness
        theta = brace angle measured from chord
        g = clear gap between braces where applicable
        """,
    )
    add_caption(document, "Figure 1. Idealized simple tubular joint geometry used by the API equations.")

    add_paragraph(document, "The code stores these dimensions in the JointGeometry dataclass and derives the non-dimensional ratios used by the API formulas.")
    for item in [
        "beta = d / D, the brace-to-chord diameter ratio",
        "gamma = D / (2T), the chord diameter-to-thickness parameter",
        "tau = t / T, the brace-to-chord thickness ratio",
        "theta, the brace angle converted into radians for trigonometric use",
    ]:
        document.add_paragraph(item)

    document.add_heading("4. What the Code Solves Mathematically", level=1)
    add_paragraph(document, "The implementation follows the Section 4.3 framework in four stages: demand generation, geometry factors, stress-state reduction, and interaction checking.")

    document.add_heading("4.1 Punching Shear Demand", level=2)
    add_paragraph(document, "For a brace stress component, the code computes punching shear demand using the API expression below.")
    add_equation(document, "V_p = t f sin(theta)", "4.3.1-1")
    add_paragraph(document, "This is implemented in punching_shear_demand(). The result represents the local punching demand imposed by a brace stress component on the chord wall.")

    document.add_heading("4.2 Qq and Qu Geometry Factors", level=2)
    add_paragraph(
        document,
        "The API code adjusts strength using tabulated factors that depend on joint class and geometry. In the implementation, simple_joint_qq() returns the punching-shear factor Qq and simple_joint_qu() returns the nominal-load factor Qu.",
    )
    add_paragraph(
        document,
        "The code distinguishes K, T/Y, and cross joints because their load paths differ. K joints benefit from brace balancing in the same plane, while T/Y joints transfer more load through chord beam action. Cross joints pass load across the chord and can behave differently again when diaphragms are present.",
    )
    add_paragraph(
        document,
        "Two helper factors are also embedded. Qb increases or modifies bending-related behavior for larger beta values, and Qg reflects the influence of brace gap in K joints. These are implemented as _qb() and _qg().",
    )

    document.add_heading("4.3 Chord Stress Reduction Through Qf", level=2)
    add_paragraph(
        document,
        "A joint is weaker when the chord already carries significant axial or bending stress. The API method accounts for this through Qf. The code stores the chord stress state in ChordStressState and then computes a reduction factor in _qf().",
    )
    add_equation(document, "Q_f = 1 - lambda A^2", "4.3.1-2 form")
    add_paragraph(
        document,
        "Here the stress combination term A is built from chord axial stress, chord in-plane bending stress, and chord out-of-plane bending stress, normalized by the allowable chord stress basis. Different lambda values are used for axial, in-plane bending, and out-of-plane bending brace actions. If all extreme-fiber chord stresses are tensile, the code sets Qf to 1.0 as permitted by the API wording.",
    )

    document.add_heading("4.4 Allowable Punching Shear and Nominal Capacities", level=2)
    add_paragraph(document, "Once Qq, Qu, and Qf are known, the code computes the capacities used by the checking functions.")
    add_equation(document, "v_pa = Q_q Q_f", "4.3.1-2")
    add_equation(document, "P_a = Q_u Q_f F_yc T^2 / (1.7 sin(theta))", "4.3.1-4a")
    add_equation(document, "M_a = P_a (0.8 d)", "4.3.1-4b")
    add_paragraph(
        document,
        "These expressions are implemented in allowable_punching_shear_stress(), allowable_nominal_axial_load(), and allowable_nominal_bending_moment(). The optional increased_allowable flag applies the one-third increase when that is appropriate in the design basis.",
    )

    document.add_heading("4.5 Interaction Checking", level=2)
    add_paragraph(
        document,
        "Real joints usually carry combined actions, so the code does not stop at single-component capacities. It assembles combined utilization equations using the API interaction forms. Both a direct axial-ratio form and the explicit arcsine form are supported through a switch.",
    )
    add_equation(document, "(2/pi) asin(V_p / V_pa) + (IPB)^2 + (OPB)^2 <= 1.0", "4.3.1-3b")
    add_equation(document, "(2/pi) asin(P / P_a) + (M_ipb / M_a)^2 + (M_opb / M_a)^2 <= 1.0", "4.3.1-5b")
    add_paragraph(
        document,
        "The two check functions return a JointCheckResult with a utilization value and a pass/fail boolean. This is especially convenient for later SACS integration because the calling layer can store both a numeric unity check and a discrete status flag.",
    )

    document.add_heading("5. Overlapping Joint Logic", level=1)
    add_schematic(
        document,
        "Schematic B: Overlapping joint concept",
        r"""
                  through brace
                 /
                /======== overlap weld zone ========
               /
        -------/------------------------------------ chord
             /|
            / |
           /  |
          /   |
      overlapping brace

        l1 = brace contact length on chord
        l2 = projected overlap weld length on one side
        """,
    )
    add_caption(document, "Figure 2. Conceptual overlap-joint load sharing between chord punching and brace-to-brace weld transfer.")
    add_paragraph(
        document,
        "Section 4.3.2 allows part of the axial load to transfer directly between braces through the overlap weld rather than entirely through the chord wall. The implementation therefore includes two helper functions, one in punching-shear format and one in nominal-load format.",
    )
    add_equation(document, "P_perp = (v_pa T l_1) + (2 v_wa t_w l_2)", "4.3.2-1")
    add_equation(document, "P_perp = (P_a sin(theta)) + (2 v_wa t_w l_2)", "4.3.2-2")
    add_paragraph(
        document,
        "These functions do not yet perform a full overlap-joint design package by themselves, but they provide the core perpendicular-capacity calculation needed for that extension.",
    )

    document.add_heading("6. Software Architecture and Data Flow", level=1)
    add_schematic(
        document,
        "Schematic C: Code flow",
        r"""
        Input geometry + chord stress + brace load component
                              |
                              v
                  JointGeometry / ChordStressState
                              |
                              v
                  Qb, Qg, Qq, Qu, Qf evaluation
                              |
                              v
             Allowable stress/capacity for selected component
                              |
                              v
                Combined interaction utilization check
                              |
                              v
                     pass/fail + utilization ratio
        """,
    )
    add_caption(document, "Figure 3. Logical flow of the implemented calculation path.")
    add_function_table(document)

    document.add_heading("7. What the Current Example Demonstrates", level=1)
    add_paragraph(
        document,
        "The example file in examples/api_tubular_joint_example.py shows a K-joint workflow. It defines the joint geometry, applies a sample chord stress state, calculates punching and nominal capacities, and then runs a combined nominal-load interaction check. In the current example, the resulting utilization is below 1.0, so the joint passes for the chosen sample numbers.",
    )
    add_paragraph(
        document,
        "This example is useful because it mirrors how a future SACS connector would operate: read geometry and forces from a model, convert them into the input dataclasses, calculate capacities, and then report utilization values back to a results table.",
    )

    document.add_heading("8. Verification Through Tests", level=1)
    add_paragraph(
        document,
        "The current tests verify both numerical formulas and engineering behavior. Some tests check exact expected values for Qq, Qu, and punching shear demand. Other tests verify qualitative behavior, such as a light interaction case passing and a heavy interaction case failing. This combination is important because a structural checking module must be right both algebraically and behaviorally.",
    )

    document.add_heading("9. Current Limitations", level=1)
    for item in [
        "The implementation is limited to the Section 4.3 simple-joint and overlap-joint core formulas.",
        "Units are not enforced, so the caller must stay fully consistent.",
        "There is not yet a SACS parser or data adapter layer.",
        "Complex joints, fatigue checks, and stress concentration factor checks are still pending.",
        "The equations are implemented in code form, not as a complete reporting engine with chapter-by-chapter trace output.",
    ]:
        document.add_paragraph(item)

    document.add_heading("10. Recommended Next Extensions", level=1)
    for item in [
        "Add a SACS-oriented input schema for member, brace, and joint metadata.",
        "Implement Sections 4.3.3 to 4.3.5 for congested and complex joints.",
        "Add fatigue checks from Section 5.4 and stress concentration factor logic from Section 5.5.",
        "Add a traceable engineering report output that prints each intermediate factor, capacity, and unity check.",
        "Add validation rules for units, geometry ranges, and unsupported edge cases.",
    ]:
        document.add_paragraph(item)

    document.add_heading("11. Summary", level=1)
    add_paragraph(
        document,
        "In summary, the current code solves the static code-check problem for API RP 2A-WSD tubular simple joints by translating the Section 4.3 equations into reusable software functions. It does this by separating geometry handling, joint-type factors, chord-stress reduction, capacity generation, and combined-load interaction checking. That separation is a strong starting point for integrating the code into a larger offshore structural checking workflow such as SACS.",
    )

    document.save(DOCX_PATH)


def main() -> None:
    build_document()
    print(DOCX_PATH)


if __name__ == "__main__":
    main()
