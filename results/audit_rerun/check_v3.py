import re
from pathlib import Path

s = Path("research/paper/build_clinical_ieee_v3.py").read_text(encoding="utf-8")
abs_m = re.search(r'"\*\*Abstract:\*\*(.*?)",\s*size=9', s, re.S)
abs_txt = re.sub(r'"\s*\n\s*"', "", abs_m.group(1)).strip()
words = abs_txt.split()
print("Abstract word count:", len(words))

body = s[: s.index("P.references([")]
refs = s[s.index("P.references([") :]
cited = sorted(set(int(x) for x in re.findall(r"\[(\d+)\]", body)))
n_refs = len(re.findall(r'^\s+"', refs, flags=re.M))
print("Cited:", cited, "Refs:", n_refs, "Orphan:", set(cited) - set(range(1, n_refs + 1)), "Uncited:", set(range(1, n_refs + 1)) - set(cited))

try:
    import fitz
    doc = fitz.open("research/paper/out/ConnectomeLab_Clinical_Disease_IEEE_Paper_v3.pdf")
    print("PDF page count:", len(doc))
except Exception as e:
    print("fitz err:", e)
