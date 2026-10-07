"""Build the NeuroRedTeam study guide (private learning document for the team) from the chapter files ch*.md.

Mini-markup: '# ' part title (new page), '## ' lesson, '### ' sub-heading, '- ' bullet, '1. ' numbered,
'> ' everyday-terms box, '! ' key-point box, '| a | b |' table rows, '```' code block, '[[fig:file.png|caption]]'
figure, blank line = new paragraph; **bold** and *italic* inline.
Output: study_guide/out/NeuroRedTeam_Study_Guide.docx (PDF made with Word).
"""
import glob, os, re
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "..", "..", "..", "results", "figures"); FIG2 = os.path.join(HERE, "..", "..", "ieee_figs"); FIG3 = os.path.join(HERE, "diagrams")
OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
FONT, MONO = "Calibri", "Consolas"
INK, ACCENT, SOFT_BLUE, SOFT_AMBER = RGBColor(0x1F, 0x29, 0x37), RGBColor(0x1F, 0x4E, 0x8C), "E8F0FB", "FFF4DE"
TOK = re.compile(r"(\*\*.+?\*\*|\*.+?\*|`.+?`)")

d = Document()
st = d.styles["Normal"]; st.font.name = FONT; st.font.size = Pt(11); st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
st.paragraph_format.space_after = Pt(6); st.paragraph_format.line_spacing = 1.15
sec = d.sections[0]; sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)
sec.left_margin = sec.right_margin = Inches(0.9); sec.top_margin = sec.bottom_margin = Inches(0.85)


def runs(p, text, size=None, bold=False, color=None):
    for t in TOK.split(text):
        if not t: continue
        if t.startswith("**") and t.endswith("**") and len(t) > 4: r = p.add_run(t[2:-2]); r.bold = True
        elif t.startswith("`") and t.endswith("`") and len(t) > 2: r = p.add_run(t[1:-1]); r.font.name = MONO; r.font.size = Pt(9.5)
        elif t.startswith("*") and t.endswith("*") and len(t) > 2: r = p.add_run(t[1:-1]); r.italic = True
        else: r = p.add_run(t)
        if bold: r.bold = True
        if size and not (t.startswith("`") and t.endswith("`")): r.font.size = Pt(size)
        if color is not None: r.font.color.rgb = color


def shade(cell_or_p, fill):
    el = cell_or_p._tc if hasattr(cell_or_p, "_tc") else cell_or_p._p
    pr = el.get_or_add_tcPr() if hasattr(cell_or_p, "_tc") else el.get_or_add_pPr()
    s = OxmlElement("w:shd"); s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), fill); pr.append(s)


def box(text, fill, label):
    t = d.add_table(rows=1, cols=1); t.alignment = WD_TABLE_ALIGNMENT.CENTER; c = t.cell(0, 0); shade(c, fill)
    p = c.paragraphs[0]; runs(p, label + "  ", bold=True, color=ACCENT); runs(p, text)
    d.add_paragraph().paragraph_format.space_after = Pt(2)


def heading(text, level):
    sizes = {1: 24, 2: 17, 3: 13}
    p = d.add_paragraph(); p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt({1: 0, 2: 14, 3: 8}[level]); p.paragraph_format.space_after = Pt({1: 14, 2: 6, 3: 3}[level])
    runs(p, text, size=sizes[level], bold=True, color=ACCENT if level < 3 else INK)
    if level == 2:
        b = OxmlElement("w:pBdr"); bt = OxmlElement("w:bottom")
        for k, v in (("val", "single"), ("sz", "6"), ("space", "1"), ("color", "1F4E8C")): bt.set(qn("w:" + k), v)
        b.append(bt); p._p.get_or_add_pPr().append(b)
    return p


def table(rows):
    t = d.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.cell(i, j); c.text = ""; p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(0)
            runs(p, v.strip(), size=9.5, bold=(i == 0))
            if i == 0: shade(c, "DCE6F2")
    d.add_paragraph().paragraph_format.space_after = Pt(2)


def figure(spec):
    f, cap = spec.split("|", 1)
    path = next((os.path.join(x, f) for x in (FIG3, FIG, FIG2) if os.path.exists(os.path.join(x, f))), None)
    if not path: raise FileNotFoundError(f)
    p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Inches(6.2))
    c = d.add_paragraph(); runs(c, cap, size=9.5, color=RGBColor(0x55, 0x55, 0x55))


