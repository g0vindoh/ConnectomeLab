"""
generate_rvce_presentation.py — Generate Polished ConnectomeLab_RVCE_Presentation.pptx
======================================================================================

Uses the official RVCE Experiential Learning template (docs/generators/template4.pptx).
Fixes integer OpenXML font sizes (sz = int(size * 100)), adds explicit text colors so no
slide renders blank, uses clean Unicode math notation in the Formulas table with clear
"What It Does" explanations, and formats References cleanly.
"""

import copy
import os
import sys
from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
}

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SRC  = os.path.join(ROOT, "docs", "generators", "template4.pptx")
OUT  = os.path.join(ROOT, "ConnectomeLab_RVCE_Presentation.pptx")

NAVY   = RGBColor(0x00, 0x20, 0x60)
RED    = RGBColor(0xC0, 0x00, 0x00)
BLUE   = RGBColor(0x1D, 0x4E, 0xD8)
GREEN  = RGBColor(0x15, 0x80, 0x3D)
DARK   = RGBColor(0x1E, 0x29, 0x3B)
WHITE  = RGBColor(0xFF, 0xFF, 0xFF)
BG_ROW = RGBColor(0xF1, 0xF5, 0xF9)
BG_ALT = RGBColor(0xFF, 0xFF, 0xFF)
FONT_NAME = "Bookman Old Style"

prs = Presentation(SRC)
S = list(prs.slides)


def body_ph(slide):
    for sh in slide.shapes:
        if sh.is_placeholder and sh.placeholder_format.type == 2:
            return sh
    raise KeyError("No body placeholder")


def title_box(slide):
    for sh in slide.shapes:
        if sh.has_text_frame and not sh.is_placeholder and sh.top < Inches(1.3) and sh.text_frame.text.strip():
            return sh
    raise KeyError("No title box")


_b4 = body_ph(S[3])._element
PPR_L0   = copy.deepcopy(_b4.findall(".//a:p", NS)[1].find("a:pPr", NS))
PPR_L1   = copy.deepcopy(body_ph(S[12])._element.findall(".//a:p", NS)[2].find("a:pPr", NS))
PPR_NONE = copy.deepcopy(_b4.findall(".//a:p", NS)[2].find("a:pPr", NS))


def _sz_int(size_pt):
    return str(int(round(float(size_pt) * 100)))


def make_para(level, runs, size, first=False, space_after_pt=4):
    p = etree.Element("{%s}p" % NS["a"])
    ppr = copy.deepcopy({0: PPR_L0, 1: PPR_L1, "none": PPR_NONE}[level])
    if first:
        sb = ppr.find("a:spcBef", NS)
        if sb is not None and sb.find("a:spcPts", NS) is not None:
            sb.find("a:spcPts", NS).set("val", "0")
    p.append(ppr)
    sz_str = _sz_int(size)
    for text, bold in runs:
        r = etree.SubElement(p, "{%s}r" % NS["a"])
        rpr = etree.SubElement(r, "{%s}rPr" % NS["a"], lang="en-IN", sz=sz_str)
        if bold:
            rpr.set("b", "1")
        # Explicit dark fill + Bookman Old Style so PowerPoint NEVER renders inherited blank/white text
        sf = etree.SubElement(rpr, "{%s}solidFill" % NS["a"])
        etree.SubElement(sf, "{%s}srgbClr" % NS["a"], val="002060" if bold else "1E293B")
        etree.SubElement(rpr, "{%s}latin" % NS["a"], typeface=FONT_NAME)
        t = etree.SubElement(r, "{%s}t" % NS["a"])
        t.text = text
        if text != text.strip():
            t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    etree.SubElement(p, "{%s}endParaRPr" % NS["a"], sz=sz_str)
    return p


def set_body(slide, items, size=16, sub_size=None):
    sub_size = sub_size or (size - 2)
    txBody = body_ph(slide)._element.find(".//p:txBody", NS)
    for p in txBody.findall("a:p", NS):
        txBody.remove(p)
    bp = txBody.find("a:bodyPr", NS)
    for c in list(bp):
        bp.remove(c)
    etree.SubElement(bp, "{%s}noAutofit" % NS["a"])
    for i, (level, runs) in enumerate(items):
        if isinstance(runs, str):
            runs = [(runs, False)]
        txBody.append(make_para(level, runs, size if level in (0, "none") else sub_size, first=(i == 0)))


def clear_body(slide):
    ph = body_ph(slide)
    txBody = ph._element.find(".//p:txBody", NS)
    for p in txBody.findall("a:p", NS):
        txBody.remove(p)
    txBody.append(make_para("none", [("", False)], 10))


def set_clean_title(slide, text, size=28):
    sh = title_box(slide)
    sh.left = Inches(2.45)
    sh.top = Inches(0.14)
    sh.width = Inches(10.55)
    sh.height = Inches(0.92)
    set_simple_text(sh, text, size=size)
    return sh


