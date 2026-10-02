"""Published split-GAL4 driver lines for the predictions (weak-spot cell types, Table II; DN motor predictions, V3).

Source (CC-BY): Meissner et al. 2025, eLife 13:RP98405, Figure 1-source data 1 ("Cell type lines", 4,433 lines),
copied to results/predictions/source/. A line counts only if one of the type's names appears as an exact token in the
line's "Cell types" column. Names searched per type: its FlyWire name, and the aliases given by the official
annotations -- FlyWire hemibrain_type, MaleCNS type and hemibrainType for bodies with that flywireType. No name is
guessed. The quality code and the paper to cite are copied as given.

Output: research/results/predictions/driver_lines.json and driver_lines.md
"""
import json, os, re
import pandas as pd
from guard import start, finish, ROOT
out = start("predictions")
D = os.path.join(ROOT, "data")
lines = pd.read_excel(os.path.join(out, "source", "Meissner2025_eLife_fig1-data1_cell_type_lines.xlsx"))
lines["toks"] = lines["Cell types"].map(lambda s: {t.rstrip("?") for t in re.split(r"[\s,;/()\[\]+&]+", str(s)) if t})
fw = pd.read_csv(os.path.join(D, "female_flywire", "flywire_annotations.tsv"), sep="\t", usecols=["cell_type", "hemibrain_type"], low_memory=False)
mc = pd.read_feather(os.path.join(D, "male_malecns", "body-annotations-male-cns-v1.0-minconf-0.5.feather"), columns=["flywireType", "type", "hemibrainType"])
ok = lambda x: isinstance(x, str) and x and not x.startswith("(")


def aliases(name):
    names = set(name.split(","))
    for n in list(names):
        names |= {x for x in fw.loc[fw.cell_type == n, "hemibrain_type"].dropna().unique() if ok(x)}
        sub = mc[(mc.flywireType == n) | (mc.type == n)]
        names |= {x for c in ("type", "hemibrainType") for x in sub[c].dropna().unique() if ok(x)}
    return sorted(names)


def lookup(name):
    al = aliases(name); m = lines[lines.toks.map(lambda s: bool(s & set(al)))]
    return dict(names_searched=al, lines=[dict(line=r.Line, quality=str(r.Quality), cell_types=str(r["Cell types"]),
                                                cite=str(r["First author(s) & year"]), doi=str(r["DOI to cite"])) for _, r in m.iterrows()])


R = os.path.dirname(out)
weak = json.load(open(os.path.join(out, "predictions.json")))
dn = json.load(open(os.path.join(R, "dn_wiring", "dn_validation.json")))["V3"]
res = dict(source="Meissner et al. 2025, eLife 13:RP98405, Figure 1-source data 1",
           weak_spots=[dict(pathway=f"{p['input']} -> {p['output']}", cell_type=p["cell_type"], n_flies=p["n_flies"], move=p["move"], **lookup(p["cell_type"])) for p in weak],
           dn_predictions=[dict(dn=p["dn"], predicted=p["predicted"], **lookup(p["dn"])) for p in dn])
json.dump(res, open(os.path.join(out, "driver_lines.json"), "w"), indent=1)
md = ["# Published split-GAL4 lines for the predictions", "", f"Source: {res['source']}. Exact name matches only (names searched listed).", "",
      "## Weak-spot cell types (red team, >= 2 connectomes)", "", "| Pathway | Cell type | Flies | Names searched | Lines (quality) |", "|---|---|---|---|---|"]
for w in res["weak_spots"]:
    md.append(f"| {w['pathway']} | {w['cell_type']} | {w['n_flies']} | {', '.join(w['names_searched'])} | "
              + (", ".join(f"{l['line']} ({l['quality']})" for l in w["lines"]) or "none found") + " |")
md += ["", "## Descending-neuron motor predictions (V3) with a line", "", "| DN type | Predicted pool | Lines (quality) |", "|---|---|---|"]
for d in res["dn_predictions"]:
    if d["lines"]: md.append(f"| {d['dn']} | {d['predicted']} | " + ", ".join(f"{l['line']} ({l['quality']})" for l in d["lines"]) + " |")
open(os.path.join(out, "driver_lines.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
nw = sum(bool(w["lines"]) for w in res["weak_spots"]); nw3 = sum(bool(w["lines"]) for w in res["weak_spots"] if w["n_flies"] == 3)
nd = sum(bool(d["lines"]) for d in res["dn_predictions"])
print(f"weak-spot types with a line: {nw}/{len(weak)} (all-three-flies types: {nw3}/10); DN predictions with a line: {nd}/{len(dn)}", flush=True)
finish()
