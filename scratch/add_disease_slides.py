import os
import sys
import pptx
from pptx.util import Inches, Pt
from pptx.enum.shapes import MSO_SHAPE
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PPT_PATH = os.path.join(ROOT, "ConnectomeLab_Live_Presentation.pptx")

prs = pptx.Presentation(PPT_PATH)
blank_layout = prs.slide_layouts[6] # Blank

# Color palette
C_BG = RGBColor(0x0B, 0x11, 0x1E)
C_CARD = RGBColor(0x13, 0x1D, 0x31)
C_PILL_BG = RGBColor(0x00, 0xD2, 0xD3)
C_PILL_TXT = RGBColor(0x0B, 0x11, 0x1E)
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_SUB = RGBColor(0x94, 0xA3, 0xB8)
C_BODY = RGBColor(0xE2, 0xE8, 0xF0)
C_CYAN = RGBColor(0x38, 0xBD, 0xF8)
C_GREEN = RGBColor(0x34, 0xD3, 0x99)
C_AMBER = RGBColor(0xFB, 0xBF, 0x24)

def add_base_slide(pill_text, title_text, subtitle_text):
    slide = prs.slides.add_slide(blank_layout)
    
    # 1. Background
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
    bg.fill.solid()
    bg.fill.fore_color.rgb = C_BG
    bg.line.fill.background()
    
    # 2. Category Pill
    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(0.42), Inches(3.4), Inches(0.35))
    pill.fill.solid()
    pill.fill.fore_color.rgb = C_PILL_BG
    pill.line.fill.background()
    tf_p = pill.text_frame
    tf_p.word_wrap = True
    p = tf_p.paragraphs[0]
    p.text = pill_text
    p.font.size = Pt(10)
    p.font.bold = True
    p.font.color.rgb = C_PILL_TXT
    p.alignment = PP_ALIGN.CENTER
    
    # 3. Title & Subtitle Box
    t_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.82), Inches(11.7), Inches(0.95))
    tf_t = t_box.text_frame
    tf_t.word_wrap = True
    p0 = tf_t.paragraphs[0]
    p0.text = title_text
    p0.font.size = Pt(22)
    p0.font.bold = True
    p0.font.color.rgb = C_WHITE
    
    p1 = tf_t.add_paragraph()
    p1.text = subtitle_text
    p1.font.size = Pt(12)
    p1.font.color.rgb = C_SUB
    
    # 4. Left Card Shape
    left_card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.85), Inches(5.6), Inches(5.15))
    left_card.fill.solid()
    left_card.fill.fore_color.rgb = C_CARD
    left_card.line.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    
    # 5. Right Card Shape
    right_card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.65), Inches(1.85), Inches(5.85), Inches(5.15))
    right_card.fill.solid()
    right_card.fill.fore_color.rgb = C_CARD
    right_card.line.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    
    return slide

# ─────────────────────────────────────────────────────────────────────────────
# SLIDE 8: STROKE FOCAL LESION
# ─────────────────────────────────────────────────────────────────────────────
slide8 = add_base_slide(
    "CLINICAL EXTENSION ● FOCAL STROKE CIRCUIT LESIONS",
    "Spatial Ischemic Lesions & Topological Fragility",
    "Circuit-level modeling of focal neural damage (Alstott et al. 2009) & hub vulnerability (Honey & Sporns 2008)"
)

# Slide 8 Left Card Text
box8_l = slide8.shapes.add_textbox(Inches(1.0), Inches(2.0), Inches(5.2), Inches(4.85))
tf8 = box8_l.text_frame
tf8.word_wrap = True

def add_bullet(tf, header, body, header_color=C_CYAN):
    p = tf.add_paragraph() if tf.paragraphs[0].text else tf.paragraphs[0]
    p.space_after = Pt(8)
    r1 = p.add_run()
    r1.text = header + "\n"
    r1.font.size = Pt(12)
    r1.font.bold = True
    r1.font.color.rgb = header_color
    
    r2 = p.add_run()
    r2.text = body
    r2.font.size = Pt(10.5)
    r2.font.color.rgb = C_BODY

add_bullet(tf8, "1. 3D Spatial Lesion Placement", 
           "Uses 3D Euclidean nearest-neighbor clustering centered on physical synaptic dense zones to simulate realistic ischemic tissue damage.")