def set_simple_text(shape, text, size=None):
    txBody = shape._element.find(".//p:txBody", NS)
    paras = txBody.findall("a:p", NS)
    p0 = paras[0]
    runs = p0.findall("a:r", NS)
    rpr = copy.deepcopy(runs[0].find("a:rPr", NS)) if runs else etree.Element("{%s}rPr" % NS["a"], lang="en-IN")
    for extra in paras[1:]:
        txBody.remove(extra)
    for r in runs:
        p0.remove(r)
    for li, line in enumerate(text.split("\n")):
        target = p0 if li == 0 else copy.deepcopy(p0)
        if li > 0:
            for r in target.findall("a:r", NS):
                target.remove(r)
            txBody.append(target)
        r = etree.Element("{%s}r" % NS["a"])
        rp = copy.deepcopy(rpr)
        if size:
            rp.set("sz", _sz_int(size))
        r.append(rp)
        t = etree.SubElement(r, "{%s}t" % NS["a"])
        t.text = line
        e = target.find("a:endParaRPr", NS)
        target.insert(list(target).index(e), r) if e is not None else target.append(r)


def set_slide_number(slide, n):
    for sh in slide.shapes:
        if sh.is_placeholder and sh.placeholder_format.type == 13:
            for r in sh._element.findall(".//a:r", NS):
                r.find("a:t", NS).text = ""
            for f in sh._element.findall(".//a:fld", NS):
                f.find("a:t", NS).text = str(n)


def add_table(slide, x, y, w, h, col_widths, rows, font_size=12, header_fill=NAVY, col_fonts=None):
    tbl = slide.shapes.add_table(len(rows), len(col_widths), Inches(x), Inches(y), Inches(w), Inches(h)).table
    for ci, cw in enumerate(col_widths):
        tbl.columns[ci].width = Inches(cw)
    for ri, row in enumerate(rows):
        for ci, txt in enumerate(row):
            cell = tbl.cell(ri, ci)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.09)
            cell.margin_right = Inches(0.09)
            cell.margin_top = Inches(0.06)
            cell.margin_bottom = Inches(0.06)
            cell.fill.solid()
            if ri == 0:
                cell.fill.fore_color.rgb = header_fill
            else:
                cell.fill.fore_color.rgb = BG_ROW if ri % 2 == 1 else BG_ALT
            cell.text = ""
            tf = cell.text_frame
            tf.word_wrap = True
            for pi, line in enumerate(txt.split("\n")):
                p = tf.paragraphs[0] if pi == 0 else tf.add_paragraph()
                p.space_after = Pt(2)
                r = p.add_run()
                r.text = line
                r.font.name = (col_fonts[ci] if (col_fonts and ri > 0 and ci < len(col_fonts)) else FONT_NAME)
                r.font.size = Pt(int(round(font_size if ri > 0 else font_size + 1)))
                r.font.bold = (ri == 0 or ci == 0 or (ci == 1 and pi == 0 and header_fill == RED))
                r.font.color.rgb = WHITE if ri == 0 else (NAVY if ci == 0 else DARK)
    return tbl


def add_card(slide, x, y, w, h, title, bullets, border_color=NAVY, title_bg=NAVY, title_size=14, body_size=12):
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    bg.fill.solid()
    bg.fill.fore_color.rgb = RGBColor(0xF8, 0xFA, 0xFC)
    bg.line.color.rgb = border_color
    bg.line.width = Pt(1.75)
    bg.shadow.inherit = False

    hdr = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(0.42))
    hdr.fill.solid()
    hdr.fill.fore_color.rgb = title_bg
    hdr.line.fill.background()
    hdr.shadow.inherit = False
    htf = hdr.text_frame
    htf.vertical_anchor = MSO_ANCHOR.MIDDLE
    hp = htf.paragraphs[0]
    hp.alignment = PP_ALIGN.CENTER
    hr = hp.add_run()
    hr.text = title
    hr.font.name = FONT_NAME
    hr.font.size = Pt(title_size)
    hr.font.bold = True
    hr.font.color.rgb = WHITE

    tb = slide.shapes.add_textbox(Inches(x + 0.14), Inches(y + 0.48), Inches(w - 0.28), Inches(h - 0.56))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, (lead, rest) in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(6)
        r1 = p.add_run()
        r1.text = "• " + lead
        r1.font.name = FONT_NAME
        r1.font.size = Pt(body_size)
        r1.font.bold = True
        r1.font.color.rgb = border_color
        if rest:
            r2 = p.add_run()
            r2.text = rest
            r2.font.name = FONT_NAME
            r2.font.size = Pt(body_size)
            r2.font.color.rgb = DARK