def render(md):
    lines = md.splitlines(); i = 0; para = []

    def flush():
        if para:
            p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.LEFT; runs(p, " ".join(para)); para.clear()
    while i < len(lines):
        ln = lines[i].rstrip()
        if ln.startswith("```"):
            flush(); code = []; i += 1
            while not lines[i].startswith("```"): code.append(lines[i]); i += 1
            t = d.add_table(rows=1, cols=1); c = t.cell(0, 0); shade(c, "F3F4F6"); p = c.paragraphs[0]
            r = p.add_run("\n".join(code)); r.font.name = MONO; r.font.size = Pt(8.5)
            d.add_paragraph().paragraph_format.space_after = Pt(2)
        elif ln.startswith("# "):
            flush()
            if len(d.paragraphs) > 3: d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
            heading(ln[2:], 1)
        elif ln.startswith("## "): flush(); heading(ln[3:], 2)
        elif ln.startswith("### "): flush(); heading(ln[4:], 3)
        elif ln.startswith(">> "): flush(); box(ln[3:], "E6F4EA", "Worked example:")
        elif ln.startswith("?? "): flush(); box(ln[3:], "FDECEA", "Common mistake:")
        elif ln.startswith("** "): flush(); box(ln[3:], "EFE7F7", "Remember this:")
        elif ln.startswith("> "): flush(); box(ln[2:], SOFT_BLUE, "Think of it like this:")
        elif ln.startswith("! "): flush(); box(ln[2:], SOFT_AMBER, "Key point:")
        elif ln.startswith("[[fig:"): flush(); figure(ln[6:-2])
        elif ln.startswith("|"):
            flush(); rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c for c in lines[i].strip().strip("|").split("|")]
                if not all(set(c.strip()) <= set("-: ") for c in cells): rows.append(cells)
                i += 1
            table(rows); continue
        elif ln.startswith("- ") or re.match(r"^\d+\. ", ln) or ln.startswith("  - "):
            flush(); sub = ln.startswith("  - ")
            txt = ln[4:] if sub else (ln[2:] if ln.startswith("- ") else ln)
            if re.match(r"^\d+\. ", ln):                  # numbered: written number + hanging indent, so every list restarts at 1
                p = d.add_paragraph(); f = p.paragraph_format; f.left_indent = Inches(0.3); f.first_line_indent = Inches(-0.25)
                p.paragraph_format.space_after = Pt(2); runs(p, ln.split(" ", 1)[0] + "  " + ln.split(" ", 1)[1])
            else:
                p = d.add_paragraph(style="List Bullet 2" if sub else "List Bullet"); p.paragraph_format.space_after = Pt(2); runs(p, txt)
        elif not ln.strip(): flush()
        else: para.append(ln.strip())
        i += 1
    flush()


# ---- cover
p = d.add_paragraph(); p.paragraph_format.space_before = Pt(120)
runs(p, "NeuroRedTeam", size=36, bold=True, color=ACCENT)
runs(d.add_paragraph(), "From Zero to Hero — Beginner's Edition", size=20, color=INK)
runs(d.add_paragraph(), "A friendly textbook that explains the whole NeuroRedTeam project from scratch — no biology, statistics "
     "or coding background needed. Read it one chapter at a time.", size=12)
p = d.add_paragraph(); p.paragraph_format.space_before = Pt(40)
runs(p, "Govind Praveen · Bharath B L · Dhanush A · Shreenidhi Chalmi\nFaculty mentor: Prof. Deepika Dash · RV College of Engineering, Bengaluru", size=11)
p = d.add_paragraph(); p.paragraph_format.space_before = Pt(30)
runs(p, "PRIVATE LEARNING DOCUMENT for the team. It explains the results honestly, including the ones that were not "
     "confirmed, because you need to know them to defend the paper. Not for submission or public posting.", size=9.5,
     color=RGBColor(0xA0, 0x30, 0x30))
for f in sorted(glob.glob(os.path.join(HERE, "ch*.md"))): render(open(f, encoding="utf-8").read())
path = os.path.join(OUT, "NeuroRedTeam_Beginners_Textbook.docx"); d.save(path); print("saved", path)
