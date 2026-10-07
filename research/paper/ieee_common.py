"""Formatting helpers for the IEEE conference-format paper (two columns, Times New Roman 10 pt).

Inline markup understood by p/rich/table cells: **bold**, *italic*, ^{superscript}, _{subscript}.
"""
import os
import re
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

TNR = "Times New Roman"
J, C, L = WD_ALIGN_PARAGRAPH.JUSTIFY, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT
_TOK = re.compile(r"(\*\*.+?\*\*|\*.+?\*|\^\{.+?\}|_\{.+?\})")


def parse(text):
    """Split inline markup into (text, flags) runs; flags: b bold, i italic, s superscript, u subscript."""
    out = []
    for t in _TOK.split(text):
        if not t: continue
        if t.startswith("**") and t.endswith("**") and len(t) > 4: out.append((t[2:-2], "b"))
        elif t.startswith("*") and t.endswith("*") and len(t) > 2: out.append((t[1:-1], "i"))
        elif t.startswith("^{"): out.append((t[2:-1], "s"))
        elif t.startswith("_{"): out.append((t[2:-1], "u"))
        else: out.append((t, ""))
    return out


def _runs(q, text, size, bold=False, italic=False, smallcaps=False):
    for t, f in parse(text):
        r = q.add_run(t); r.font.size = Pt(size); r.font.name = TNR; r.font.small_caps = smallcaps
        r.bold = bold or "b" in f; r.italic = italic or "i" in f
        r.font.superscript = "s" in f; r.font.subscript = "u" in f