def box(slide, x, y, w, h, title, sub, fill=NAVY):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    shp.line.color.rgb = RGBColor(0x42, 0x71, 0x9B)
    shp.line.width = Pt(1.25)
    shp.shadow.inherit = False
    tf = shp.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Inches(0.08)
    tf.margin_top = tf.margin_bottom = Inches(0.05)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = title
    r.font.bold = True
    r.font.size = Pt(13)
    r.font.color.rgb = WHITE
    r.font.name = FONT_NAME
    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    r2 = p2.add_run()
    r2.text = sub
    r2.font.size = Pt(10)
    r2.font.color.rgb = WHITE
    r2.font.name = FONT_NAME


def arrow(slide, x1, y1, x2, y2):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = RED
    c.line.width = Pt(2.25)
    etree.SubElement(c.line._get_or_add_ln(), "{%s}tailEnd" % NS["a"], type="triangle", w="med", len="med")


def caption(slide, x, y, w, h, text, size=11, color=NAVY, align=PP_ALIGN.CENTER):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(3)
        r = p.add_run()
        r.text = line
        r.font.size = Pt(int(round(size)))
        r.font.color.rgb = color
        r.font.name = FONT_NAME


def remove_slide(slide_obj):
    sldIdLst = prs.slides._sldIdLst
    for sldId in list(sldIdLst):
        if prs.part.related_slide(sldId.rId) == slide_obj:
            rId = sldId.rId
            sldIdLst.remove(sldId)
            prs.part.drop_rel(rId)
            break


# ==============================================================================
# SLIDE 1 (S[0]): Title Slide
# ==============================================================================
s = S[0]
boxes = {sh.text_frame.text.strip(): sh for sh in s.shapes if sh.has_text_frame and sh.text_frame.text.strip() in ("Title", "Theme")}
set_simple_text(
    boxes["Title"],
    "ConnectomeLab & NeuroRedTeam: Whole-Brain Simulation & Disease Repair\n"
    "Simulating Real Biological Wiring, Adversarial Fragility, Stroke & Parkinson's",
    size=22,
)
set_simple_text(
    boxes["Theme"],
    "Theme: Computational Neuroscience, Bio-Inspired AI & Preclinical Circuit Modeling\n"
    "Team: Govind  |  Bharath  |  Dhanush A  |  Shreenidhi Chalmi",
    size=17,
)
for b_shp, sz in ((boxes["Title"], "1700"), (boxes["Theme"], "1500")):
    for r in b_shp._element.findall(".//a:p", NS)[1].findall("a:r", NS):
        rp = r.find("a:rPr", NS)
        rp.set("sz", sz)
        sf = rp.find("a:solidFill", NS)
        if sf is not None:
            rp.remove(sf)
        sf = etree.Element("{%s}solidFill" % NS["a"])
        etree.SubElement(sf, "{%s}srgbClr" % NS["a"], val="FFFFFF")
        rp.insert(0, sf)


# ==============================================================================
# SLIDE 2 (S[1]): Experiential Learning Outline
# ==============================================================================
set_body(S[1], [
    (0, [("Experiential Learning Approach — 5 Clear Steps:", True)]),
    (1, [("1. Load Real Brain Wiring: ", True), ("Parsed the Nature (Oct 2024) Drosophila adult connectome (138,639 neurons & 15.09M physical synapses). Zero AI training.", False)]),
    (1, [("2. Build a 300× Faster Engine: ", True), ("Vectorized sparse-matrix physics cuts simulation time from 30 minutes per trial down to 0.78 seconds on a laptop.", False)]),
    (1, [("3. Red & Blue Team Testing: ", True), ("Red Team discovers minimal neuron bottlenecks that break behavior; Blue Team restores behavior via homeostatic plasticity.", False)]),
    (1, [("4. Simulate Stroke & Parkinson's Circuits: ", True), ("Modeled focal stroke paralysis (detour rewiring) and dopamine-loss disinhibition tremor (synaptic cooling repair).", False)]),
    (1, [("5. Clinical & Negative Controls: ", True), ("Verified 0.0 Hz on scrambled null brains and validated clinical findings via an in-person interview with a medical doctor.", False)]),
], size=16, sub_size=15)


# ==============================================================================
# SLIDE 3 (S[2]): Presentation Outline
# ==============================================================================
set_clean_title(S[2], "ConnectomeLab | Presentation Outline", size=28)
set_body(S[2], [
    (0, [("1. Introduction (Simple Analogy) & Research Papers Table", True)]),
    (0, [("2. Problem Definition, Objectives & Mathematical Formulas Table", True)]),
    (0, [("3. How Red Team Attacks & Blue Team Repairs + System Flowchart", True)]),
    (0, [("4. Core Validation (Nature 2024 Match + 0.0 Hz Scrambled Control + 3D Fly)", True)]),
    (0, [("5. Disease Model 1: Ischemic Stroke & Detour Rewiring", True)]),
    (0, [("6. Disease Model 2: Parkinson's Disease & Synaptic Cooling", True)]),
    (0, [("7. Clinical Expert Validation: Medical Doctor Interview Findings", True)]),
    (0, [("8. Engineering Outcomes, Real-World Applications, Conclusion & References", True)]),
], size=16)


