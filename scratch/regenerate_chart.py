import os
import sys
import csv
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "validation"))
from shuffle_test import generate_validation_chart

runs_path = os.path.join(ROOT, "results", "validation", "shuffle_runs.csv")
summary_path = os.path.join(ROOT, "results", "validation", "shuffle_summary.csv")
out_plot = os.path.join(ROOT, "results", "validation", "shuffle_distribution.png")

with open(runs_path, "r") as f:
    results = list(csv.DictReader(f))

for r in results:
    r["mn9_100hz_hz"] = float(r["mn9_100hz_hz"])
    r["mn9_activated"] = r["mn9_activated"] == "True" or r["mn9_activated"] is True
    r["eat_on_hz"] = float(r["eat_on_hz"])
    r["escape_on_hz"] = float(r["escape_on_hz"])
    r["refuse_bitter_on_hz"] = float(r["refuse_bitter_on_hz"])

with open(summary_path, "r") as f:
    summary = list(csv.DictReader(f))

for s in summary:
    s["mn9_mean_rate_hz"] = float(s["mn9_mean_rate_hz"])
    s["eat_mean_on_hz"] = float(s["eat_mean_on_hz"])
    s["escape_mean_on_hz"] = float(s["escape_mean_on_hz"])
    s["refuse_bitter_mean_on_hz"] = float(s["refuse_bitter_mean_on_hz"])
    s["mn9_activation_fraction"] = float(s["mn9_activation_fraction"])

real_mn9 = summary[0]["mn9_mean_rate_hz"]
real_frag = {
    "eat": {"healthy_on": summary[0]["eat_mean_on_hz"]},
    "escape": {"healthy_on": summary[0]["escape_mean_on_hz"]},
    "refuse_bitter": {"healthy_on": summary[0]["refuse_bitter_mean_on_hz"]}
}

generate_validation_chart(real_mn9, real_frag, results, summary, out_plot)
print(f"Successfully regenerated {out_plot} with updated Panel D text!")
