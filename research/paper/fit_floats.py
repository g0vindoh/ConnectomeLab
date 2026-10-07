"""Place the two-column floating figures so that no page ends early (Word moves a float whose anchor sits low on a
page to the next page, and the text after the anchor follows it, leaving a gap).

For each wide figure in order, ask Word (word_float_probe.ps1) where its anchor landed; while the paragraph before the
anchor ends on the previous page well above the bottom margin, move the anchor one body element later. The result is
saved in ieee_shifts.json and used by the builder.

Usage: python fit_floats.py build_ieee_full.py NeuroRedTeam_IEEE_FULL_AllResults
"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
builder, name = sys.argv[1], sys.argv[2]
FIGS = [("fig2_screen.png", "Fig. 2."), ("fig3_attack_repair.png", "Fig. 3."), ("fig4_h1_drivers.png", "Fig. 4."),
        ("fig6_across_flies.png", "Fig. 5."), ("fig5_scaling.png", "Fig. 6."), ("fig7_robustness.png", "Fig. 7."),
        ("fig8_dn_screen.png", "Fig. 8.")]
LAST_LINE_TOP = 685          # pt; text area ends at 720 pt (11 in page, 1 in bottom margin)


def probe(shifts):
    env = dict(os.environ, IEEE_SHIFTS=json.dumps(shifts))
    subprocess.run([sys.executable, builder], cwd=HERE, env=env, check=True, capture_output=True)
    out = subprocess.run(["powershell", "-NoProfile", "-File", os.path.join(HERE, "word_float_probe.ps1"),
                          os.path.join(HERE, "out", name + ".docx")], capture_output=True, text=True, check=True).stdout
    rows = {}
    for line in out.strip().splitlines():
        f = line.split("|"); kv = dict(x.split("=", 1) for x in f[1:6])
        rows[f[0]] = dict(anchor=int(kv["anchor_pg"]), prev_pg=int(kv["prev_pg"]), prev_y=float(kv["prev_y"].replace(",", "")))
    return rows


shifts = {f: 0 for f, _ in FIGS}
for fname, label in FIGS:
    for _ in range(15):
        r = probe(shifts)[label]
        gap = r["prev_pg"] == r["anchor"] - 1 and r["prev_y"] < LAST_LINE_TOP
        print(f"{label} shift={shifts[fname]} anchor_pg={r['anchor']} prev_pg={r['prev_pg']} prev_y={r['prev_y']:.0f}"
              f" {'GAP' if gap else 'ok'}", flush=True)
        if not gap: break
        shifts[fname] += 1
json.dump(shifts, open(os.path.join(HERE, "ieee_shifts.json"), "w"), indent=1)
subprocess.run([sys.executable, builder], cwd=HERE, check=True)
print("saved ieee_shifts.json", shifts)