# ==============================================================================
# SLIDE 4 (S[3]): Introduction (Simple Language)
# ==============================================================================
set_clean_title(S[3], "Introduction — Explained Simply", size=30)
set_body(S[3], [
    (0, [("Think of an Alien Microchip: ", True),
         ("Imagine finding an alien computer with no manual or software—just a high-resolution microscope photograph of every physical wire. If we plug electricity into its taste wires, will the mouth open automatically?", False)]),
    (0, [("Landmark Science (Nature, Oct 2024): ", True),
         ("Scientists scanned the complete brain of an adult fruit fly (138,639 neurons, 15,091,983 synapses). When electricity flows into 20 sugar sensors, feeding motor neuron MN9 automatically fires and the fly eats—with ZERO AI training and ZERO ML loss functions.", False)]),
    (0, [("Why We Built ConnectomeLab: ", True),
         ("The original Nature authors needed 20 to 30 minutes per single test trial. We engineered a vectorized sparse-matrix physics simulator running in 0.78 seconds (300× faster), coupled it to a 3D MuJoCo fly body, and added automated Attack (Red Team) & Repair (Blue Team) agents.", False)]),
    (0, [("Undeniable Proof: ", True),
         ("When we scramble the brain connections (keeping the exact same neurons and weights), motor output drops to 0.0 Hz—proving every behavior emerges purely from real evolved biology.", False)]),
], size=15)


# ==============================================================================
# SLIDE 5 (S[4]): Literature Review (Neat Separate Table)
# ==============================================================================
s = S[4]
set_clean_title(s, "Literature Review — Referenced Research Papers", size=26)
clear_body(s)
lit_rows = [
    ["Peer-Reviewed Paper", "What the Study Proved", "How ConnectomeLab Uses It"],
    ["Dorkenwald et al.\n(Nature, Oct 2024)", "Released FlyWire v783: world's first complete nanoscale map of an adult animal brain (138k neurons, 15M synapses).", "Provides the physical synaptic matrix Wᵢⱼ and cell-type labels (GABA, glutamate, dopamine, ACh)."],
    ["Shiu et al.\n(Nature, Oct 2024)", "Showed Leaky Integrate-and-Fire (LIF) biophysics on FlyWire predicts feeding reflexes with zero AI training.", "Provides exact biophysical constants; our fast engine matches Shiu et al. with Spearman ρ = +0.9464."],
    ["Honey & Sporns (2008)\nAlstott et al. (2009)", "Demonstrated destroying high-degree hub nodes collapses functional brain throughput 4× faster than random lesions.", "Forms the mathematical basis of our Focal Ischemic Stroke model (hub lesion vs. equal random control)."],
    ["Feany & Bender (2000)\nNarwal et al. (2024)", "Established Drosophila as a validated Parkinson's model; showed PPL1 dopamine neurons are acutely vulnerable.", "Guides our 353-neuron dopaminergic loss model, reproducing selective PPL1 collapse and disinhibition."],
    ["Turrigiano\n(Cell, 2008)", "Proved Homeostatic Synaptic Plasticity: injured neurons scale weights and shift thresholds to restore balance.", "Provides the exact biological rules (+6 mV bias, 3× boost, 0.33× cooling) used by Blue Team Defender++."],
]
add_table(s, 0.38, 1.28, 12.55, 5.40, [2.65, 4.95, 4.95], lit_rows, font_size=11, header_fill=NAVY)


# ==============================================================================
# SLIDE 6 (S[5]): Problem Definition & Objectives
# ==============================================================================
set_clean_title(S[5], "Problem Definition & Objectives", size=30)
set_body(S[5], [
    (0, [("The Core Scientific Gap:", True)]),
    (1, "Complete connectome scans now exist, yet simulating them took 30 minutes per trial—making large-scale disease & repair sweeps impossible on laptops."),
    (1, "Nobody had an automated Red/Blue adversarial framework to systematically break circuits (stroke hubs / dopamine loss) and discover minimal biological repairs."),
    (0, [("Project Objectives:", True)]),
    (1, [("1. 300× Simulation Engine: ", True), ("Simulate whole-brain LIF dynamics in < 1 second with verified agreement against Nature 2024.", False)]),
    (1, [("2. Adversarial Red Team: ", True), ("Discover minimal bottlenecks (1–3 neuron cuts or inhibitor injections) that paralyze motor output.", False)]),
    (1, [("3. Homeostatic Blue Team (Defender++): ", True), ("Repair paralyzed Stroke circuits (detours) and hyperactive Parkinson's circuits (synaptic cooling) without causing seizures.", False)]),
    (1, [("4. Visual & Clinical Validation: ", True), ("Couple brain spikes to a 3D physical fly, interactive web viewer, and validate findings with a medical doctor.", False)]),
], size=15, sub_size=14)