add_bullet(tf8, "2. Site-Dependent Deficits (Alstott 2009)", 
           "Lesions centered on the feeding circuit collapse MN9 output to 0.0 Hz, while lesions in distant neuropils cause 0% drop, proving anatomical localization.")

add_bullet(tf8, "3. Hub Vulnerability (Honey & Sporns 2008)", 
           "Ablating top-degree hub neurons collapses circuit transmission 4× faster than random lesions of identical size (1% hub lesion drops rate from 76 to 15 Hz).")

add_bullet(tf8, "4. Algorithmic Repair & Shuffled Proof", 
           "Defender achieves 100% recovery across 20 held-out seeds (15.3 -> 43.1 Hz). The same repair on degree-preserving shuffled brains yields 0% pass, proving true topological dependency.", C_GREEN)

# Slide 8 Right Card: Image + Caption
img_stroke = os.path.join(ROOT, "results", "disease_like", "stroke_lesion_repair.png")
if os.path.exists(img_stroke):
    slide8.shapes.add_picture(img_stroke, Inches(6.85), Inches(2.05), width=Inches(5.45))

cap8 = slide8.shapes.add_textbox(Inches(6.85), Inches(6.35), Inches(5.45), Inches(0.55))
p = cap8.text_frame.paragraphs[0]
p.text = "Left: Hub vs Random damage curve. Right: 20-Seed evaluation showing complete recovery in real connectome vs complete failure in degree-preserving shuffled null."
p.font.size = Pt(9.5)
p.font.color.rgb = C_SUB

# ─────────────────────────────────────────────────────────────────────────────
# SLIDE 9: PARKINSON'S DOPAMINERGIC LOSS
# ─────────────────────────────────────────────────────────────────────────────
slide9 = add_base_slide(
    "CLINICAL EXTENSION ● PARKINSON'S DOPAMINERGIC LOSS",
    "Cluster-Specific Degeneration & Compensatory Limits",
    "Circuit-level modeling of dopaminergic loss (Feany & Bender Nature 2000; Narwal et al. 2024)"
)

box9_l = slide9.shapes.add_textbox(Inches(1.0), Inches(2.0), Inches(5.2), Inches(4.85))
tf9 = box9_l.text_frame
tf9.word_wrap = True

add_bullet(tf9, "1. Whole-Connectome DAN Mapping (353 Neurons)", 
           "Audited all dopaminergic-type clusters in FlyWire: PPL1 (16), PAM (307), PPM (16), and PAL (6). Driven at realistic biological Poisson frequencies (150 Hz).")

add_bullet(tf9, "2. Selective PPL1 Sensitivity (Narwal 2024)", 
           "Removing just 10% of PPL1 drops transmission by 27.8% (and 67.1% at 50%), confirming PPL1's acute physiological vulnerability reported in recent literature.")

add_bullet(tf9, "3. Active Bystander Control (0% Drop)", 
           "Ablating 353 non-dopaminergic active neurons causes 0.0% drop (67.5 Hz intact), proving observed deficits stem specifically from dopaminergic circuit failure.")

add_bullet(tf9, "4. Minimal Repair & Exact Tipping Point", 
           "At 20% loss (71 DANs dead), potentiating just 1 single synapse (3.0x) restores 100% transmission across 20 seeds. At 30% loss, sensitivity testing identifies 15 synapses as the exact tipping point of recovery.", C_GREEN)

# Slide 9 Right Card: Image + Caption
img_dan = os.path.join(ROOT, "results", "disease_like", "dan_v2.png")
if os.path.exists(img_dan):
    slide9.shapes.add_picture(img_dan, Inches(6.85), Inches(2.05), width=Inches(5.45))

cap9 = slide9.shapes.add_textbox(Inches(6.85), Inches(6.35), Inches(5.45), Inches(0.55))
p = cap9.text_frame.paragraphs[0]
p.text = "Left: Dose-response curves per cluster (PPL1 vs PAM vs Bystanders). Right: 20-Seed evaluation proving 100% recovery at 20% loss and topological failure on shuffled connectomes."
p.font.size = Pt(9.5)
p.font.color.rgb = C_SUB

# Save presentation
prs.save(PPT_PATH)
print(f"Successfully added Slide 8 and Slide 9 to {PPT_PATH}!")