class Paper:
    def __init__(self, figdir, banner=None, banner_rgb=(0xC0, 0x00, 0x00)):
        self.figdir = figdir; d = self.d = Document()
        st = d.styles["Normal"]; st.font.name = TNR; st.font.size = Pt(10); st.element.rPr.rFonts.set(qn("w:eastAsia"), TNR)
        st.paragraph_format.space_after = Pt(0); st.paragraph_format.line_spacing = 1.0
        s = d.sections[0]; s.page_width, s.page_height = Inches(8.5), Inches(11)
        s.top_margin, s.bottom_margin = Inches(0.75), Inches(1.0); s.left_margin = s.right_margin = Inches(0.625)
        self.banner, self.banner_rgb = banner, banner_rgb
        if banner: self._banner(s)

    def _banner(self, s):
        hp = s.header.paragraphs[0]; hp.alignment = C; r = hp.add_run(self.banner)
        r.bold = True; r.font.size = Pt(8); r.font.color.rgb = RGBColor(*self.banner_rgb); r.font.name = TNR

    def page_numbers(self):
        """Centred page number in the footer (PAGE field)."""
        q = self.d.sections[0].footer.paragraphs[0]; q.alignment = C
        for kind, txt in (("begin", None), (None, " PAGE "), ("end", None)):
            r = q.add_run(); r.font.size = Pt(8); r.font.name = TNR
            if kind:
                e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), kind); r._r.append(e)
            else:
                e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt; r._r.append(e)

    def columns(self, n):
        s = self.d.add_section(WD_SECTION.CONTINUOUS); sp = s._sectPr; c = sp.find(qn("w:cols"))
        if c is None: c = OxmlElement("w:cols"); sp.append(c)
        c.set(qn("w:num"), str(n)); c.set(qn("w:space"), str(int(0.25 * 1440)))

    def two_columns(self): self.columns(2)

    def p(self, text="", size=10, bold=False, italic=False, align=J, after=0, before=0, indent=True, smallcaps=False):
        q = self.d.add_paragraph(); q.alignment = align; f = q.paragraph_format; f.space_after = Pt(after); f.space_before = Pt(before)
        if indent and align == J: f.first_line_indent = Inches(0.14)
        if text: _runs(q, text, size, bold, italic, smallcaps)
        return q

    def bullet(self, text, label="•", size=10):
        q = self.d.add_paragraph(); q.alignment = J; f = q.paragraph_format
        f.left_indent = Inches(0.25); f.first_line_indent = Inches(-0.15); f.space_after = Pt(1)
        _runs(q, label + " " + text, size)
        return q

    def h1(self, t): self.p(t, align=C, before=8, after=4, smallcaps=True, indent=False).paragraph_format.keep_with_next = True
    def h2(self, t): self.p(t, italic=True, align=L, before=4, after=2, indent=False).paragraph_format.keep_with_next = True

    def fig(self, fname, label, caption, width=3.45):
        q = self.d.add_paragraph(); q.alignment = C; q.paragraph_format.space_before = Pt(4); q.paragraph_format.keep_with_next = True
        q.add_run().add_picture(os.path.join(self.figdir, fname), width=Inches(width))
        c = self.d.add_paragraph(); c.alignment = J; c.paragraph_format.space_after = Pt(6)
        _runs(c, label + " " + caption, 8)

    def wide_fig(self, fname, label, caption, width=6.0, where="top", shift=0):
        """IEEE 'figure*': a floating text box across both columns at the top (or bottom) of the page on which it is
        anchored, holding the picture and an editable caption; text in both columns wraps above/below it."""
        from PIL import Image
        full = self.d.sections[0].page_width - self.d.sections[0].left_margin - self.d.sections[0].right_margin
        tmp = self.d.add_paragraph()                       # build picture + caption normally, then move into the box
        tmp.alignment = C; tmp.add_run().add_picture(os.path.join(self.figdir, fname), width=Inches(width))
        cap = self.d.add_paragraph(); cap.alignment = J; cap.paragraph_format.space_before = Pt(3)
        _runs(cap, label + " " + caption, 8)
        w, h = Image.open(os.path.join(self.figdir, fname)).size
        lines = 1 + len(label + caption) // 150
        cy = int(Inches(width * h / w) + Pt(3 + 10 * lines) + Pt(4))
        self._nid = getattr(self, "_nid", 900) + 1
        xml = (
            f'<w:r xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
            f'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
            f'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            f'xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape"><w:drawing>'
            f'<wp:anchor distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="{251659264 + self._nid}" '
            f'behindDoc="0" locked="0" layoutInCell="1" allowOverlap="0">'
            f'<wp:simplePos x="0" y="0"/>'
            f'<wp:positionH relativeFrom="margin"><wp:align>center</wp:align></wp:positionH>'
            f'<wp:positionV relativeFrom="margin"><wp:align>{where}</wp:align></wp:positionV>'
            f'<wp:extent cx="{int(full)}" cy="{cy}"/><wp:effectExtent l="0" t="0" r="0" b="0"/>'
            f'<wp:wrapTopAndBottom distT="0" distB="{int(Pt(8))}"/>'
            f'<wp:docPr id="{self._nid}" name="{label}"/><wp:cNvGraphicFramePr/>'
            f'<a:graphic><a:graphicData uri="http://schemas.microsoft.com/office/word/2010/wordprocessingShape">'
            f'<wps:wsp><wps:cNvSpPr txBox="1"/><wps:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{int(full)}" cy="{cy}"/>'
            f'</a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln><a:noFill/></a:ln></wps:spPr>'
            f'<wps:txbx><w:txbxContent/></wps:txbx>'
            f'<wps:bodyPr rot="0" vert="horz" wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="t" anchorCtr="0">'
            f'<a:spAutoFit/></wps:bodyPr></wps:wsp></a:graphicData></a:graphic></wp:anchor></w:drawing></w:r>')
        from lxml import etree
        run = etree.fromstring(xml)
        box = run.find(".//" + qn("w:txbxContent"))
        for el in (tmp._p, cap._p):
            el.getparent().remove(el); box.append(el)
        host = self.d.add_paragraph(); f = host.paragraph_format; f.space_after = Pt(0); f.line_spacing = Pt(1)
        host._p.append(run)
        # shift = move the anchor this many body elements later (a float anchored low on a page leaves a gap in Word)
        self.__dict__.setdefault("_shifts", []).append((host._p, shift))

    def table(self, caption, rows, widths, size=7.5):
        c = self.p(caption, size=8, align=C, before=6, after=2, smallcaps=True, indent=False); c.paragraph_format.keep_with_next = True
        t = self.d.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, row in enumerate(rows):
            for j, v in enumerate(row):
                cell = t.cell(i, j); cell.width = Inches(widths[j]); cell.text = ""
                q = cell.paragraphs[0]; q.alignment = C; _runs(q, str(v), size, bold=i == 0)
                if i < len(rows) - 1: q.paragraph_format.keep_with_next = True
        self.d.add_paragraph().paragraph_format.space_after = Pt(2)

    def title_block(self, title, authors):
        self.p(title, size=22, align=C, after=12, indent=False)
        t = self.d.add_table(rows=(len(authors) + 2) // 3, cols=3); t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for k, (name, sub, dept) in enumerate(authors):
            cell = t.cell(k // 3, k % 3); cell.text = ""
            for j, (txt, sz, it) in enumerate(((name, 11, False), (dept, 9, True), ("RV College of Engineering", 9, True), ("Bengaluru, India", 9, False), (sub, 9, False))):
                q = cell.paragraphs[0] if j == 0 else cell.add_paragraph(); q.alignment = C
                r = q.add_run(txt); r.font.size = Pt(sz); r.italic = it; r.font.name = TNR
            cell.paragraphs[-1].paragraph_format.space_after = Pt(8)
        self.p("", after=6)

    def references(self, refs):
        self.h1("References")
        for k, r in enumerate(refs):
            q = self.d.add_paragraph(); q.alignment = J; f = q.paragraph_format
            f.left_indent = Inches(0.3); f.first_line_indent = Inches(-0.3); f.space_after = Pt(1)
            _runs(q, f"[{k + 1}]\t{r}", 8)

    def save(self, path):
        def keep_next(e):  # heading or table caption: an anchor must not sit right after it
            return e is not None and e.tag == qn("w:p") and e.find(qn("w:pPr") + "/" + qn("w:keepNext")) is not None
        body = self.d.element.body
        for i, (el, k) in enumerate(getattr(self, "_shifts", [])):
            for _ in range(k):
                nxt = el.getnext()
                if nxt is None or nxt.tag == qn("w:sectPr"): break
                nxt.addnext(el)
            while keep_next(el.getprevious()) and el.getnext() is not None and el.getnext().tag != qn("w:sectPr"):
                el.getnext().addnext(el)
            if i:                                   # keep figure order: never before the previous figure's anchor
                prev = self._shifts[i - 1][0]
                if list(body).index(el) < list(body).index(prev): prev.addnext(el)
        for s in self.d.sections[1:]:
            s.header.is_linked_to_previous = True
            s.footer.is_linked_to_previous = True
        self.d.save(path)
