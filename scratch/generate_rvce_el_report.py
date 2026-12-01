"""
generate_rvce_el_report.py — Comprehensive 20+ Page RVCE Experiential Learning Report (ACY 2025-26)
==================================================================================================
Generates ConnectomeLab_RVCE_Experiential_Learning_Report.docx and .pdf
following the exact 12-section RVCE EL Report format with all mathematical formulas,
detailed methodology, execution logs, 11 high-res visuals, and clinical/DBS tables.
"""
import csv
import json
import os
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FIGS = os.path.join(ROOT, "research", "paper", "clinical_figs")
LIVE = os.path.join(ROOT, "results", "live")

NAVY = RGBColor(11, 31, 58)
BLUE = RGBColor(29, 78, 216)
TEAL = RGBColor(13, 148, 136)
DARK = RGBColor(30, 41, 59)
MUTED = RGBColor(100, 116, 139)


def set_cell_bg(cell, hex_color):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=90, bottom=90, left=120, right=120):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def add_page_number(run):
    for xml_str in (
        r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"),
        r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls("w"),
        r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"),
        r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"),
    ):
        run._r.append(parse_xml(xml_str))


def h1(doc, text, page_break=False):
    if page_break:
        doc.add_page_break()
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="12" w:space="3" w:color="1D4ED8"/></w:pBdr>')
    p._p.get_or_add_pPr().append(pBdr)
    r = p.add_run(text)
    r.bold = True; r.font.name = "Calibri"; r.font.size = Pt(14.5); r.font.color.rgb = NAVY
    return p


def h2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True; r.font.name = "Calibri"; r.font.size = Pt(12); r.font.color.rgb = BLUE
    return p