# ==============================================================================
# SLIDE 7 (S[6]): Mathematical Formulas & What They Do (Neat Unicode Table)
# ==============================================================================
s = S[6]
set_clean_title(s, "Mathematical Formulas & What Each Formula Does", size=25)
clear_body(s)
eq_rows = [
    ["Module / Step", "Mathematical Equation Used", "What This Formula Does (Plain English)"],
    [
        "1. Whole-Brain LIF\nMembrane Physics\n(Shiu et al. 2024)",
        "τₘ (dVᵢ / dt) = −(Vᵢ − V₀) + ∑ⱼ Wᵢⱼ Sⱼ(t − Δ) + I_stim(t)\nParams: V₀ = −52 mV, V_th = −45 mV, τₘ = 20 ms, Δ = 1.8 ms",
        "Calculates real voltage inside each neuron over 300 ms. Positive inputs raise voltage, negative inputs lower it; crossing −45 mV fires a real spike."
    ],
    [
        "2. Red Team Attack:\nTransmission Score",
        "Attack_Score[i] = Firing_Rate[i] × Synaptic_Weight[i → Motor]",
        "Measures how much electrical signal each upstream cell pumps into the mouth neuron, finding the exact 1–3 hub chokepoint to break feeding."
    ],
    [
        "3. Blue Team Repair:\n2-Step Detour Reach",
        "Detour_Reach[i] = W[i → Out] + 0.5 · ∑ₖ ( W[i → k] × W[k → Out] )",
        "Searches surviving uninjured neighbors up to 2 hops away to find intact 'side-street' detour paths routing current around dead stroke tissue."
    ],
    [
        "4. Homeostatic Rules\n(Turrigiano 2008)",
        "Paralysis (Stroke): V₀ ← V₀ + 6.0 mV  |  W_exc ← 3.0× W\nTremor (Parkinson's): W_runaway ← 0.33× W   (≤ 12 moves)",
        "Acts like a brain thermostat: amplifies quiet detour circuits (+6 mV, 3×) after stroke, OR cools down runaway inputs (0.33×) to stop tremor."
    ],
    [
        "5. Clinical Safety:\nExcitotoxicity Cap",
        "If  Rate_repaired > 1.30 × Rate_healthy  ⇒  Reject (Score = −∞)",
        "Safety guardrail that rejects any candidate repair pushing brain firing above 130% of normal—preventing epileptic seizures and cell toxicity."
    ],
]
add_table(
    s, 0.35, 1.25, 12.63, 5.48, [2.35, 5.45, 4.83], eq_rows,
    font_size=11, header_fill=RED, col_fonts=[FONT_NAME, "Calibri", FONT_NAME]
)


# ==============================================================================
# SLIDE 8 (S[7]): How Red Team Attacks & Blue Team Repairs
# ==============================================================================
s = S[7]
set_clean_title(s, "How the Red Team & Blue Team Work", size=28)
clear_body(s)
add_card(
    s, 0.45, 1.32, 6.05, 5.30,
    "RED TEAM (ATTACKER) — How It Knows What to Cut",
    [
        ("Strict Fair-Play Rule: ", "Never allowed to touch motor neurons (MN9) or sensory inputs directly."),
        ("Step 1 — Trace Electrical Current: ", "Runs healthy brain and scores every active upstream cell by (Firing Rate × Synaptic Weight)."),
        ("Step 2 — Greedy Bottleneck Search: ", "Tests top candidates individually, then pairs/triplets until feeding stops (< 10 Hz)."),
        ("Step 3 — Minimization Pruning: ", "Removes any non-essential neuron from the set so only the strictly minimal attack remains."),
        ("Discovered Vulnerabilities: ", "Cutting 3 command hubs collapses eating to 3.3 Hz; or driving just 2 GABA inhibitors silences eating with zero cuts!"),
    ],
    border_color=RED, title_bg=RED, title_size=13, body_size=12,
)
add_card(
    s, 6.80, 1.32, 6.05, 5.30,
    "BLUE TEAM (DEFENDER++) — On What Basis It Repairs",
    [
        ("Strict Realism Rules: ", "Dead neurons STAY DEAD (no regrowth). Max intervention budget: 12 neurons / 12 synapses."),
        ("Step 1 — Find Surviving Detours: ", "Ranks intact cells using 2-step topological graph reach around the damaged zone."),
        ("Step 2A — Paralysis Repair (Stroke): ", "Applies membrane bias (+6 mV) and weight boost (3×) on surviving detour side-streets."),
        ("Step 2B — Hyperactive Repair (Parkinson's): ", "Applies synaptic cooling (0.33× depression) to quiet down runaway excitatory drivers."),
        ("Step 3 — Seizure Rejection Ceiling: ", "Rejects any candidate pushing firing > 130% of normal (preventing epileptic excitotoxicity)."),
    ],
    border_color=BLUE, title_bg=BLUE, title_size=13, body_size=12,
)


