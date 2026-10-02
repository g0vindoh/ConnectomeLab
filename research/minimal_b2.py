"""B2: is the red team's attack minimal? For ONE screen fly-run whose red-team attack has 2 or 3 neurons
(pre-registration log, 3 Oct 2026): try every single neuron and, for size-3 attacks, every same-move pair from the red
team's own candidate pools (top 20 of Attacker.drivers() to lesion, top 20 of Attacker.inhibitors() to inject at 150 Hz),
with the red team's acceptance rule (seeds 1-3, then 1-8). Stops at the first (smallest) success; a smaller attack
found is graded on seeds 11-25. Unchanged simulator and agents.

Output: research/results/minimal/<name>_block.json
Usage:  python research/minimal_b2.py s_02_FlyWire block
"""
import json, os, sys, time
from itertools import combinations
from guard import start, finish
out = start("minimal")
import instances
from behaviours import Behaviour, RULES
from agents import Attacker, Log, CHECK_SEEDS, ROBUST_SEEDS

NAME = sys.argv[1]; FLY = NAME.split("_")[2]; FRESH = tuple(range(11, 26)); HZ = RULES["moves"]["inject"]["max_hz"]
base = json.load(open(os.path.join(os.path.dirname(out), "instances", f"{NAME}_block.json")))
S0 = base["attack"]["size"]; assert S0 in (2, 3), f"{NAME}: attack size {S0} is outside B2's scope"
brain = instances.screen_brain(FLY); instances.register_screen(brain, FLY); b = Behaviour(brain, NAME)
A = Attacker(b, Log(quiet=True), "block")
drv = [int(i) for i in A.drivers()[:20]]; inh = [int(i) for i in A.inhibitors()[:20]]
atk = base["attack"]["intervention"]
atk_neurons = {int(i) for v in atk.values() for i in (v if isinstance(v, list) else v.keys())}
sims = 0


def blocks(iv, seeds):
    global sims
    sims += len(seeds)
    return all(b.measure(True, seed=s, **iv)[0] <= b.off_thr for s in seeds)


def accept(iv):
    return blocks(iv, CHECK_SEEDS) and blocks(iv, tuple(s for s in ROBUST_SEEDS if s not in CHECK_SEEDS))


make = {"lesion": lambda S: {"lesion": list(S)}, "inject": lambda S: {"inject": {i: HZ for i in S}}}
cands = [("lesion", (i,)) for i in drv] + [("inject", (i,)) for i in inh]
if S0 == 3: cands += [("lesion", p) for p in combinations(drv, 2)] + [("inject", p) for p in combinations(inh, 2)]
t0 = time.time(); row = dict(instance=NAME, red_team_size=S0, red_team_strategy=base["attack"]["strategy"],
                             attack_in_pools=bool(atk_neurons <= set(drv) | set(inh)), pool_sizes=[len(drv), len(inh)],
                             candidates=len(cands), tested=0, smaller=None)
for move, S in cands:
    row["tested"] += 1; iv = make[move](S)
    if accept(iv):
        r = [b.measure(True, seed=s, **iv)[0] for s in FRESH]; n = sum(x <= b.off_thr for x in r)
        row["smaller"] = dict(move=move, neurons=list(S), size=len(S), seeds_ok=int(n),
                              grade="SOLID" if n == 15 else "MARGINAL" if n >= 12 else "FAIL", fresh_hz=r)
        break
row["simulations"] = sims; row["seconds"] = round(time.time() - t0)
json.dump(row, open(os.path.join(out, f"{NAME}_block.json"), "w"), indent=1)
sm = row["smaller"]
print(f"{NAME} block: red team {S0} | {row['tested']}/{len(cands)} tested | "
      + (f"SMALLER {sm['size']} ({sm['move']}, {sm['grade']})" if sm else "no smaller attack in the pools")
      + f" | in pools {row['attack_in_pools']} | {sims} sims {row['seconds']}s", flush=True)
finish()