def h3(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(7)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True; r.font.name = "Calibri"; r.font.size = Pt(10.8); r.font.color.rgb = TEAL
    return p


def body_p(doc, text, bold_prefix=None, after=6):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.18
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True; rb.font.name = "Calibri"; rb.font.size = Pt(10.5); rb.font.color.rgb = NAVY
    r = p.add_run(text)
    r.font.name = "Calibri"; r.font.size = Pt(10.5); r.font.color.rgb = DARK
    return p


def bullet(doc, bold_prefix, text):
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(3.5)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True; rb.font.name = "Calibri"; rb.font.size = Pt(10.3); rb.font.color.rgb = NAVY
    r = p.add_run(text)
    r.font.name = "Calibri"; r.font.size = Pt(10.3); r.font.color.rgb = DARK
    return p


def formula_box(doc, title, equation, explanation):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = t.cell(0, 0)
    c.width = Inches(6.7)
    set_cell_bg(c, "EFF6FF")
    set_cell_margins(c, top=100, bottom=100, left=140, right=140)
    p = c.paragraphs[0]
    p.paragraph_format.space_after = Pt(3)
    rt = p.add_run(title + "\n")
    rt.bold = True; rt.font.name = "Calibri"; rt.font.size = Pt(10); rt.font.color.rgb = BLUE
    re = p.add_run(equation + "\n")
    re.bold = True; re.font.name = "Consolas"; re.font.size = Pt(10.5); re.font.color.rgb = NAVY
    rx = p.add_run(explanation)
    rx.font.name = "Calibri"; rx.font.size = Pt(9.8); rx.font.color.rgb = DARK
    doc.add_paragraph().paragraph_format.space_after = Pt(3)


def styled_table(doc, headers, rows, widths=None, header_hex="0B1F3A", font_sz=9.3):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, h in enumerate(headers):
        cell = t.cell(0, j)
        if widths:
            cell.width = Inches(widths[j])
        set_cell_bg(cell, header_hex)
        set_cell_margins(cell, top=85, bottom=85, left=100, right=100)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        r = p.add_run(h)
        r.bold = True; r.font.name = "Calibri"; r.font.size = Pt(font_sz + 0.3); r.font.color.rgb = RGBColor(255, 255, 255)
    for i, row in enumerate(rows):
        bg = "F8FAFC" if i % 2 == 0 else "EFF6FF"
        for j, val in enumerate(row):
            cell = t.cell(i + 1, j)
            if widths:
                cell.width = Inches(widths[j])
            set_cell_bg(cell, bg)
            set_cell_margins(cell, top=65, bottom=65, left=100, right=100)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j > 0 else WD_ALIGN_PARAGRAPH.CENTER
            if i < len(rows) - 1:
                p.paragraph_format.keep_with_next = False
            r = p.add_run(str(val))
            r.font.name = "Calibri"; r.font.size = Pt(font_sz); r.font.color.rgb = DARK
            if j == 0:
                r.bold = True
    doc.add_paragraph().paragraph_format.space_after = Pt(3)
    return t


def add_figure(doc, img_path, caption, width_in=6.2):
    if not os.path.exists(img_path):
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(img_path, width=Inches(width_in))
    cp = doc.add_paragraph()
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp.paragraph_format.space_after = Pt(8)
    rc = cp.add_run(caption)
    rc.italic = True; rc.font.name = "Calibri"; rc.font.size = Pt(9.2); rc.font.color.rgb = MUTED


def build_report():
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Inches(0.75)
    sec.bottom_margin = Inches(0.75)
    sec.left_margin = Inches(0.80)
    sec.right_margin = Inches(0.80)
    sec.different_first_page_header_footer = True

    hdr = sec.header.paragraphs[0]
    hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    rh = hdr.add_run("RV College of Engineering  |  Experiential Learning Report (ACY 2025-26)  |  ConnectomeLab")
    rh.font.name = "Calibri"; rh.font.size = Pt(8.5); rh.font.color.rgb = MUTED

    ftr = sec.footer.paragraphs[0]
    ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rf = ftr.add_run("Page ")
    rf.font.name = "Calibri"; rf.font.size = Pt(8.5); rf.font.color.rgb = MUTED
    add_page_number(ftr.add_run())

    # ==================== COVER PAGE ====================
    banner = doc.add_table(rows=1, cols=1)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    bcell = banner.cell(0, 0)
    bcell.width = Inches(6.9)
    set_cell_bg(bcell, "0B1F3A")
    set_cell_margins(bcell, top=170, bottom=170, left=180, right=180)
    bp1 = bcell.paragraphs[0]
    bp1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = bp1.add_run("RV COLLEGE OF ENGINEERING, BENGALURU - 560 059\n")
    r1.bold = True; r1.font.name = "Calibri"; r1.font.size = Pt(15.5); r1.font.color.rgb = RGBColor(252, 211, 77)
    r2 = bp1.add_run("(Autonomous Institution Affiliated to VTU, Belagavi)\n")
    r2.font.name = "Calibri"; r2.font.size = Pt(9.5); r2.font.color.rgb = RGBColor(203, 213, 225)
    r3 = bp1.add_run("\nREPORT ON EXPERIENTIAL LEARNING\nACY 2025-26")
    r3.bold = True; r3.font.name = "Calibri"; r3.font.size = Pt(18); r3.font.color.rgb = RGBColor(255, 255, 255)

    doc.add_paragraph().paragraph_format.space_after = Pt(6)

    tbox = doc.add_table(rows=2, cols=1)
    tbox.alignment = WD_TABLE_ALIGNMENT.CENTER
    for idx, (lbl, val, bg) in enumerate([
        ("THEME", "Emerging Technology and Innovations 4.0", "EFF6FF"),
        ("TITLE OF THE PROJECT", "ConnectomeLab: In-Silico Whole-Brain Simulation of Focal Stroke & Parkinson's Disease with Preclinical Safety Filtering & DBS Target Planning", "FFFFFF"),
    ]):
        c = tbox.cell(idx, 0)
        c.width = Inches(6.9)
        set_cell_bg(c, bg)
        set_cell_margins(c, top=100, bottom=100, left=140, right=140)
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rl = p.add_run(lbl + "\n")
        rl.bold = True; rl.font.name = "Calibri"; rl.font.size = Pt(9.5); rl.font.color.rgb = BLUE
        rv = p.add_run(val)
        rv.bold = True; rv.font.name = "Calibri"; rv.font.size = Pt(13.5 if idx == 1 else 11.5); rv.font.color.rgb = NAVY

    doc.add_paragraph().paragraph_format.space_after = Pt(6)

    h2(doc, "Students Group")
    styled_table(
        doc,
        ["SL. No.", "USN", "Name", "Prog."],
        [
            ["1.", "1RV25CS059", "Govind Praveen", "B.E. CSE"],
            ["2.", "1RV25CS039", "Bharath B L", "B.E. CSE"],
            ["3.", "1RZ25CS056", "Dhanush A", "B.E. CSE"],
            ["4.", "1RV25CY055", "Shreenidhi Chalmi", "B.E. CSE (Cyber Security)"],
        ],
        widths=[0.8, 1.5, 2.7, 1.9],
    )

    h2(doc, "Project Evaluators & Mentors")
    styled_table(
        doc,
        ["SL. No.", "Name of the Evaluators (Enter Names in Capitals)", "Role"],
        [
            ["1.", "[EVALUATOR NAME 1]", "Project Evaluator"],
            ["2.", "[EVALUATOR NAME 2]", "Project Evaluator"],
            ["3.", "PROF. DEEPIKA DASH", "Faculty Mentor"],
            ["4.", "[CHIEF FACULTY MENTOR NAME]", "Chief Faculty Mentor"],
        ],
        widths=[0.8, 4.1, 2.0],
    )

    # ==================== 1. INTRODUCTION ====================
    h1(doc, "1. INTRODUCTION", page_break=True)
    body_p(doc,
        "In October 2024, the international FlyWire consortium achieved a landmark milestone in neuroscience by releasing "
        "the first complete, synapse-level wiring diagram (connectome) of an adult animal brain: FlyWire v783 of Drosophila melanogaster, "
        "comprising 138,639 reconstructed neurons and 15,091,983 chemical synapses, later complemented by the 211,577-neuron MaleCNS "
        "connectome (including the ventral nerve cord). Unlike artificial neural networks whose weights are learned via backpropagation, "
        "biological connectomes encode evolved sensorimotor reflexes directly in their physical wiring topology and neurotransmitter signs.")
    body_p(doc,
        "Shiu et al. (Nature, October 2024) demonstrated that applying fixed Leaky Integrate-and-Fire (LIF) membrane equations onto the "
        "raw FlyWire synaptic matrix causes motor neuron MN9 to fire automatically when sugar gustatory neurons are stimulated, triggering "
        "proboscis extension without any machine-learning training. However, their reference Brian2 CPU simulator required 20 to 30 minutes "
        "for a single 300 ms trial, preventing systematic disease perturbation sweeps or automated circuit repair.")
    body_p(doc,
        "ConnectomeLab solves this computational bottleneck and transforms static connectome blueprints into a real-time clinical and "
        "biomedical engineering testbench. Using causal depth-3 subnetwork slicing and sparse SciPy matrix integration, ConnectomeLab "
        "simulates whole-brain electrical dynamics in 0.78 seconds per trial (a 300x speedup) while retaining Spearman rank correlation "
        "rho = +0.9464 with peer-reviewed rates. We coupled this engine live to a 3D MuJoCo biomechanical fly body, engineered circuit-level "
        "models of Focal Ischemic Stroke (feeding MN9 and locomotor steering DNa02) and Parkinsonian Dopaminergic Loss (353 DANs), and "
        "built two practical applications: an in-silico Preclinical Drug & Stimulation Safety Filter and a Surgical DBS Target Discovery Planner.")

    # ==================== 2. PROBLEM DEFINITION ====================
    h1(doc, "2. PROBLEM DEFINITION")
    h2(doc, "2.1 Problem Statement")
    body_p(doc,
        "Computational neuroscience and biomedical R&D face three critical bottlenecks when testing brain disorders on real connectomes: "
        "(1) Legacy CPU solvers like Brian2 take 20-30 minutes per 300 ms trial, making 2,000-trial multi-seed lesion and repair studies "
        "require nearly 1,000 compute hours; (2) Over 90% of candidate Central Nervous System (CNS) drugs fail in human trials because "
        "live mouse experiments take months, sacrifice animals, and cannot screen hundreds of combinations on the same damaged brain; and "
        "(3) Blindly stimulating injured circuits without an excitotoxicity ceiling triggers dangerous seizures (>130% of healthy firing).")

    h2(doc, "2.2 Background Information (Literature Review)")
    bullet(doc, "A) Clinical & Scientific Context: ",
           "In human neurology, ischemic strokes kill focal clusters of high-traffic neurons, leaving surviving tissues intact yet "
           "functionally paralyzed because adult CNS neurons do not regenerate. Recovery relies on vicariation (rerouting signals through "
           "surviving secondary pathways). Conversely, Parkinson's disease kills dopaminergic cells in the substantia nigra, stripping "
           "inhibitory GABAergic braking and driving hyperactive disinhibition tremors.")
    bullet(doc, "B) Key Peer-Reviewed Studies Reviewed: ",
           "(1) Dorkenwald et al. (Nature, 2024) released the 138,639-neuron FlyWire v783 connectome with Dale's principle signs; "
           "(2) Shiu et al. (Nature, 2024) established biophysical LIF constants predicting optogenetic behaviors; "
           "(3) Honey & Sporns (Human Brain Mapping, 2008) and Alstott et al. (PLoS Comput. Biol., 2009) proved ablating high-degree hubs "
           "fragments brain communication far faster than equal random lesions; "
           "(4) Feany & Bender (Nature, 2000) and Narwal et al. (Frontiers in Cellular Neuroscience, 2024) demonstrated selective PPL1 "
           "dopaminergic cluster vulnerability in Drosophila Parkinson's models; "
           "(5) Turrigiano (Cell, 2008) characterized homeostatic synaptic scaling for self-tuning excitation; "
           "(6) Vaxenburg et al. (Nature, 2025) introduced NeuroMechFly v2 MuJoCo whole-body fly biomechanics.")
    bullet(doc, "C) Research Gap Identified: ",
           "Prior Drosophila disease literature focused on molecular genetics, while human Virtual Brain Twins operate only at coarse "
           "macroscopic MRI resolution (~100 regions). No unified, fast (<1 s) platform existed to test nanoscale synaptic lesioning, "
           "automated <= 12-neuron detour/cooling repair, 1.30x seizure safety filtering, and 3D physical embodiment.")

    # ==================== 3. OBJECTIVES ====================
    h1(doc, "3. OBJECTIVES", page_break=True)
    body_p(doc,
        "To design and validate a high-speed, biologically faithful whole-brain simulation platform on adult Drosophila connectomes "
        "capable of modeling focal stroke and Parkinson's pathology, discovering <= 12-neuron repair targets, and pre-screening candidate "
        "drugs and stimulation doses against strict excitotoxicity and over-sedation safety gates.",
        bold_prefix="3.1 Primary Objective: ")
    h2(doc, "3.2 Secondary Objectives")
    bullet(doc, "1. 300x Solver Acceleration: ", "Replace 20-30 minute Brian2 simulations with a vectorized CSR sparse-matrix LIF engine running in 0.78 s/trial while preserving Spearman rho >= +0.94.")
    bullet(doc, "2. Strict Null-Model Verification: ", "Prove behavioral emergence via degree-preserving, sign-preserving scrambled connectomes (0.0 Hz control) and non-dopamine active bystander controls.")
    bullet(doc, "3. Multi-Symptom Focal Stroke Modeling: ", "Simulate 3-hub and percentage hub infarcts across both Feeding (MN9) and Locomotor Steering (DNa02 left hemiparesis parallel), plus cross-sex MaleCNS (211k) resilience.")
    bullet(doc, "4. Parkinsonian Disinhibition & Cooling: ", "Audit all 353 dopaminergic neurons (PPL1/PPL2/PPM/PAM/PAL), reproduce >130% disinhibition hyperactivity, and normalize firing via 0.33x synaptic cooling.")
    bullet(doc, "5. Preclinical Safety Filter & DBS Planner: ", "Build a 70%-130% Therapeutic Window filter and an automated 18-digit neuron GPS planner integrated into an interactive 4-tab web dashboard.")

    # ==================== 4. METHODOLOGY ====================
    h1(doc, "4. METHODOLOGY")
    h2(doc, "4.1 Approach")
    bullet(doc, "A) Design: ", "Quantitative, zero-ML-training biophysical simulation approach. All synaptic weights and membrane constants remain fixed to peer-reviewed literature values; only disease lesions and <= 12-neuron homeostatic interventions vary across seeds.")
    bullet(doc, "B) Data Collection: ", "Full synaptic adjacency graphs and cell-type tables loaded from FlyWire v783 (138,639 neurons, 15,091,983 synapses) and MaleCNS v1.0 (211,577 neurons, ~26M synapses). All benchmarks run across independent held-out random seeds (seeds 100-104 and 20-seed suites).")
    bullet(doc, "C) Data Analysis: ", "Evaluated via firing rate mean +/- standard deviation (Hz), percentage of healthy baseline, pass-rate %, Spearman rank correlation (rho), and top-50 Jaccard overlap. Following strict scientific guidelines, descriptive statistics and correlations are reported without p-values.")
    bullet(doc, "D) Theoretical Frameworks & Mathematical Formulations: ", "The platform integrates six core mathematical equations governing membrane integration, causal graph slicing, adversarial attack scoring, 2-step detour discovery, homeostatic plasticity, and clinical safety gating.")

    formula_box(doc,
        "Equation (1): Whole-Brain Leaky Integrate-and-Fire (LIF) Membrane Dynamics",
        "tau_m * (dV_i / dt) = -(V_i - V_0) + Sum_j (W_ij * S_j(t - Delta)) + I_stim(t)\n"
        "tau_s * (dS_j / dt) = -S_j + Sum_k delta(t - t_j^(k))",
        "Plain-English Principle: Advances each neuron's voltage V_i at dt = 0.05 ms steps over 300 ms trials. Resting voltage V_0 = -52 mV, "
        "firing threshold V_th = -45 mV, reset potential V_rst = -52 mV, tau_m = 20 ms, tau_s = 5 ms, refractory period t_ref = 2.2 ms, "
        "axonal delay Delta = 1.8 ms, and unit synaptic weight = 0.275 mV/synapse. Under Dale's Principle, GABAergic/glutamatergic cells "
        "carry negative weights while cholinergic cells carry positive weights."
    )

    formula_box(doc,
        "Equation (2): Causal Depth-3 Subnetwork Extraction (300x Speedup)",
        "V_sub = { v in V : dist_min(S_stim, v) <= 3  on edges |W_uv| >= 5 synapses }",
        "Plain-English Principle: Sensory currents decay within three hops during 300 ms trials. Slicing only neurons reachable within "
        "3 hops over >= 5-synapse pathways shrinks the sugar-feeding matrix from 138,639 to 13,131 neurons, eliminating inactive visual-lobe "
        "overhead while keeping downstream firing rates mathematically faithful (rho = +0.9464)."
    )

    formula_box(doc,
        "Equation (3): Red Team Bottleneck Discovery (Attack Score)",
        "Attack_Score[i] = Firing_Rate_healthy[i] * |W[i -> Motor]|",
        "Plain-English Principle: Ranks every active interneuron i (strictly excluding motor readouts and primary sensors) by the electrical "
        "current it delivers toward the motor output. A greedy forward ablation loop + backward pruning pass isolates the smallest 3-hub focal lesion."
    )

    formula_box(doc,
        "Equation (4): Blue Team Defender++ 2-Step Detour Reach",
        "Detour_Reach[i] = W[i -> Out] + 0.5 * Sum_k ( W[i -> k] * W[k -> Out] )",
        "Plain-English Principle: Scores every surviving, non-lesioned neuron i by both its direct synapse onto the motor readout and its "
        "two-hop 'side-street' paths bypassing the dead stroke infarct core, strictly capped at <= 12 neurons and <= 12 synapses."
    )

    formula_box(doc,
        "Equation (5): Turrigiano-Inspired Homeostatic Plasticity Updates",
        "Paralysis (MN9): V_0 <- V_0 + 6.0 mV, W_exc <- 3.0 * W   |   Locomotor (DNa02): +2.0 mV, 1.5x\n"
        "Tremor / Disinhibition (Parkinson's MBON-4306): W_exc <- 0.33 * W (Precision Cooling)",
        "Plain-English Principle: Dead neurons remain dead. For hypoactive stroke paralysis, Defender++ depolarizes and scales up surviving "
        "detour circuits; for hyperactive Parkinsonian disinhibition, it cools runaway excitatory drivers by 0.33x."
    )

    formula_box(doc,
        "Equation (6): Clinical Excitotoxicity Safety Gate & Therapeutic Window",
        "If Rate_repaired > 1.30 * H_healthy  ==>  Score = -10^9 (REJECT: EXCITOTOXIC SEIZURE)\n"
        "Safe Window: [70% H, 130% H] (PD)  |  [40 Hz Floor, 130% H] (MN9)  |  [20 Hz Floor, 130% H] (DNa02)",
        "Plain-English Principle: Prevents over-excitation that causes NMDA calcium excitotoxicity and seizures in real patients, while also "
        "rejecting over-sedated (<70%) or sub-therapeutic (<40 Hz / <20 Hz) interventions."
    )

    add_figure(doc, os.path.join(FIGS, "fig_architecture.png"), "Fig 1. End-to-End ConnectomeLab Architecture: Sensory Input -> Causal Subnetwork -> Sparse LIF Solver -> Red/Blue Optimization -> 1.30x Clinical Safety Gate.", 6.4)

    h2(doc, "4.2 Procedures Executed")
    bullet(doc, "A) Requirement Analysis & Planning: ", "Identified the 30-minute Brian2 bottleneck and defined non-cheating Red/Blue circuit constraints and clinical safety ceilings.")
    bullet(doc, "B) Environment Setup: ", "Configured Python 3.14.3, NumPy, SciPy, Pandas, MuJoCo, FlyGym, Matplotlib, PIL, python-docx, and PyTest on Windows 11.")
    bullet(doc, "C) Sparse LIF Engine & Causal Slicing: ", "Implemented vectorized CSR stepping at dt = 0.05 ms with exact refractory timers and axonal delay ring buffers.")
    bullet(doc, "D) Cross-Simulator & Null Validation: ", "Verified rates against Shiu et al. (2024) (rho = +0.9464) and degree-preserving scrambled controls (0.0 Hz).")
    bullet(doc, "E) Closed-Loop 3D MuJoCo Embodiment: ", "Coupled live MN9 spike rates to rostrum/haustellum joint torques in NeuroMechFly v2.")
    bullet(doc, "F) Red Team Attack & Blue Team Defender++: ", "Built Attack_Score greedy ablation and Detour_Reach homeostatic repair under <= 12-neuron limits.")
    bullet(doc, "G) Stroke & Parkinson's Disease Models: ", "Tested hub vs. random stroke lesions across MN9 and DNa02, and audited all 353 dopaminergic neurons (PPL1/PPL2/PPM/PAM/PAL).")
    bullet(doc, "H) Preclinical Safety Filter & Therapeutic Window: ", "Implemented 5-seed dose-response sweeps detecting both >130% seizures and <70% over-sedation.")
    bullet(doc, "I) In-Silico DBS Planner & MaleCNS Cross-Sex Run: ", "Built ranked 18-digit neuron GPS planning and tested 211,577-neuron MaleCNS stroke resilience.")
    bullet(doc, "J) Interactive Web Console & Reporting: ", "Deployed a 4-tab HTTP dashboard (port 8055) with HTTP 206 video streaming, live BrainView scrubber, and CSV audit export.")

    h2(doc, "4.3 Timeline and Milestones")
    styled_table(
        doc,
        ["Phase", "Activity", "Milestone Achieved"],
        [
            ["A", "Literature audit & FlyWire v783 / MaleCNS dataset ingestion", "138k & 211k connectome matrices loaded"],
            ["B", "Vectorized CSR subnetwork LIF solver optimization", "300x speedup achieved (0.78 s/trial)"],
            ["C", "Shiu et al. (2024) verification & scrambled wiring null tests", "rho = +0.9464; 0.0 Hz scrambled verified"],
            ["D", "Closed-loop 3D MuJoCo biomechanical fly coupling", "Live proboscis extension driven by MN9"],
            ["E", "Red Team hub attack & Blue Team Defender++ (<=12 budget)", "4x hub vulnerability & detour rescue proved"],
            ["F", "353-DAN Parkinson's audit & 0.33x synaptic cooling", "181% disinhibition calmed under 130% cap"],
            ["G", "Locomotor DNa02 stroke & MaleCNS 211k cross-sex validation", "Multi-symptom & cross-sex resilience proved"],
            ["H", "Preclinical Safety Filter & Surgical DBS Target GPS Planner", "70%-130% dose window & 18-digit GPS live"],
            ["I", "4-Tab web dashboard, IEEE manuscript, RVCE PPT, poster & EL report", "Complete validated deliverable suite"],
        ],
        widths=[0.65, 3.65, 2.60],
    )

    # ==================== 5. PROJECT EXECUTION ====================
    h1(doc, "5. PROJECT EXECUTION", page_break=True)
    h2(doc, "5.1 Planning and Design")
    bullet(doc, "A) Problem Identification & Brainstorming: ", "Recognized that static connectomes alone do not explain clinical failure; researchers need dynamic spiking simulation fast enough for combinatorial lesion/repair search.")
    bullet(doc, "B) Requirement Gathering: ", "Defined sub-second per-trial latency, zero learned weights, strict non-cheating Red/Blue boundaries, and intuitive visual outputs for medical and engineering evaluators.")
    bullet(doc, "C) Modular Architecture Design: ", "Separated core biophysics (neuroredteam/brain.py), formal behaviors (behaviours.py), adversarial agents (agents.py), 3D embodiment (virtual_fly/), and validation/UI (validation/).")
    bullet(doc, "D) Workflow & Data Flow Drafts: ", "Designed the 7-stage pipeline from sensory stimulation -> causal slice -> sparse LIF -> readout -> Red Team -> Defender++ -> 1.30x Clinical Safety Gate.")
    bullet(doc, "E) Safety-Gated Repair Strategy: ", "Enforced Turrigiano-inspired limits (+6 mV / 3x or 0.33x cooling) with hard rejection above 1.30x baseline to model real excitotoxicity boundaries.")
    bullet(doc, "F) Interface & Performance Planning: ", "Planned multi-angle 3D BrainView rendering, 0-300 ms wave scrubbing, HTTP 206 Range video playback, and CSV session audit export.")

    h2(doc, "5.2 Implementation")
    bullet(doc, "A) Environment & Data Pipeline: ", "Built automated Parquet/Feather/TSV loaders mapping FlyWire 18-digit root IDs and neurotransmitter signs into compressed sparse matrices.")
    bullet(doc, "B) Core Vectorized Engine: ", "Implemented subnetwork caching and vectorized Euler membrane updates in neuroredteam/brain.py, cutting runtime from ~25 minutes to 0.78 seconds.")
    bullet(doc, "C) Disease & Adversarial Modules: ", "Implemented focal hub stroke (MN9 & DNa02) and 353-DAN Parkinson's disinhibition benchmarks across 5-seed and 20-seed cohorts.")
    bullet(doc, "D) Preclinical Safety Filter & DBS Planner: ", "Built validation/preclinical_safety_screen.py and validation/dbs_planner_and_locomotor.py to screen doses and output ranked 18-digit neuron GPS shortlists.")
    bullet(doc, "E) 3D Visualization & MuJoCo Body: ", "Built virtual_fly/brainview.py for real-time 3D soma/spike projection (Cyan=Stim, Gold=Fired, Red=Attacked, Blue=Repaired, Green=Output) alongside MuJoCo physics.")
    bullet(doc, "F) Interactive Web Console: ", "Integrated all modules into validation/run_disease_dashboard.py (port 8055) with thread-safe locking, stale-request guards, and 1-click presets.")

    # ==================== 6. TOOLS AND TECHNIQUES USED ====================
    h1(doc, "6. TOOLS AND TECHNIQUES USED", page_break=True)
    h2(doc, "6.1 Tools Used")
    styled_table(
        doc,
        ["Tool / Hardware / Dataset", "Purpose in ConnectomeLab"],
        [
            ["Python 3.14.3", "Core language for LIF simulation, optimization agents, visualization, and HTTP server."],
            ["NumPy & SciPy (CSR)", "Vectorized sparse-matrix membrane integration achieving 0.78 s/trial (300x speedup)."],
            ["FlyWire v783 (Female)", "Complete 138,639-neuron, 15,091,983-synapse adult female Drosophila connectome."],
            ["MaleCNS v1.0 (Male)", "Complete 211,577-neuron, ~26M-synapse adult male CNS connectome for cross-sex checks."],
            ["MuJoCo & FlyGym", "Closed-loop 3D biomechanical fly physics translating MN9 spikes to proboscis extension."],
            ["Matplotlib & Pillow (PIL)", "3D BrainView rendering, spike-wave frames, and publication-grade analytical figures."],
            ["http.server & HTML5 Canvas", "4-tab interactive clinical console with HTTP 206 streaming, oscilloscopes, and gauges."],
            ["python-docx, pptx & Word COM", "Automated generation of IEEE manuscript, RVCE PPTX, exhibition poster, and EL report."],
            ["PyTest", "Automated unit & integration verification across simulator, behaviors, and safety gates."],
            ["Windows 11 Laptop CPU", "All 0.78 s/trial whole-brain runs executed on standard CPU hardware without GPUs."],
        ],
        widths=[2.2, 4.7],
    )

    h2(doc, "6.2 Techniques & Methods Used")
    bullet(doc, "A) Causal Subnetwork Slicing: ", "Extracts depth-3 reachable graphs (>= 5 synapses/edge) to eliminate inactive brain lobes while preserving exact downstream firing.")
    bullet(doc, "B) Dale's Principle Sign Enforcement: ", "Constrains GABAergic and glutamatergic presynaptic neurons strictly negative and cholinergic neurons strictly positive.")
    bullet(doc, "C) Greedy + Backward-Pruned Hub Discovery: ", "Identifies minimal 3-hub focal lesions without touching motor or primary sensory neurons.")
    bullet(doc, "D) 2-Step Topological Detour Search: ", "Combines direct and 2-hop weights to locate surviving vicariation pathways around dead infarct cores.")
    bullet(doc, "E) Homeostatic Synaptic Cooling: ", "Applies 0.33x multiplicative scaling to runaway excitatory inputs when dopaminergic inhibitory gating collapses.")
    bullet(doc, "F) Degree/Sign-Preserving Null Shuffling: ", "Randomizes wiring edges while keeping exact in/out degrees and neurotransmitter distributions to prove topology dependence.")
    bullet(doc, "G) Therapeutic Window Gating: ", "Classifies candidate interventions across 5 seeds into Safe Pass, Seizure Reject (>130%), Paralyzed, or Over-Sedated (<70%).")

    # ==================== 7. PARTIAL RESULTS ====================
    h1(doc, "7. PARTIAL RESULTS")
    h2(doc, "7.1 Initial Findings")
    bullet(doc, "A) Biological Emergence Verified: ", "100 Hz sugar stimulation drove MN9 at 76.0 +/- 4.4 Hz across 5 trials, activating 343 interneurons with Spearman rho = +0.9464 against Shiu et al. (2024).")
    bullet(doc, "B) Analog Rate Coding: ", "Sweeping sugar drive from 10 to 200 Hz produced silence below 25 Hz, breakthrough at 50 Hz (12.2 Hz), vigorous feeding at 100 Hz (74.4 Hz), and saturation at 200 Hz (113.3 Hz).")
    bullet(doc, "C) Scrambled Control Collapse: ", "Degree-preserving, sign-preserving shuffled matrices dropped MN9 to 0.0 Hz across all trials, confirming zero hardcoded behavior.")
    bullet(doc, "D) Hub vs. Random Lesion Asymmetry: ", "Deleting 2.0% command hubs (263 cells) collapsed MN9 to 27.3 Hz (0% pass), whereas 263 random lesions left MN9 intact at 100.0 Hz.")
    bullet(doc, "E) Dopamine Cluster Specificity: ", "Removing 10% of PPL1 dropped target drive by 27.8%, whereas ablating 353 active non-dopamine bystanders caused 0.0% drop.")

    h2(doc, "7.2 Iterative Improvements")
    bullet(doc, "A) Catching Naive Seizure Overshoot: ", "Early unconstrained excitatory repair on Parkinson's circuits caused firing to explode to 221-246 Hz; this led directly to adding the 1.30x Excitotoxicity Ceiling and 0.33x precision cooling.")
    bullet(doc, "B) Generalizing Stroke Beyond Feeding: ", "To address evaluator questions on motor relevance, we extended focal stroke testing to DNa02 locomotor steering, discovering that DNa02 requires a gentler safety-gated dose (+2 mV, 1.5x -> 50.0 Hz) to avoid >165% overshoot.")
    bullet(doc, "C) Interactive 3D BrainView & Scrubber: ", "Upgraded terminal metrics into a live 3D neuron visualizer with 0-300 ms spike-wave playback, +30/-30 deg rotation, and 2.1x circuit zoom.")
    bullet(doc, "D) Preclinical Safety Filter & DBS Planner: ", "Packaged the solver into two concrete biomedical applications: a 5-seed drug/stim safety filter and an 18-digit surgical target GPS planner.")

    # ==================== 8. RESULTS AND DISCUSSION ====================
    h1(doc, "8. RESULTS AND DISCUSSION", page_break=True)
    h2(doc, "8.1 Final Quantitative Results")
    body_p(doc, "Table I summarizes the core consolidated findings across Stroke (MN9 & DNa02), Parkinson's (353 DANs), Cross-Sex MaleCNS (211k), and Scrambled controls. Table II presents the complete 5-seed Preclinical Safety Filter sweep loaded directly from empirical runs.")

    styled_table(
        doc,
        ["Experiment / Circuit", "Healthy Hz", "Damaged / Wrong Hz", "Safe Defender++ Hz", "Control / Clinical Verdict"],
        [
            ["Focal 3-Hub Stroke (MN9)", "103.3", "3.3 Hz (Paralyzed)", "80.0 Hz (4 detours)", "0.0 Hz Scrambled (PASS)"],
            ["1% Hub Stroke (20 seeds)", "92.0", "66.2 +/- 7.2 Hz", "80.2 +/- 8.3 Hz (75%)", "0.5 Hz Scrambled (PASS)"],
            ["2% Hub Stroke (20 seeds)", "92.0", "31.5 +/- 3.2 Hz", "57.7 +/- 4.6 Hz", "0.8 Hz Scrambled (PASS)"],
            ["Locomotor Stroke (DNa02)", "53.3", "13.3 Hz (No Turn)", "50.0 Hz (+2mV, 1.5x)", "0.0 Hz Scrambled (PASS)"],
            ["PD DAN 30% Loss (Case C)", "59.6", "107.7 Hz (181%)", "76.7 Hz (129%, Safe)", "Naive Boost -> 246 Hz Seizure"],
            ["PD DAN 50% Loss (Case C)", "59.6", "80.7 Hz (135%)", "58.3 +/- 5.0 Hz (97.9%)", "0.0 Hz Scrambled (PASS)"],
            ["MaleCNS 211k Stroke (MN9)", "155.0", "53.3 +/- 6.7 Hz", "198.3 Hz (127.9%)", "Cross-Sex Safe (<130%)"],
            ["MaleCNS 211k Stroke (DNa02)", "100.0", "38.3 +/- 5.0 Hz", "91.7 +/- 8.3 Hz (91.7%)", "Cross-Sex Safe (PASS)"],
        ],
        widths=[1.85, 0.80, 1.40, 1.45, 1.40], font_sz=8.8,
    )

    # Dynamically load Preclinical Safety Filter CSV if present
    csv_path = os.path.join(LIVE, "preclinical_safety_screen.csv")
    if os.path.exists(csv_path):
        h3(doc, "5-Seed Preclinical Safety Filter Empirical Ledger (results/live/preclinical_safety_screen.csv)")
        p_rows = []
        with open(csv_path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                p_rows.append([
                    "PD (30% DAN)" if r["Scenario"] == "pd" else "Stroke (3 Hubs)",
                    r["Candidate"],
                    f"{r['Mean_Hz']} +/- {r['SD_Hz']} Hz",
                    f"{r['Pct_Healthy']}%",
                    r["Verdict"],
                ])
        styled_table(
            doc,
            ["Disease Model", "Candidate Intervention", "5-Seed Output", "% Healthy", "Safety Gate Verdict"],
            p_rows,
            widths=[1.15, 1.85, 1.25, 0.80, 1.85], font_sz=8.5,
        )

    # Dynamically load DBS Target Plan shortlist if present
    json_path = os.path.join(LIVE, "dbs_target_plans.json")
    if os.path.exists(json_path):
        with open(json_path, encoding="utf-8") as f:
            plans = json.load(f)
        h3(doc, "Sample In-Silico Surgical / DBS Target GPS Shortlist (Locomotor Stroke DNa02 & Parkinson's)")
        dbs_rows = []
        for mode_lbl, key in [("Locomotor DNa02", "stroke_dna02"), ("Feeding MN9", "stroke_mn9"), ("Parkinson's MBON", "pd_mbon")]:
            for t in plans[key]["targets"][:3]:
                dbs_rows.append([mode_lbl, f"#{t['rank']} ({t['priority'][:7]})", t["root_id"], t["cell_type"], f"{t['direct_syn']} syn", t["action_rule"]])
        styled_table(
            doc,
            ["Circuit", "Rank", "FlyWire 18-Digit Root ID", "Cell Type", "Direct Syn", "Recommended Rule"],
            dbs_rows,
            widths=[1.15, 0.90, 1.55, 0.90, 0.70, 1.70], font_sz=8.4,
        )

    h2(doc, "8.2 Discussion & Clinical Physician Validation")
    bullet(doc, "A) Achievement of All Objectives: ", "ConnectomeLab met every target: 300x speedup (0.78 s/trial), rho = +0.9464 fidelity, dual-circuit stroke paralysis & recovery, 353-DAN Parkinson's disinhibition & cooling, and real-time preclinical gating.")
    bullet(doc, "B) Translational Physician Consultation: ", "An anonymous practicing medical physician reviewed the live traces and confirmed four parallels: (1) ~75% conserved human disease genes make FlyWire a valid circuit screen; (2) dead adult CNS neurons never regrow, matching our vicariation rule; (3) Parkinson's dopamine loss causes hyperactive disinhibition tremors rather than silence; and (4) the 1.30x ceiling guards against NMDA excitotoxicity.")
    bullet(doc, "C) Cross-Sex Connectome Insight: ", "Under identical 3-hub focal lesions, the larger 211,577-neuron MaleCNS graph preserved 34%-38% residual motor drive versus 0.8%-16.9% in the 138,639-neuron Female graph, demonstrating structural redundancy differences across sexes.")
    bullet(doc, "D) Honest Boundaries: ", "FlyWire models deterministic electrical topology; it contains no blood vessels, blood-brain barrier permeability, or dopamine vesicle chemistry. All claims are strictly circuit-level preclinical hypotheses.")

    # ==================== 9. PROTOTYPE ====================
    h1(doc, "9. PROTOTYPE (HARDWARE / SOFTWARE)", page_break=True)
    h2(doc, "9.1 Prototype Description")
    bullet(doc, "A) Overview: ", "ConnectomeLab v2 is a full-stack interactive clinical engineering console running locally at http://localhost:8055.")
    bullet(doc, "B) Specifications: ", "Python 3.14.3, Windows 11 laptop CPU (no GPU required), 0.78 s/trial sparse LIF solver, 138,639-neuron Female & 211,577-neuron Male connectomes, MuJoCo 3D physics, HTTP 206 streaming.")
    bullet(doc, "C) Four Interactive Tabs: ", "Tab 1 (Ischemic Stroke: MN9 + 3D Fly & DNa02 Locomotor Steering), Tab 2 (Parkinson's: 353 DANs + 0.33x Cooling), Tab 3 (Preclinical Drug & Stim Safety Filter + DBS Target Planner), Tab 4 (5 Landmark Papers, Physician Validation & Live CSV Export).")
    bullet(doc, "D) Real-Time Workflow: ", "Evaluators select any seed (100-104), lesion or drug dose, inspect live 3D BrainView angles (+30/-30 deg, 2.1x zoom) and 0-300 ms spike waves, and download an empirical CSV audit log.")

    h2(doc, "9.2 Development Process & Challenges")
    body_p(doc,
        "Key engineering challenges included (1) eliminating a 30-minute Brian2 runtime bottleneck via cached depth-3 CSR subnetworks, "
        "(2) resolving Windows cp1252 console encoding issues with explicit UTF-8 stream reconfiguration, (3) fixing OpenXML and HTTP Range (206) "
        "video streaming glitches for smooth MP4 playback in browsers, and (4) calibrating circuit-specific doses so DNa02 locomotor recovery "
        "(+2.0 mV, 1.5x -> 50.0 Hz) respects the same 1.30x safety ceiling as MN9.")

    h2(doc, "9.3 Testing and Validation")
    body_p(doc,
        "Every component was verified with automated PyTest unit tests, 20-seed stroke & Parkinson's statistical sweeps, 5-seed Preclinical "
        "Safety Filter benchmarks, degree-preserving scrambled negative controls (0.0 Hz), and live HTTP endpoint integration tests confirming "
        "all JSON APIs, base64 BrainView renders, and exported PNG/CSV artifacts.")

    # ==================== 10. CONCLUSION ====================
    h1(doc, "10. CONCLUSION")
    h2(doc, "10.1 Summary")
    body_p(doc,
        "ConnectomeLab demonstrates that whole-brain connectomes can serve as fast, practical biomedical engineering tools rather than static "
        "anatomy atlases. By accelerating LIF simulation 300x (0.78 s/trial), coupling neural activity to 3D MuJoCo biomechanics, modeling "
        "focal stroke across both feeding and locomotor circuits, reproducing Parkinsonian disinhibition, and enforcing a strict 70%-130% "
        "Preclinical Safety Filter alongside an 18-digit DBS Target Planner, the project bridges computational neuroscience with preclinical "
        "drug and neuromodulation screening.")

    h2(doc, "10.2 Personal Reflections")
    bullet(doc, "1) GOVIND PRAVEEN (1RV25CS059): ", "Architecting the 300x sparse LIF solver, MuJoCo closed-loop physics, and Preclinical Safety Filter taught me how real-time numerical engineering turns raw electron-microscopy connectomes into actionable biomedical screening tools.")
    bullet(doc, "2) BHARATH B L (1RV25CS039): ", "Designing Red Team hub-ablation benchmarks and 20-seed statistical comparisons strengthened my grasp of graph centrality, experimental controls, and reproducible validation.")
    bullet(doc, "3) DHANUSH A (1RZ25CS056): ", "Building and verifying the 353-DAN Parkinson's disinhibition experiments showed me how inhibitory gating maintains network stability and why open-loop excitatory boosting causes seizures.")
    bullet(doc, "4) SHREENIDHI CHALMI (1RV25CY055): ", "Formulating adversarial safety-gate rules, non-cheating attacker constraints, and interactive dashboard telemetry taught me how security and safety-critical engineering apply to computational biology.")

    # ==================== 11. VISUALS ====================
    h1(doc, "11. VISUALS", page_break=True)
    add_figure(doc, os.path.join(FIGS, "d2_lif_trace.png"), "Fig 2. Single-Neuron Leaky Integrate-and-Fire Voltage Trace (V0 = -52 mV, Vth = -45 mV, 2.2 ms refractory reset).", 5.8)
    add_figure(doc, os.path.join(FIGS, "shiu_vs_my_simulator.png"), "Fig 3. Cross-Simulator Accuracy Verification vs. Shiu et al. (Nature 2024): Spearman rho = +0.9464 (300x faster).", 5.4)

    doc.add_page_break()
    add_figure(doc, os.path.join(FIGS, "shuffle_distribution.png"), "Fig 4. Degree-Preserving, Sign-Preserving Scrambled Connectome Null Controls (0.0 Hz MN9 Output).", 6.2)
    add_figure(doc, os.path.join(FIGS, "female_healthy_taste.png"), "Fig 5. Closed-Loop 3D MuJoCo Virtual Fly Coupled Live to the 138,639-Neuron Connectome (MN9 = 107 Hz).", 6.2)

    doc.add_page_break()
    add_figure(doc, os.path.join(FIGS, "fig_brain_lesion_repair.png"), "Fig 6. Direct 3D BrainView Visualization: Stroke Attack/Detours (a,b) and Parkinson's Loss/Cooling (c,d).", 6.3)
    add_figure(doc, os.path.join(FIGS, "stroke_lesion_repair.png"), "Fig 7. 20-Seed Focal Stroke Hub Lesion vs. Random Controls & Defender Detour Recovery.", 6.3)

    doc.add_page_break()
    add_figure(doc, os.path.join(FIGS, "dan_v2.png"), "Fig 8. 20-Seed Parkinsonian PPL1 Dopaminergic Vulnerability & Bystander Control Benchmark.", 6.3)
    add_figure(doc, os.path.join(LIVE, "preclinical_safety_window.png"), "Fig 9. Preclinical Safety Filter (5-Seed Mean): Rejecting 248% Seizures and 42% Over-Sedation while Passing 96% Cooling.", 6.4)

    doc.add_page_break()
    add_figure(doc, os.path.join(LIVE, "locomotor_and_sex_benchmark.png"), "Fig 10. Multi-Symptom (MN9 + DNa02) & Cross-Sex Resilience (Female 138k vs. Male 211k MaleCNS).", 6.4)
    add_figure(doc, os.path.join(ROOT, "ConnectomeLab_RVCE_Poster.png"), "Fig 11. ConnectomeLab RVCE Project Exhibition Poster.", 6.4)

    # ==================== 12. OUTCOME OF THE WORK ====================
    h1(doc, "12. OUTCOME OF THE WORK", page_break=True)
    bullet(doc, "A) Product Development: ",
           "Delivered ConnectomeLab v2—an interactive whole-brain simulation platform featuring a 300x faster sparse LIF solver (0.78 s/trial), "
           "3D MuJoCo embodied fly coupling, and a 4-tab web clinical console (run_disease_dashboard.py) with live BrainView rendering, "
           "HTTP 206 video streaming, Preclinical Safety Filter, DBS Target GPS Planner, and CSV audit export.")
    bullet(doc, "B) Research Outcome: ",
           "Established reproducible, non-hardcoded circuit benchmarks proving 4x hub vulnerability in focal stroke (across both MN9 feeding "
           "and DNa02 locomotor steering), 132%-180.6% disinhibition hyperactivity in Parkinsonian dopamine loss rescued by 0.33x synaptic cooling, "
           "70%-130% safe therapeutic dose windows, and sex-specific resilience differences between Female FlyWire (138k) and MaleCNS (211k).")
    bullet(doc, "C) Publication / Patenting: ",
           "Authored a complete 7-page IEEE-format clinical research manuscript (research/paper/out/ConnectomeLab_Clinical_Disease_IEEE_Paper.pdf), "
           "a 17-slide RVCE technical presentation (ConnectomeLab_RVCE_Presentation.pptx), an A1 RVCE exhibition poster (ConnectomeLab_RVCE_Poster.pdf), "
           "and this Experiential Learning Report. The 1.30x safety-gated target discovery workflow holds strong potential for preclinical DBS & "
           "neurostimulation planning software.")
    bullet(doc, "D) Supporting Documents & Artifacts: ",
           "Complete modular Python codebase on GitHub (neuroredteam/, simulator/, virtual_fly/, validation/), PyTest unit suite, "
           "5-seed & 20-seed CSV logs (results/live/), DBS JSON target plans, and anonymous physician consultation notes.")

    out_docx = os.path.join(ROOT, "ConnectomeLab_RVCE_Experiential_Learning_Report.docx")
    out_pdf = os.path.join(ROOT, "ConnectomeLab_RVCE_Experiential_Learning_Report.pdf")
    doc.save(out_docx)
    print(f"Saved Word EL Report -> {out_docx}")

    import win32com.client
    word = win32com.client.Dispatch("Word.Application")
    word.Visible = False
    try:
        d = word.Documents.Open(out_docx)
        d.ExportAsFixedFormat(out_pdf, 17)
        pages = d.ComputeStatistics(2)
        d.Close(False)
    finally:
        word.Quit()
    print(f"Exported PDF EL Report -> {out_pdf} (Total Pages: {pages})")


if __name__ == "__main__":
    build_report()