# ==============================================================================
# SLIDE 9 (S[8]): System Architecture Flowchart
# ==============================================================================
s = S[8]
set_clean_title(s, "Methodology & Closed-Loop Architecture", size=28)
clear_body(s)
row1 = [
    ("1. 3D World (MuJoCo)", "Fly leg touches sugar mesh;\n100–150 Hz sensory spikes"),
    ("2. Fast Brain Engine", "13,131-neuron causal slice;\n0.78 s LIF solver (300× faster)"),
    ("3. Motor Output", "MN9 / MBON readout drives\n3D mouth extension or tone"),
    ("4. Red / Blue Agents", "Simulate Stroke / Parkinson's\n& test homeostatic repair"),
]
Wb, Hb, GAP, X0, Y1 = 2.78, 1.12, 0.38, 0.55, 1.40
for i, (t, sub) in enumerate(row1):
    x = X0 + i * (Wb + GAP)
    box(s, x, Y1, Wb, Hb, t, sub, fill=NAVY)
    if i < 3:
        arrow(s, x + Wb, Y1 + Hb / 2, x + Wb + GAP, Y1 + Hb / 2)

caption(s, 0.55, 2.70, 12.2, 0.4, "Adversarial Clinical Loop (Runs Live in Browser Dashboard & Custom Whole-Brain Videos):", size=13)
loop = [
    ("Healthy Baseline", "Verify normal motor rate\n(MN9 ~92 Hz; MBON ~60 Hz)"),
    ("Induce Pathology", "Focal stroke hubs ablated\nor 30% dopamine loss"),
    ("Select Repair", "2-step detour reach boost\nor 0.33× synaptic cooling"),
    ("Safety Check", "Must pass < 130% ceiling\n(no seizures / excitotoxicity)"),
    ("Null Control", "Verify 0.0 Hz on scrambled\nconnectome (zero hardcoding)"),
]
Wl, Hl, GL, XL, YL = 2.25, 1.35, 0.27, 0.55, 3.20
for i, (t, sub) in enumerate(loop):
    x = XL + i * (Wl + GL)
    box(s, x, YL, Wl, Hl, t, sub, fill=RED if i == 1 else (GREEN if i == 4 else NAVY))
    if i < 4:
        arrow(s, x + Wl, YL + Hl / 2, x + Wl + GL, YL + Hl / 2)

caption(
    s, 0.55, 4.90, 12.2, 1.35,
    "Platform Scale: 19,373 lines of custom Python across 125 modules | 17 automated validation & testing scripts |\n"
    "3D embodied MuJoCo physics fly | Interactive Web Console showing live RED attacked vs BLUE repaired neurons inside the real brain.",
    size=13, color=DARK,
)


# ==============================================================================
# SLIDE 10 (S[9]): Core Biological Validation (Shiu + 3D Brain + 0.0 Hz Control)
# ==============================================================================
s = S[9]
set_clean_title(s, "Biological Validation & 0.0 Hz Scrambled Control", size=25)
clear_body(s)
shiu_img = os.path.join(ROOT, "results", "validation", "shiu_vs_my_simulator.png")
fly_img  = os.path.join(ROOT, "virtual_fly", "out", "female_healthy_taste.png")
if os.path.exists(shiu_img):
    s.shapes.add_picture(shiu_img, Inches(0.45), Inches(1.22), width=Inches(5.25))
if os.path.exists(fly_img):
    s.shapes.add_picture(fly_img, Inches(6.05), Inches(1.30), width=Inches(6.85))
caption(
    s, 6.05, 4.35, 6.85, 2.25,
    "Left: Whole-brain correlation with Shiu et al. (Nature 2024)\n"
    "reaches Spearman ρ = +0.9464 (86% top-50 overlap) in 0.78 s.\n\n"
    "Above: Real-time 3D MuJoCo Fly driven by 138,639 neurons.\n"
    "Scrambled wiring control drops to 0.0 Hz (mouth stays closed).",
    size=12.5, color=NAVY, align=PP_ALIGN.LEFT,
)


# ==============================================================================
# SLIDE 11 (S[10]): Disease 1 — Ischemic Stroke & Detour Rewiring
# ==============================================================================
s = S[10]
set_clean_title(s, "Disease Model 1: Ischemic Stroke & Motor Recovery", size=25)
clear_body(s)
stroke_img = os.path.join(ROOT, "results", "disease_like", "stroke_lesion_repair.png")
if os.path.exists(stroke_img):
    s.shapes.add_picture(stroke_img, Inches(0.38), Inches(1.28), width=Inches(7.75))

