"""
defender_pp.py — Unified Defender++ Solver (Tier 1 Stroke + Tier 2 DAN Router)
================================================================================
ONE solver with two explicit edit-cap budgets:
  - Tier 1 (stroke): <= 12 neurons / <= 12 synapses via Defender.greedy().
  - Tier 2 (dopamine loss): <= 3 population-level knobs
      (1) cluster_gain  : gain multiplier on surviving DANs / damaged cluster
      (2) target_bias   : resting depolarization (+mV) on top-50 targets
      (3) surv_inject   : spike drive (Hz) onto surviving cluster neurons

All tuning is strictly restricted to Set A (seeds 200-209) with hard rejection
of any candidate exceeding 1.30 * H_A. Never reads Set B or Arm R during tuning.
"""

from __future__ import annotations

import numpy as np

from agents import Defender, Log


FEEDBACK_GAIN_STEPS = [1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0, 4.0]


class DefenderPP:
    """Unified Defender++ solver with Tier 1 (stroke) and Tier 2 (DAN) budgets."""

    TIER_1_MAX_NEURONS = 12
    TIER_1_MAX_SYNAPSES = 12
    TIER_2_MAX_KNOBS = 3
    CAP_MULT = 1.30
    PASS_MULT = 0.80

    def __init__(self, brain, all_dan=None, clusters=None, top50=None):
        self.b = brain
        self.all_dan = [int(x) for x in (all_dan or [])]
        self.clusters = {k: [int(x) for x in v] for k, v in (clusters or {}).items()}
        self.top50 = [int(x) for x in (top50 or [])]
        self.tuned_params = {}

    # ------------------------------------------------------------------ Tier 1
    def solve_stroke(self, behaviour, attack, log=None):
        """Tier 1 solver (<=12 neurons / <=12 synapses) delegating to Defender.greedy()."""
        log = log or Log(quiet=True)
        d = Defender(behaviour, attack, log, budget=self.TIER_1_MAX_NEURONS)
        res = d.greedy(name="defender_pp_tier1")
        if res is not None:
            res["tier"] = "Tier 1 (<=12 edits)"
        return res

    # ------------------------------------------------------------------ Tier 2 helpers
    @staticmethod
    def lost_weight_fraction(W, group_ids, lesion_set):
        """Compute lost outgoing-weight fraction f and analytic compensation g = 1/(1-f)."""
        grp = [int(x) for x in group_ids]
        surv = [i for i in grp if i not in lesion_set]
        out_all = float(np.sum(np.abs(W[grp, :].data))) if grp else 0.0
        out_surv = float(np.sum(np.abs(W[surv, :].data))) if surv else 0.0
        if out_all <= 0.0 or out_surv <= 0.0:
            return 1.0, 1.0, surv
        f = 1.0 - (out_surv / out_all)
        g = 1.0 / max(1.0 - f, 1e-6)
        return float(f), float(g), surv

    def inspect_dan_damage(self, W, lesion):
        """Compute global f_all and per-cluster f_c to classify diffuse vs PPL1-concentrated."""
        lesion_set = {int(x) for x in lesion}
        f_all, g_star, surv_all = self.lost_weight_fraction(W, self.all_dan, lesion_set)
        cluster_stats = {}
        for cname, cids in self.clusters.items():
            fc, gc, surv_c = self.lost_weight_fraction(W, cids, lesion_set)
            cluster_stats[cname] = {"f": fc, "g": gc, "surv": surv_c}

        f_ppl1 = cluster_stats.get("PPL1", {}).get("f", 0.0)
        is_ppl1_concentrated = (f_ppl1 >= 0.20) and (f_all < 0.20)
        regime = "ppl1_concentrated" if is_ppl1_concentrated else "diffuse_dan"
        return {
            "regime": regime,
            "f_all": f_all,
            "g_star": g_star,
            "surv_all": surv_all,
            "clusters": cluster_stats,
        }

    def build_intervention(self, W, lesion, cluster_gain=1.0, target_bias=0.0,
                           surv_inject=0.0, per_cluster_gains=None, target_subset=None):
        """Translate <=3 population-level knobs into Brain.run kwargs + knob_count."""
        lesion_set = {int(x) for x in lesion}
        iv = {}
        knobs_used = 0

        if per_cluster_gains:
            weaken = {}
            for cname, g_val in per_cluster_gains.items():
                if abs(g_val - 1.0) > 1e-6:
                    for i in self.clusters.get(cname, []):
                        if i not in lesion_set:
                            weaken[int(i)] = float(g_val)
            if weaken:
                iv["weaken"] = weaken
                knobs_used += 1
        elif abs(cluster_gain - 1.0) > 1e-6:
            weaken = {int(i): float(cluster_gain) for i in self.all_dan if i not in lesion_set}
            if weaken:
                iv["weaken"] = weaken
                knobs_used += 1

        if abs(target_bias) > 1e-6:
            t_list = target_subset if target_subset is not None else self.top50
            iv["bias"] = {int(t): float(target_bias) for t in t_list}
            knobs_used += 1

        if surv_inject > 0.0:
            # Drive surviving neurons of the concentrated cluster (PPL1 if damaged, else all surv DANs)
            ppl1_ids = self.clusters.get("PPL1", [])
            surv_ppl1 = [i for i in ppl1_ids if i not in lesion_set]
            drive_ids = surv_ppl1 if (ppl1_ids and len(surv_ppl1) < len(ppl1_ids)) else [
                i for i in self.all_dan if i not in lesion_set
            ]
            if drive_ids:
                iv["inject"] = {int(i): float(surv_inject) for i in drive_ids}
                knobs_used += 1

        assert knobs_used <= self.TIER_2_MAX_KNOBS, f"Exceeded Tier 2 knob cap: {knobs_used}"
        return iv, knobs_used

    def eval_target_hz(self, lesion, iv, seed, stim=None, targets=None):
        """Run one 300 ms trial and return mean firing rate across target list."""
        stim = stim if stim is not None else self.all_dan
        t_list = targets if targets is not None else self.top50
        r = self.b.run(stimulate=stim, lesion=list(lesion), record=t_list, seed=int(seed), **iv)
        return float(np.mean([r["rates"].get(t, 0.0) for t in t_list])), r

    # ------------------------------------------------------------------ Set A Tuning
    def tune_on_set_a(self, damage_name, lesion, set_a_seeds, H_A, targets=None):
        """
        Tune <=3-knob router configuration on Set A (200-209) ONLY.
        - Diffuse DAN loss: PRIMARY action is oracle-free feedback_gain (verified <=1.30*H_A).
        - PPL1-concentrated: cluster_g_c, falling back to Surv-inject 150 Hz / Target-bias +6 mV.
        Rejects any setting where any Set A seed exceeds 1.30 * H_A.
        """
        W = self.b.W
        t_list = targets if targets is not None else self.top50
        info = self.inspect_dan_damage(W, lesion)
        cap_hi = self.CAP_MULT * H_A
        records = []
        valid = []

        if info["regime"] == "diffuse_dan":
            # Primary: oracle-free feedback_gain (1 knob, verified on Set A)
            fb_rates = []
            for s in set_a_seeds:
                _, fb_hz, _, _ = self.feedback_gain(lesion, s, H_A, targets=t_list)
                fb_rates.append(fb_hz)
            fb_over = sum(1 for r in fb_rates if r > cap_hi)
            fb_mean, fb_sd = float(np.mean(fb_rates)), float(np.std(fb_rates))
            records.append({
                "damage": damage_name, "regime": info["regime"], "candidate": "feedback_gain",
                "knob_count": 1, "mean_hz": fb_mean, "sd_hz": fb_sd, "H_A": H_A,
                "overshoots_setA": fb_over, "rejected_cap": fb_over > 0,
                "abs_err": abs(fb_mean - H_A),
            })
            if fb_over == 0:
                self.tuned_params[damage_name] = {
                    "regime": info["regime"],
                    "label": "feedback_gain",
                    "spec": {"mode": "feedback_gain"},
                    "knob_count": 1,
                }
                return self.tuned_params[damage_name], records

            # Fallback if feedback_gain ever overshoots Set A
            candidates = []
            for m in (1.0, 0.75, 0.5):
                g_val = 1.0 + m * (info["g_star"] - 1.0)
                iv, k_cnt = self.build_intervention(W, lesion, cluster_gain=g_val, target_subset=t_list)
                candidates.append((f"global_g(m={m})", {"mode": "global", "m": m}, iv, k_cnt))
        else:
            candidates = []
            gc_ppl1 = info["clusters"]["PPL1"]["g"]
            for label, spec, kw in [
                ("cluster_gc", {"mode": "cluster_gc", "bias": 0.0, "inject": 0.0}, dict(per_cluster_gains={"PPL1": gc_ppl1})),
                ("cluster_gc+inject150", {"mode": "cluster_gc+inject", "bias": 0.0, "inject": 150.0}, dict(per_cluster_gains={"PPL1": gc_ppl1}, surv_inject=150.0)),
                ("cluster_gc+bias6", {"mode": "cluster_gc+bias", "bias": 6.0, "inject": 0.0}, dict(per_cluster_gains={"PPL1": gc_ppl1}, target_bias=6.0)),
                ("cluster_gc+bias6+inject150", {"mode": "cluster_gc+bias+inject", "bias": 6.0, "inject": 150.0}, dict(per_cluster_gains={"PPL1": gc_ppl1}, target_bias=6.0, surv_inject=150.0)),
                ("bias6+inject150", {"mode": "bias+inject", "bias": 6.0, "inject": 150.0}, dict(target_bias=6.0, surv_inject=150.0)),
                ("inject150", {"mode": "inject", "bias": 0.0, "inject": 150.0}, dict(surv_inject=150.0)),
                ("bias6", {"mode": "bias", "bias": 6.0, "inject": 0.0}, dict(target_bias=6.0)),
            ]:
                iv, k_cnt = self.build_intervention(W, lesion, target_subset=t_list, **kw)
                candidates.append((label, spec, iv, k_cnt))

        for label, spec, iv, k_cnt in candidates:
            rates = [self.eval_target_hz(lesion, iv, s, targets=t_list)[0] for s in set_a_seeds]
            overshoots = sum(1 for r in rates if r > cap_hi)
            mean_hz = float(np.mean(rates))
            sd_hz = float(np.std(rates))
            err = abs(mean_hz - H_A)
            records.append({
                "damage": damage_name, "regime": info["regime"], "candidate": label,
                "knob_count": k_cnt, "mean_hz": mean_hz, "sd_hz": sd_hz, "H_A": H_A,
                "overshoots_setA": overshoots, "rejected_cap": overshoots > 0, "abs_err": err,
            })
            if overshoots == 0:
                valid.append((err, k_cnt, label, spec, k_cnt))

        if valid:
            valid.sort(key=lambda x: (round(x[0], 4), x[1]))
            _, _, best_label, best_spec, best_k = valid[0]
        else:
            best_label, best_spec, best_k = "none_safe", {"mode": "none"}, 0

        self.tuned_params[damage_name] = {
            "regime": info["regime"],
            "label": best_label,
            "spec": best_spec,
            "knob_count": best_k,
        }
        return self.tuned_params[damage_name], records

    def route_for_lesion(self, damage_name, lesion, targets=None, seed=None, H_ref=None):
        """Build the Tier 2 router intervention for an evaluation lesion using Set A tuned spec."""
        W = self.b.W
        t_list = targets if targets is not None else self.top50
        info = self.inspect_dan_damage(W, lesion)
        cfg = self.tuned_params[damage_name]
        spec = cfg["spec"]
        mode = spec.get("mode", "none")

        if mode == "none":
            return {}, 0
        if mode == "feedback_gain":
            fb_g, _, _, k_cnt = self.feedback_gain(lesion, seed, H_ref, targets=t_list)
            return self.build_intervention(W, lesion, cluster_gain=fb_g, target_subset=t_list)
        if mode == "global":
            g_val = 1.0 + spec["m"] * (info["g_star"] - 1.0)
            return self.build_intervention(W, lesion, cluster_gain=g_val, target_subset=t_list)

        gc_ppl1 = info["clusters"]["PPL1"]["g"] if "cluster_gc" in mode else 1.0
        per_c = {"PPL1": gc_ppl1} if "cluster_gc" in mode else None
        return self.build_intervention(
            W,
            lesion,
            per_cluster_gains=per_c,
            target_bias=spec.get("bias", 0.0),
            surv_inject=spec.get("inject", 0.0),
            target_subset=t_list,
        )

    # ------------------------------------------------------------------ Feedback gain (rate-only)
    def feedback_gain(self, lesion, seed, H_ref, steps=FEEDBACK_GAIN_STEPS, targets=None):
        """
        Raise g in steps using ONLY measured target readout firing rate (never f or f_c)
        until 0.80 * H_ref <= hz <= 1.30 * H_ref. Stops before exceeding 1.30 * H_ref.
        """
        lo, hi = self.PASS_MULT * H_ref, self.CAP_MULT * H_ref
        t_list = targets if targets is not None else self.top50
        lesion_set = {int(x) for x in lesion}
        last_safe_g, last_safe_hz, last_r = 1.0, None, None

        for g in steps:
            iv = {"weaken": {int(i): float(g) for i in self.all_dan if i not in lesion_set}} if g != 1.0 else {}
            hz, r = self.eval_target_hz(lesion, iv, seed, targets=t_list)
            if hz > hi:
                if last_safe_hz is None:
                    return float(g), hz, r, 1
                return float(last_safe_g), last_safe_hz, last_r, 1
            last_safe_g, last_safe_hz, last_r = float(g), hz, r
            if hz >= lo:
                return float(g), hz, r, 1

        return float(last_safe_g), last_safe_hz, last_r, 1
