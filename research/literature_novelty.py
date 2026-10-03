"""Literature novelty of the predictions (pre-registration log, 3 Oct 2026; descriptive only).
For every weak-spot cell type (results/predictions/predictions.json): Europe PMC hit count of
  (<name> OR <alias> ...) AND Drosophila
over its full-text index, with the query date. Aliases = the names searched in driver_lines.json (FlyWire, hemibrain,
MaleCNS). A low count says the type is rarely named in the literature; it is not evidence about its function.
Output: research/results/predictions/literature_novelty.json
"""
import json, os, time, datetime, urllib.request, urllib.parse
from guard import start, finish
out = start("predictions")
DL = json.load(open(os.path.join(out, "driver_lines.json")))
URL = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?format=json&pageSize=1&resultType=idlist&query="


def hits(q):
    for _ in range(3):
        try: return json.load(urllib.request.urlopen(URL + urllib.parse.quote(q), timeout=30))["hitCount"]
        except Exception: time.sleep(2)
    return None


rows, seen = [], set()
for w in DL["weak_spots"]:
    if w["cell_type"] in seen: continue
    seen.add(w["cell_type"]); q = "(" + " OR ".join(f'"{n}"' for n in w["names_searched"]) + ") AND Drosophila"
    rows.append(dict(cell_type=w["cell_type"], n_flies=w["n_flies"], query=q, hits=hits(q), has_line=bool(w["lines"]))); time.sleep(0.2)
ok = [r for r in rows if r["hits"] is not None]
rep = dict(date=datetime.date.today().isoformat(), source="Europe PMC REST search (full text + abstracts)", types=len(rows),
           zero_hits=sum(r["hits"] == 0 for r in ok), at_most_2=sum(r["hits"] <= 2 for r in ok), failed_queries=len(rows) - len(ok), rows=rows)
json.dump(rep, open(os.path.join(out, "literature_novelty.json"), "w"), indent=1)
print(f"{rep['types']} weak-spot types: {rep['zero_hits']} never named with 'Drosophila' in Europe PMC, {rep['at_most_2']} in <= 2 papers "
      f"(failed queries {rep['failed_queries']}; {rep['date']})")
for r in sorted(ok, key=lambda r: -r["hits"])[:6]: print(f"  {r['cell_type']}: {r['hits']}")
finish()