add_card(
    s, 8.28, 1.28, 4.65, 5.30,
    "Stroke: Blocked Highway Analogy",
    [
        ("How It Works: ", "Destroyed high-degree hub neurons (Honey & Sporns 2008). Cutting 2% hubs drops feeding 4× faster than random cuts (27.3 vs 100 Hz)."),
        ("Focal Attack Demo: ", "Killing just 3 command hubs collapses MN9 from 103.3 Hz to 3.3 Hz (fly paralyzed)."),
        ("Clinical Repair (Vicariation): ", "Dead cells never grow back. Blue Team boosts surviving detour neurons (+6 mV / 3×), restoring feeding to 80.2 Hz (1% lesion) and 80.0 Hz (3-hub attack)."),
        ("Null Control Proof: ", "Identical repair on scrambled brain yields 0.0 Hz (0% recovery)."),
    ],
    border_color=RED, title_bg=RED, title_size=13, body_size=12,
)
caption(
    s, 0.38, 4.85, 7.75, 1.70,
    "Left Chart (20 Held-Out Evaluation Seeds): Hub-targeted stroke collapses motor feeding steeply while equal random damage spares it.\n"
    "Right Panel: Blue Team Defender restores paralyzed circuits using surviving detours; scrambled connectomes yield 0.0% recovery.\n"
    "Note: Circuit-level perturbation model of axonal loss (no vascular blood flow mechanics).",
    size=10, color=DARK, align=PP_ALIGN.LEFT,
)


# ==============================================================================
# SLIDE 12 (S[11]): Disease 2 — Parkinson's Disease & Synaptic Cooling
# ==============================================================================
s = S[11]
set_clean_title(s, "Disease Model 2: Parkinson's & Synaptic Cooling", size=25)
clear_body(s)
pd_img = os.path.join(ROOT, "results", "disease_like", "dan_v2.png")
if os.path.exists(pd_img):
    s.shapes.add_picture(pd_img, Inches(0.38), Inches(1.28), width=Inches(7.75))

add_card(
    s, 8.28, 1.28, 4.65, 5.30,
    "Parkinson's: Cut Car Brakes Analogy",
    [
        ("Cluster Specificity: ", "Mapped all 353 Dopamine neurons. 10% PPL1 loss drops drive 27.8%, while 353 non-DAN bystanders cause 0.0% drop."),
        ("The Disinhibition Paradox: ", "Dopamine acts as movement brakes. Losing 30% DANs snaps the brakes → motor readout surges to 132–180% (Tremor!)."),
        ("Synaptic Cooling Repair: ", "Naive boosting triggers seizures (246 Hz). Defender++ cools 3 runaway inputs (0.33×), safely restoring 97.9% of normal (58.3 vs 59.6 Hz)!"),
        ("Biological Limit Found: ", "At 20% loss, 1 synapse restores 100%; severe loss hits the 12-synapse budget ceiling."),
    ],
    border_color=BLUE, title_bg=BLUE, title_size=13, body_size=12,
)
caption(
    s, 0.38, 5.02, 7.75, 1.55,
    "Left Chart: PPL1 vulnerability matches Feany & Bender (Nature 2000) & Narwal et al. (2024); active bystanders stay flat.\n"
    "Right Chart: 20% loss recovers 100% with 1 synapse; shuffled null produces 145.5 Hz uncalibrated runaway.\n"
    "Note: Circuit-level loss of dopaminergic output (no dopamine receptors or pharmacology).",
    size=10, color=DARK, align=PP_ALIGN.LEFT,
)


# ==============================================================================
# SLIDE 13 (S[12]): Separate Slide — Clinical Doctor Interview Validation
# ==============================================================================
s = S[12]
set_clean_title(s, "Clinical Validation — Medical Doctor Interview", size=25)
clear_body(s)
doc_rows = [
    ["Clinical Question Discussed", "Doctor's Medical Insight (In-Person Interview)", "How It Validates Our Project"],
    ["1. Why does a fruit fly brain\nhelp human medicine?", "~75% of human disease genes exist in Drosophila; action potentials and neurotransmitters (GABA, dopamine, ACh) obey identical laws.", "Confirms FlyWire is the world's only complete nanoscale brain template for preclinical hypothesis screening."],
    ["2. Does our Stroke detour\nrepair match clinical reality?", "Dead adult CNS neurons NEVER regenerate after ischemic stroke. Clinical rehabilitation works entirely via detour rewiring ('vicariation').", "Directly validates our constraint that dead hubs stay dead and our Blue Team 2-step detour search."],
    ["3. Why did dopamine loss\ncause 180% hyperactive firing?", "In Parkinson's, dopamine loss removes basal ganglia inhibitory braking, causing hyperactive disinhibition & resting tremors.", "Confirms our Case C hyperactivity was genuine tremor physiology, and validates our 0.33× synaptic cooling fix."],
    ["4. Why enforce a strict\n130% overshoot ceiling?", "Over-stimulating injured human neural circuits causes glutamate excitotoxicity, calcium overload, and clinical epileptic seizures.", "Endorses our 1.3× ceiling as vital patient safety and identifies our 12-neuron budget as an in-silico DBS target finder."],
]
add_table(s, 0.38, 1.28, 12.55, 5.30, [2.8, 5.2, 4.55], doc_rows, font_size=11, header_fill=GREEN)


# ==============================================================================
# SLIDE 14 (S[13]): Outcomes, Engineering Scale & Applications
# ==============================================================================
s = S[13]
set_clean_title(s, "Engineering Scale & Real-World Applications", size=26)
set_body(s, [
    (0, [("Engineering Scale Delivered:", True)]),
    (1, "19,373 lines of custom Python across 125 modules; 17 automated test & validation scripts; 3D MuJoCo embodied fly + slow-motion brain videos + interactive clinical web console."),
    (0, [("Real-World Applications:", True)]),
    (1, [("1. In-Silico Deep Brain Stimulation (DBS) Discovery: ", True), ("Pinpoints minimal surviving circuit nodes (≤ 12 neurons) to restore function without whole-brain drugs.", False)]),
    (1, [("2. Preclinical Drug & Safety Screening: ", True), ("90% of CNS drugs fail clinical trials; our 0.78 s simulator enables high-throughput circuit screening before live animal trials.", False)]),
    (1, [("3. Ultra-Low-Power Neuromorphic Robotics: ", True), ("A fly brain navigates 3D environments on < 1 milliwatt of power—providing an exact biological blueprint for micro-drone chips.", False)]),
], size=15, sub_size=14)


# ==============================================================================
# SLIDE 15 (S[14]): Conclusion & Scientific Scope
# ==============================================================================
s = S[14]
set_clean_title(s, "Conclusion & Scientific Scope", size=28)
set_body(s, [
    (0, [("What We Proved:", True)]),
    (1, "Real behavior (103 Hz feeding, 3D proboscis extension) emerges naturally from the Nature 2024 connectome with ZERO AI training—dropping to 0.0 Hz when connections are scrambled."),
    (1, "Our Red Team finds 1- to 3-neuron vulnerabilities; our Blue Team repairs paralysis via surviving detours (80 Hz) and calms Parkinsonian tremor via synaptic cooling (97.9% normal) without seizures."),
    (0, [("Honest Scientific Boundaries:", True)]),
    (1, "These are deterministic circuit-level biophysical simulations—not vascular stroke treatments or pharmaceutical human cures. Physical tipping points (e.g., 5% stroke / 50% DAN loss limits) are reported openly."),
    (0, [("Future Scope: ", True), ("Compare MaleCNS (211k neurons) vs. Female FlyWire connectomes and deploy the sparse LIF engine onto neuromorphic hardware (Loihi 2).", False)]),
], size=15, sub_size=14)


# ==============================================================================
# SLIDE 16 (S[16] — actual template4 References slide!): References Table
# ==============================================================================
s_ref = S[16]
set_clean_title(s_ref, "References", size=30)
clear_body(s_ref)
ref_rows = [
    ["#", "Full Peer-Reviewed Academic Citation"],
    ["1", "Dorkenwald, S., Matsliah, A., Sterling, A. R., et al. (2024). Neuronal wiring diagram of an adult brain (FlyWire v783). Nature, 634, 124-138."],
    ["2", "Shiu, P. K., Sterne, G. R., Spiller, N., et al. (2024). A Drosophila computational brain model reveals sensorimotor processing. Nature, 634, 210-219."],
    ["3", "Honey, C. J., & Sporns, O. (2008). Dynamical consequences of lesions in cortical networks. Human Brain Mapping, 29, 802-809."],
    ["4", "Alstott, J., Breakspear, M., Hagmann, P., Cammoun, L., & Sporns, O. (2009). Modeling the impact of lesions in the human brain. PLoS Comput. Biol., 5(6)."],
    ["5", "Feany, M. B., & Bender, W. W. (2000). A Drosophila model of Parkinson's disease. Nature, 404, 394-398."],
    ["6", "Narwal, S., et al. (2024). Systematic vulnerability of Drosophila dopaminergic neuron clusters (PPL1/PPM3). Frontiers in Cellular Neuroscience, 18."],
    ["7", "Turrigiano, G. G. (2008). The self-tuning neuron: synaptic scaling of excitatory synapses. Cell, 135(3), 422-435."],
    ["8", "Vaxenburg, R., Siwanowicz, I., Merel, J., et al. (2025). Whole-body physics simulation of fruit fly locomotion (NeuroMechFly / MuJoCo). Nature, 643, 1312-1320."],
]
add_table(s_ref, 0.40, 1.26, 12.50, 5.45, [0.55, 11.95], ref_rows, font_size=11, header_fill=NAVY)


# Remove unused template slides S[15], S[17], S[18], keeping S[16] (References) & S[19] (Thank You)
for unused in (S[15], S[17], S[18]):
    remove_slide(unused)

# Renumber all final slides cleanly (1..17)
final_slides = list(prs.slides)
for idx, sl in enumerate(final_slides, 1):
    set_slide_number(sl, idx)

prs.save(OUT)
print(f"Successfully generated {OUT} with {len(final_slides)} slides!")
