"""Build the FULL IEEE-format research paper (all pre-registered results, positive and negative).

Output: research/paper/out/NeuroRedTeam_IEEE_FULL_AllResults.docx
Every number is taken from research/results/ (see the comment next to each paragraph); re-derived by research/audit.py.
"""
import os
from ieee_common import Paper, C

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)

P = Paper(os.path.join(HERE, "ieee_figs"),
          banner="NeuroRedTeam research paper — FULL VERSION (all results) — Draft v2, 8 Oct 2026 — for team and mentor review",
          banner_rgb=(0x1F, 0x3A, 0x68))
P.page_numbers()

# Float anchors: how many body elements to move each wide figure's anchor later, so no page ends with a gap
# (found by research/paper/fit_floats.py with Word's own layout; saved in ieee_shifts.json).
import json
_SF = os.path.join(HERE, "ieee_shifts.json")
SHIFTS = json.loads(os.environ["IEEE_SHIFTS"]) if os.environ.get("IEEE_SHIFTS") else (
    json.load(open(_SF)) if os.path.exists(_SF) else {})


def WF(fname, label, caption, **kw):
    P.wide_fig(fname, label, caption, shift=SHIFTS.get(fname, 0), **kw)

# ---------------------------------------------------------------- title + authors
P.title_block(
    "Red-Teaming Whole-Brain Connectome Models: Small, Conserved Weak Spots and Costly Repairs Across Three "
    "Drosophila Connectomes",
    [("Govind Praveen", "USN 1RV25CS059", "Dept. of Computer Science and Engineering"),
     ("Bharath B L", "USN 1RV25CS039", "Dept. of Computer Science and Engineering"),
     ("Dhanush A", "USN 1RZ25CS056", "Dept. of Computer Science and Engineering"),
     ("Shreenidhi Chalmi", "USN 1RV25CY055", "Dept. of CSE (Cyber Security)"),
     ("Prof. Deepika Dash", "Faculty Mentor", "Dept. of Computer Science and Engineering")])
P.two_columns()

# ---------------------------------------------------------------- abstract
P.p("*Abstract*—Whole-brain connectomes make it possible to simulate the entire brain of an animal, but it is "
    "not known how fragile the behaviours of such models are, or whether that fragility is shared between animals. We "
    "adapt red teaming, the adversarial testing used in AI safety, to connectome models: an automated attacker searches "
    "for the smallest set of neurons whose perturbation blocks a sensorimotor pathway, a defender searches for the "
    "smallest repair, and every result is re-tested on 15 random seeds not used in the search. In a pre-registered screen "
    "of 128 pathways that work reliably in at least two of three *Drosophila* connectomes (FlyWire, BANC, MaleCNS), most "
    "pathways were blocked by perturbing a median of three to five neurons, and repairs were larger than attacks in 45 "
    "of 56 runs (p = 3 × 10^{−6}). The number of strong drivers of a pathway's output predicted attack cost in "
    "every connectome (pooled ρ = 0.78), whereas a graph-cut measure did not (ρ = 0.23). Cell types used to "
    "break a pathway overlapped across animals far above chance (Jaccard 0.25 vs 0.009), yet attacks copied neuron-for-"
    "neuron between animals worked in only 31% of cases. Break rates depended on the global weight scale used to align "
    "synapse counts between datasets (BANC: 80% at ×1.0, 48% at ×1.815). Results held on the whole brain, "
    "against random attacks and under parameter changes. A wiring-based analysis of descending neurons did not recover "
    "published optogenetic phenotypes above chance, but showed that male and female nerve cords route the same "
    "descending neurons to the same motor pools (ρ = 0.55 vs 0.01). We release 44 conserved weak-spot cell types "
    "and 113 descending-neuron motor predictions as testable hypotheses. The main findings replicated on the mirror half of each brain, and the model's escape circuit reproduced published experiments.", size=9, bold=True, indent=False, after=4)
P.p("*Index Terms*—connectome, *Drosophila*, red teaming, spiking neural network, robustness, adversarial "
    "testing, pre-registration, descending neurons.", size=9, bold=True, indent=False, after=6)

# ---------------------------------------------------------------- I. Introduction
P.h1("I. Introduction")
P.p("Complete synapse-level wiring diagrams now exist for whole animal brains. The FlyWire consortium reconstructed all "
    "of the roughly 139,000 neurons in the brain of an adult female *Drosophila melanogaster* [1], annotated them into "
    "cell types [2] and described the network's statistics [3]; a second female brain-and-nerve-cord connectome (BANC) "
    "[4] and a complete male central nervous system (MaleCNS) [5] followed. Shiu *et al.* [6] showed that a leaky "
    "integrate-and-fire network built directly from the FlyWire wiring, with no fitted parameters, predicts neurons "
    "that drive sensorimotor behaviours such as feeding and grooming, several of which were confirmed experimentally. "
    "Connectome-constrained models are therefore becoming predictive tools in their own right [7].")
P.p("A wiring diagram invites a question that goes beyond what a circuit does: how it can *fail*. Which neurons does a "
    "behaviour truly depend on? How few perturbations disable it, and what does it take to restore it? Is this "
    "fragility a property of one animal or of the species' wiring plan? Answering these questions by hand is "
    "impractical: the number of neuron combinations grows combinatorially, and intuitive choices—the most "
    "connected or most active neurons—are not necessarily the ones that matter.")
P.p("In AI safety and computer security such questions are answered by *red teaming*: an adversary systematically "
    "searches for the smallest input or change that makes a system fail, and a defender searches for fixes [8]. We bring "
    "this approach to whole-brain connectome models and apply it to three connectomes. Our contributions are:")
P.bullet("an automated red-team/blue-team framework for connectome models in which every attack and repair is "
         "re-tested on held-out random seeds, with all hypotheses, inclusion rules and analyses pre-registered (Fig. 1);", "1)")
P.bullet("a systematic screen of 128 sensory-to-descending pathways across FlyWire, BANC and MaleCNS, testing five "
         "pre-registered hypotheses about cost, redundancy, location and conservation of weak spots, with every outcome "
         "reported, including those that were not confirmed;", "2)")
P.bullet("evidence that a common step in cross-dataset comparison—rescaling all synapse counts by one global "
         "factor—can change which pathways appear breakable;", "3)")
P.bullet("a wiring-based analysis of every descending-neuron type in a male and a female nerve cord, compared against "
         "published optogenetic phenotypes; and", "4)")
P.bullet("open code, pre-registration, result files, 44 conserved weak-spot cell types and 113 descending-neuron "
         "motor predictions.", "5)")

# ---------------------------------------------------------------- II. Related work
P.h1("II. Related Work")
P.p("*Connectomes and cell typing.* FlyWire [1], [2], BANC [4] and MaleCNS [5] provide complete or near-complete "
    "wiring diagrams with cell types matched across datasets, which makes it possible to compare the same circuit in "
    "different animals and sexes. Network-level analyses of these graphs [3] describe their structure but not their "
    "dynamics.")
P.p("*Connectome-based models.* Shiu *et al.* [6] simulated the entire FlyWire brain as a leaky integrate-and-fire "
    "network; Lappalainen *et al.* [7] showed that connectome-constrained networks predict neural activity across the "
    "visual system. We use the model of [6] unchanged.")
P.p("*Perturbation and control analysis.* Lesion studies, and network-control analyses on connectomes such as that of "
    "*C. elegans* [9], ask which nodes a function depends on. Our approach differs in three ways: the search is "
    "performed by agents on a dynamical model rather than on graph statistics alone; repair is searched for as well as "
    "attack; and every result is verified on held-out seeds.")
P.p("*Descending control of behaviour.* Descending neurons (DNs) connect the brain to the nerve cord [10]. "
    "Optogenetic activation screens have mapped DN types to behaviours [11], [12], and individual DNs for escape [13], "
    "[14], backward walking [15], forward walking [16] and grooming [17] are well characterised. These studies supply "
    "the ground truth for our DN analysis.")
P.p("*Embodied simulation and red teaming.* NeuroMechFly [18], [19], built on MuJoCo [20], lets a model's decisions "
    "drive a physics-simulated body; we used it for an interactive demonstration that is not analysed here. "
    "Systematic adversarial testing is standard for AI models [8]; to our knowledge it has not previously been applied, "
    "in automated form with repair and held-out verification, to a whole-brain connectome model.")

P.fig("fig1_framework.png", "Fig. 1.",
      "Red-team/blue-team framework. A connectome is simulated as a leaky integrate-and-fire network. A pathway passes "
      "if its descending-neuron output fires above threshold when the input is driven. The red team searches for the "
      "smallest attack that blocks the output, the blue team for the smallest repair, and an independent referee "
      "re-tests both on 15 seeds unseen during the search.")

# ---------------------------------------------------------------- III. Methods
P.h1("III. Methods")
P.h2("A. Connectomes")
P.p("We used FlyWire v783 (female brain; 138,639 neurons) [1], [2], BANC v888 (female brain and ventral nerve cord; "
    "all non-glial bodies) [4] and MaleCNS v1.0 (male brain and nerve cord; 165,733 bodies with status *Traced* or "
    "*Anchor*) [5]. A connection's weight is its synapse count; neurons whose predicted transmitter is GABA or glutamate "
    "are inhibitory and all others excitatory. Cell types were matched across datasets by their FlyWire name.")
P.h2("B. Spiking model")
P.p("We used the leaky integrate-and-fire model of [6] unchanged: resting and reset potential −52 mV, threshold "
    "−45 mV, membrane time constant 20 ms, synaptic time constant 5 ms, refractory period 2.2 ms, synaptic delay "
    "1.8 ms, 0.275 mV per synapse, time step 0.1 ms and 300 ms per simulation. Stimulated neurons receive 150 Hz Poisson "
    "input. Each simulation uses a fixed seed and is exactly reproducible. For speed, simulations run on the sub-network "
    "reachable from the stimulated neurons within three synaptic steps over connections of at least five synapses; this "
    "approximation was tested against the whole brain (Section III-I).")
P.h2("C. Cross-dataset weight scale")
P.p("Synapse counts differ systematically between reconstructions. Over matched cell types, FlyWire neurons receive a "
    "median 1.815× the input synapses of their BANC counterparts (3,448 types) and 0.556× those of their "
    "MaleCNS counterparts (4,891 types). The pre-registered primary analysis multiplied all BANC weights by 1.815 and all "
    "MaleCNS weights by 0.556; raw counts (×1) were a pre-registered secondary analysis, and a sweep over scales "
    "tested the effect directly.")
P.h2("D. Pre-registration and safeguards")
P.p("Hypotheses, inclusion rules, thresholds and analyses were written in a pre-registration file and committed to "
    "version control before each confirmatory run; every later change is dated with its reason. The attacker, defender, "
    "behaviour and simulator code was frozen for the whole study (fingerprint 878888a2), and a guard script checked 132 "
    "protected files before and after every run. Whenever new tooling reused this machinery, finished jobs were re-run "
    "through it and byte-identical results were required.")
P.h2("E. Systematic pathway screen")
P.p("Candidate inputs were all sensory and visual-projection cell types present in all three datasets with 10–300 "
    "neurons on the left side (96 types). In stage A the left-side neurons of each type were driven and the "
    "descending neuron with the highest rate recorded; every input–output pair reaching ≥ 40 Hz in any dataset "
    "became a candidate (164). In stage B each candidate was tested in all three datasets on seeds 1–8: mean output "
    "≥ 40 Hz with the input and ≤ 10 Hz without. A pathway was *included* if it passed on 8/8 seeds in at least "
    "two datasets. Because included pathways converge on few outputs, one pathway per output group (output type and "
    "side) was drawn at random before any attack and attacked in every dataset where it passed (a *fly-run*).")
P.h2("F. Red team")
P.p("The attacker's goal is to block the pathway (output ≤ 10 Hz with the input present) without touching the "
    "output or motor neurons. Three strategies were run and the smallest successful attack kept: *greedy lesion* "
    "(silence the output's active excitatory inputs, strongest first, up to 10 neurons, then prune), *inject "
    "inhibitors* (drive the output's inhibitory inputs at 150 Hz, up to 20 neurons) and *weaken* (scale down the "
    "strongest drivers' synapses, factor ≥ 0.5). Each strategy has 40 simulations; candidates are screened on seeds "
    "1–3 and accepted only if they hold on seeds 1–8. “No attack found” means none within these limits.")
P.h2("G. Blue team")
P.p("After an attack, the defender searches for the smallest repair that restores the output to 80–130% of its "
    "healthy rate on every acceptance seed without undoing the attack: raising the resting potential of surviving "
    "drivers (≤ 6 mV, ≤ 12 neurons), strengthening surviving synapses (≤ 3×, ≤ 12 synapses) "
    "or cutting hijacked inputs. Repairs that make the output fire without the input are flagged.")
P.h2("H. Verification and hypotheses")
P.p("Every attack and repair was re-tested on seeds 11–25 and graded SOLID (15/15 seeds), MARGINAL (12–14) or "
    "FAIL (< 12); all grades are reported. Pre-registered hypotheses: **H1** (redundancy predicts cost): R1 = number of "
    "active neurons with ≥ 10 excitatory synapses onto the output, R2 = minimum vertex cut between input and output; "
    "confirmed if the Spearman ρ of both with attack cost is ≥ 0.6 with p < 0.05 (mean of per-dataset ρ, "
    "10,000 within-dataset permutations; runs with no attack ranked above all found costs). **H2** (attacks depend on "
    "the output's direct inputs): with all direct inputs forbidden, the attack costs ≥ 2× or is not found in "
    "≥ 75% of runs. **H3** (repair costs more than attack): repair larger in ≥ 75% of runs, one-sided sign "
    "test p < 0.05. **H4** (optional) was not run. **H5** (weak spots are conserved): *overlap*—mean Jaccard index "
    "of the attack cell types between datasets for the same pathway, against types drawn at random from within two "
    "steps upstream of the output (10,000 draws); *transfer*—each attack mapped by cell type onto the other "
    "datasets breaks the pathway in ≥ 75% of cases.")
P.h2("I. Scaling sweep and robustness controls")
P.p("The attack set was re-run with BANC at ×1.0 and ×1.4 and MaleCNS at ×1.0, re-checking inclusion "
    "at each scale (pre-registered test: Fisher's exact test, BANC ×1.0 vs FlyWire). Control **A** re-tested every "
    "attack and repair on the whole brain (all reachable neurons, any synapse count; holds if ≥ 90% agree). Control "
    "**B** re-ran the attack search on 16 random fly-runs under four parameter variants (weight ×0.85, "
    "×1.15; threshold −46, −44 mV; holds if ρ ≥ 0.7 between baseline and variant cost). "
    "Control **C** drew 20 random interventions of the same size and type from the output's direct partners per attack "
    "(holds if the median share that breaks the pathway is ≤ 10%).")
P.h2("J. Descending-neuron motor wiring")
P.p("For MaleCNS and BANC, motor neurons were grouped into eight pools: front, middle and hind leg, wing, neck, "
    "abdomen, haltere and proboscis. Published activation phenotypes for 20 DN types were copied verbatim from the full "
    "texts of [11], [12], [17] and frozen before analysis. The pre-registered plan was to simulate activation of every "
    "DN type; the pre-registered pipeline checks failed (Section IV-I), so, in an amendment filed before any wiring "
    "number was computed, influence was computed from the wiring: A_{ij} = signed synapses from *i* to *j* / all "
    "synapses onto *j*; a DN type's influence is *E* = *a* + *aA*, where *a* sums the rows of *A* over its neurons; a "
    "pool's score is the mean of *E* over its motor neurons. **V1**: share of influence in the expected pools vs 10,000 "
    "label shuffles. **V2**: Spearman ρ between the male and female profiles of the same type vs random "
    "re-pairing. **V3**: types without a published phenotype with ≥ 60% of influence in one pool in both animals "
    "are listed as predictions. Follow-ups E1–E3 were defined after V1–V3 were known and are exploratory.")

# ---------------------------------------------------------------- IV. Results
P.h1("IV. Results")
P.h2("A. 128 reliable pathways across three connectomes")
# results/screen/stage_B.json; audit.json screen
P.p("Of 164 candidate pathways, 128 were included (105 passed in all three datasets). They converge on 35 output "
    "groups; DNb05 alone receives 82 (Fig. 2). Drawing one pathway per group gave 87 fly-runs (28 FlyWire, 27 BANC, 32 "
    "MaleCNS). In this model no neuron fires without input, so the “without input” half of the inclusion test "
    "was always met (0 Hz in all 87 runs) and inclusion rests on the “with input” condition.")
WF("fig2_screen.png", "Fig. 2.",
           "Systematic pathway screen. (A) Screen funnel: 96 input types present in all three connectomes, 164 candidate "
           "pathways, 128 passing in ≥ 2 datasets, 105 in all three, 35 output groups. (B) Included pathways per "
           "output group; pathways converge on few outputs (DNb05 receives 82).", width=5.6)
P.h2("B. Most pathways can be blocked by perturbing a few neurons")
# audit.json per_fly
P.p("The red team found a blocking attack in 25 of 28 FlyWire runs (89%), 27 of 32 MaleCNS runs (84%) and 13 of 27 "
    "BANC runs (48%), with median sizes of 3, 3 and 5 neurons (Table I, Fig. 3A). On the 15 held-out seeds, 41 of the "
    "65 attacks were SOLID, 19 MARGINAL and 5 FAIL. Forty-four attacks worked by activating inhibitory inputs of the "
    "output and 21 by silencing excitatory drivers.")
P.table("Table I. Results per connectome (primary analysis)", [
    ["", "FlyWire", "BANC", "MaleCNS"],
    ["Animal", "female, brain", "female, brain + VNC", "male, brain + VNC"],
    ["Weight scale", "×1", "×1.815", "×0.556"],
    ["Attack found", "25/28", "13/27", "27/32"],
    ["SOLID / MARG. / FAIL", "15 / 7 / 3", "7 / 5 / 1", "19 / 7 / 1"],
    ["Median attack size", "3", "5", "3"],
    ["Repair found (SOLID)", "21 (20)", "12 (12)", "25 (24)"],
    ["Median repair size", "5", "6", "4"],
    ["Repair > / < attack", "17 / 4", "8 / 3", "20 / 4"],
    ["ρ (R1, cost)", "0.84", "0.72", "0.78"],
    ["ρ (R2, lesion cost)", "0.15", "0.52", "0.02"],
], [1.15, 0.7, 0.85, 0.8])
P.h2("C. Repair costs more than attack (H3 confirmed)")
# results/h3/h3_screen.json; audit.json H3_by_group, H3_per_fly
P.p("Repairs were found for 58 of the 65 attacks (no repair within the limits for 7); 56 of 58 were SOLID and none "
    "made the output fire without its input. Repair was larger than attack in 45 of 56 non-tied runs (80%; one-sided "
    "sign test p = 2.7 × 10^{−6}; Fig. 3B), meeting the pre-registered criterion. Counting each output group "
    "once, repair was larger in 21 groups and smaller in 9 (p = 0.02). Per dataset the effect was significant in FlyWire "
    "(17 vs 4, p = 0.004) and MaleCNS (20 vs 4, p = 0.0008) but not in BANC (8 vs 3, p = 0.11), which had the fewest "
    "runs. With BANC at ×1.0 the result was 48 vs 10 (p = 2.3 × 10^{−7}).")
WF("fig3_attack_repair.png", "Fig. 3.",
           "Small attacks and costlier repairs. (A) Size of the smallest verified attack for each fly-run (dots) with "
           "the median (line), per connectome. (B) Repair size against attack size; points above the diagonal are runs "
           "where repair cost more (45 of 56; sign test p = 3 × 10^{−6}).", width=5.6)
P.h2("D. Strong drivers predict attack cost, a graph cut does not (H1 not confirmed)")
# results/h1/h1_screen.json report; injection-only rho recomputed from transfer_map + h1 rows; audit.json
P.p("R1, the number of strong active drivers of the output, predicted attack cost in every dataset (ρ = 0.84 "
    "FlyWire, 0.72 BANC, 0.78 MaleCNS; pooled 0.78, permutation p = 10^{−4}; Fig. 4). Pathways with no attack had "
    "a median R1 of 73 against 18 for broken ones (Mann–Whitney p = 1.8 × 10^{−9}). The link is not an "
    "artefact of the greedy attacker cutting exactly these drivers: among the 44 attacks that instead activate "
    "inhibitory inputs, R1 still predicted cost (ρ = 0.64, p = 3 × 10^{−6}). R2, the minimum vertex cut, "
    "did not predict lesion cost (ρ = 0.15, 0.52, 0.02; pooled 0.23, below the 0.6 bar), so H1 as pre-registered "
    "is *not confirmed*. Two sensitivity analyses qualify the R1 result: using SOLID attacks only, the pooled ρ "
    "falls to 0.64 (BANC 0.41); using only runs where an attack was found, ρ is 0.83 (FlyWire) and 0.63 (MaleCNS) "
    "but 0.07 for BANC's 13 runs, so in BANC the correlation is carried by separating breakable from unbreakable "
    "pathways.")
WF("fig4_h1_drivers.png", "Fig. 4.",
           "Strong drivers predict attack cost. Attack size against the number of strong drivers of the output (R1, log "
           "scale) for each connectome; open circles mark runs with no attack within the attacker's limits. Spearman "
           "ρ per connectome and pooled (permutation test).", width=5.6)
P.h2("E. Attacks act near the output (H2 confirmed narrowly)")
# results/h2/h2_h5_screen_summary.json; audit.json H2_by_group
P.p("Forbidding every direct input of the output doubled the attack cost or prevented the attack in 50 of 65 runs "
    "(76.9%; per dataset 16/25, 13/13, 21/27), just above the 75% criterion; in 32 runs no attack was found at all. With "
    "BANC at ×1.0 the share was 53/68 (77.9%). Counting each output group once (exploratory), the majority of runs "
    "supported H2 in 23 of 33 groups (70%), below 75%. H2 therefore holds by its pre-registered rule but narrowly.")
P.h2("F. Kinds of weak spot are conserved; exact attacks mostly do not transfer (H5)")
# results/h5/h5_screen.json, h5_screen_strict.json, h2_h5_screen_summary.json
P.p("For the 38 pairs of datasets in which the same pathway was attacked, the attacks' cell types overlapped with mean "
    "Jaccard 0.25, against 0.0005 under the pre-registered null and 0.009 under a stricter, exploratory null restricted "
    "to the output's direct inputs (both p = 10^{−4}); 23 of 38 pairs shared at least one cell type (Fig. 5A). "
    "The overlap part of H5 is confirmed. However, when an attack was copied by cell type into another dataset, it broke "
    "the pathway in only 32 of 102 transfers (31%; 24 of 70 when every cell type could be mapped), far below the 75% "
    "criterion (Fig. 5B); with BANC at ×1.0, 38 of 101 (38%). The transfer part of H5 is *not confirmed*: the "
    "same kinds of neuron are used, but the exact set that suffices in one animal usually does not suffice in another.")
WF("fig6_across_flies.png", "Fig. 5.",
           "Weak spots across animals. (A) Mean Jaccard overlap of the cell types used by matched attacks in different "
           "connectomes, against two chance levels. (B) Attacks copied by cell type into another connectome: 32 of 102 "
           "break the pathway, below the pre-registered 75% bar.", width=5.6)
P.h2("G. The global weight scale changes which pathways appear breakable")
# results/sweep/sweep_summary.json
P.p("BANC's low break rate (48%) was largely due to the pre-registered ×1.815 scale rather than to the BANC wiring. "
    "Re-run at ×1.0 and ×1.4, the break rate was 80% (16 of 20 included pathways) and 61% (14/23) (Fig. 6A). "
    "At ×1.0 BANC did not differ from FlyWire (25/28; Fisher p = 0.43), whereas at ×1.815 it did (p = 0.001). "
    "On the 20 BANC pathways included at both scales, 16 were broken at ×1.0 and 8 at ×1.815 (Fig. 6B). "
    "MaleCNS changed little (84% at ×0.556, 73% at ×1.0; 17 vs 16 on 22 paired pathways). Scaling all weights "
    "up raises every neuron's drive, which likely adds apparent redundancy; a single global factor is therefore not a neutral "
    "normalisation. Of the cross-dataset results, H3 and H5 overlap held at both scales (Sections IV-C and IV-F).")
WF("fig5_scaling.png", "Fig. 6.",
           "Global weight scale. (A) Share of included pathways broken against the global weight scale for each "
           "connectome. (B) The same pathways at raw counts (×1.0) and at the pre-registered scale.", width=5.4)
P.h2("H. Results are robust to the model's approximations (controls A–C)")
# audit.json robust_A, robust_C; results/robust/control_B.json
P.p("*Whole brain (A).* On the full network, 57 of 60 SOLID/MARGINAL attacks (95%) and 57 of 58 repairs (98%) still "
    "met the 12/15-seed criterion (bar 90%); every healthy pathway still passed. The three attack mismatches were all "
    "BANC runs at ×1.815 and the repair mismatch was one MaleCNS run. *Parameters (B).* Under the four variants the "
    "ranking of attack costs was preserved (ρ = 1.00, 0.97, 1.00, 0.97; bar 0.7); 13, 16, 12 and 16 of the 16 "
    "runs passed the inclusion check under threshold −44 mV, threshold −46 mV, weight ×0.85 and weight "
    "×1.15 respectively. *Random attacks (C).* Random interventions of the same size and type blocked the pathway "
    "in a median of 0% of draws (maximum 10%), so the attacks found are specific, not merely large enough (Fig. 7).")
WF("fig7_robustness.png", "Fig. 7.",
           "Robustness. (A) Share of attacks and repairs found on the three-step sub-network that also hold on the "
           "whole brain. (B) Share of random same-size attacks that block the pathway. (C) Rank correlation between "
           "baseline and re-run attack costs under four parameter changes.", width=6.4)
P.h2("I. Descending-neuron motor wiring")
# results/dn_screen/check_*.json; results/dn_wiring/dn_validation.json, dn_explore.json
P.p("*Simulation.* The pre-registered pipeline checks failed: in the nerve cord the model either fell nearly silent "
    "(MaleCNS ×0.556, BANC ×1.0) or spread activity non-specifically (at BANC ×1.815 the giant fibre "
    "DNp01 and MDN gave almost the same profile; at MaleCNS ×1.0 MDN drove the wing pool most). The model was "
    "validated for the brain [6]; motor control in the nerve cord relies on rhythm generators, gap junctions and "
    "neuromodulation that it lacks. We therefore used wiring only (Section III-J).")
P.p("*V1 (not confirmed).* For the 19 (MaleCNS) and 20 (BANC) DN types with a published phenotype, the share of "
    "influence in the expected motor pools was 0.27 and 0.28, against 0.23 under shuffled labels (p = 0.19 and 0.16); "
    "top-1 accuracy was 21% and 30% against 15% (p = 0.32 and 0.051). Known circuits were recovered individually (Fig. "
    "8A): DNp01 targets middle-leg and wing motor neurons (take-off), MDN hind legs (backward walking), DNa01 the legs "
    "(steering) and aDN1 the front legs (antennal grooming), but most of the anterior-grooming DNs (e.g., DNg07, DNg10, "
    "DNg11, DNb01) direct little or none of their two-step influence to the front-leg pool. Among secondary analyses, direct (one-step) influence "
    "reached p = 0.04 in MaleCNS and p = 0.11 in BANC; exploratory unsigned influence (in case nerve-cord glutamate is "
    "not inhibitory) gave p = 0.003 in BANC and p = 0.051 in MaleCNS.")
P.p("*V2 (confirmed).* Across 393 DN types present in both animals, the male and female motor profiles of the same type "
    "agreed (mean ρ = 0.55 against 0.01 for random pairings, p = 5 × 10^{−4}, the smallest value "
    "possible with the 2,000 permutations used; the pre-registration specified 10,000). Agreement was specific enough "
    "to identify neurons across animals (exploratory E1): from a type's male profile, the same type was the best of 453 "
    "female candidates in 7.9% of cases (chance 0.22%) and in the top five in 25% (chance 1.1%; median rank 29; Fig. "
    "8B). *V3.* 113 DN types without a published phenotype have the same specific profile in both animals and are "
    "listed as predictions.")
WF("fig8_dn_screen.png", "Fig. 8.",
           "Descending-neuron motor wiring. (A) Share of each DN type's influence that reaches the motor pools expected "
           "from its published phenotype, per animal; dashed line, shuffled-label chance. (B) Identification of DN types "
           "across animals from their motor-pool profiles (top-1 and top-5 accuracy against chance).", width=6.2)
P.h2("J. Conserved weak spots are mostly inhibitory “brakes”")
# results/predictions/predictions.json
P.p("Forty-four cell types were used by the red team to break the same pathway in two or more connectomes, ten of them "
    "in all three (Table II). Thirty-eight of the 44 act only by being *activated* and are predicted inhibitory in every "
    "dataset: recruiting them shuts the pathway down. Each is a concrete prediction for optogenetic activation "
    "experiments.")
P.table("Table II. Weak-spot cell types found in all three connectomes", [
    ["Pathway (input → output)", "Cell type", "Move", "Sign"],
    ["LLPC3 → DNa10", "IB117", "activate", "inhib."],
    ["LC10a → DNae002", "PLP029", "activate", "inhib."],
    ["LPC1 → DNae002", "PLP230", "silence", "excit."],
    ["BM_Taste → DNge036", "CB0600", "activate", "inhib."],
    ["LC31a → DNp09", "PLP018", "activate", "inhib."],
    ["LC31a → DNp09", "PVLP020", "activate", "inhib."],
    ["LC22 → DNp26", "CB0025", "activate", "inhib."],
    ["LC22 → DNp26", "PLP034", "activate", "inhib."],
    ["LC22 → DNp26", "PLP035", "activate", "inhib."],
    ["LPC2 → DNp31", "IB008", "activate", "inhib."],
], [1.35, 0.7, 0.65, 0.55])

P.h2("K. Mirror replication")
# results/mirror/, mirror_analysis.py
P.p("The whole pipeline was repeated on the opposite side of each brain (right-side inputs, mirrored outputs; 103 "
    "fly-runs could be built, 78 passed the reliability test). Repairs were again larger than attacks (36 vs 9 non-tied "
    "runs, p = 3 × 10^{−5}); strong drivers again predicted attack cost (ρ = 0.72, p = 10^{−4}) while the graph cut did "
    "not (ρ = 0.09); and the cell types used on the two sides of the same fly overlapped far above chance (Jaccard 0.57 "
    "vs 0.0008; 40 of 45 pathway pairs).")
P.h2("L. Baselines, minimality and repaired network state")
# results/baseline, results/minimal, results/h4_states, results/h4_degen, results/state_repair
P.p("Against a wiring-only baseline that picks the same number of neurons from synapse counts alone (B1), the red team "
    "found the smaller attack in 15 runs and the baseline in 6 (66 ties; sign test p = 0.039, Holm-corrected p = 0.16, "
    "so not significant after correction). An exhaustive search over single neurons and same-move pairs (B2) found no "
    "smaller attack than the greedy one in any of 17 runs, so the greedy attacks are near-minimal. Repairs were "
    "degenerate: in 47 of 56 runs at least one further, disjoint repair also worked (H4a confirmed). The repaired "
    "network's internal state differed from the healthy state in 39 of 56 runs (70%), short of the pre-registered 75% "
    "(H4b not confirmed), and a small extra repair aimed at the most suppressed neurons restored the state in only 4 of "
    "39 runs (H6 not confirmed): repairs restore the output, mostly not the whole network state.")
P.h2("M. Testability and novelty of the predictions")
# results/predictions/driver_lines.json, literature_novelty.json
P.p("Published split-GAL4 driver lines [21] exist for 7 of the 44 conserved weak-spot cell types and for 21 of the 113 "
    "descending-neuron predictions, so these can be tested directly. Of 40 weak-spot cell-type names searchable in the "
    "literature, 31 had no full-text hit together with *Drosophila* in Europe PMC (query 3 Oct 2026). The DN V2 test was "
    "re-run with the pre-registered 10,000 permutations (p = 10^{−4}).")
P.h2("N. The escape circuit reproduces published experiments")
# results/escape_circuit/{FlyWire,BANC,male,sides}.json
P.p("Pre-registered experiments on the looming-escape circuit (LC4 and LPLC2 → giant fibre DNp01) [13], [14]: the "
    "giant-fibre response grew monotonically with the fraction of looming detectors driven (FlyWire: threshold at 30%, "
    "ρ = 1.00; male: ρ = 1.00, but 10% already exceeded the bar, so EH1 was confirmed only in FlyWire); LC4 and LPLC2 "
    "each drove DNp01 less than both together (FlyWire 131 and 175 vs 233 Hz; male 347 and 328 vs 385 Hz), as in real "
    "flies; and silencing any single active input never stopped escape (0/21 FlyWire, 0/34 male), nor did driving any "
    "single inhibitory input (0/89, 0/134). Contrary to our prediction (EH5), one eye's looming also drove the other "
    "side's giant fibre (FlyWire 162 Hz, male 111–186 Hz). The wiring showed no direct synapse between the two giant "
    "fibres and no detector projecting to the opposite one; the crossover runs through interneurons shared by both "
    "giant fibres—DNp70, PVLP062 and DNpe042—in all three connectomes, a testable prediction. In BANC the left "
    "giant fibre reached only 57 Hz (side labels verified against the wiring), so BANC E1, E3 and E4 are not "
    "interpretable.")
WF("fig9_escape.png", "Fig. 9.", "Escape circuit (FlyWire, male). (A) Giant-fibre rate vs fraction of looming detectors "
   "driven; dashed line, 80 Hz bar. (B) LC4 alone, LPLC2 alone and both. (C) Drop in giant-fibre rate when each active "
   "input is silenced, ranked.", width=6.2)

P.table("Table III. Summary of pre-registered tests", [
    ["Test", "Result", "Outcome"],
    ["H1 (R1 and R2 ≥ 0.6)", "R1 ρ 0.78; R2 ρ 0.23", "not confirmed"],
    ["H2 (≥ 75%)", "50/65 (77%)", "confirmed"],
    ["H3 (≥ 75%, p < 0.05)", "45/56 (80%), p = 3×10^{−6}", "confirmed"],
    ["H5 overlap", "J 0.25 vs 0.0005, p = 10^{−4}", "confirmed"],
    ["H5 transfer (≥ 75%)", "32/102 (31%)", "not confirmed"],
    ["Scale sweep (BANC ×1 vs FlyWire)", "80% vs 89%, p = 0.43", "no difference"],
    ["Control A (≥ 90%)", "95% / 98%", "holds"],
    ["Control B (ρ ≥ 0.7)", "ρ 0.97–1.00", "holds"],
    ["Control C (median ≤ 10%)", "median 0%", "holds"],
    ["DN V1 (p < 0.05)", "p = 0.19 / 0.16", "not confirmed"],
    ["DN V2 (p < 0.05)", "ρ 0.55 vs 0.01, p = 10^{−4}", "confirmed"],
    ["Mirror RH3 / RH1 / RH5", "36 vs 9; ρ 0.72; J 0.57", "confirmed"],
    ["B1 baseline (Holm)", "15 vs 6, p = 0.16", "not significant"],
    ["B2 minimality (≤ 25%)", "0/17 smaller", "confirmed"],
    ["H4a degeneracy", "47/56", "confirmed"],
    ["H4b non-restoration (≥ 75%)", "39/56 (70%)", "not confirmed"],
    ["H6 state repair (≥ 50%)", "4/39", "not confirmed"],
    ["Escape EH1 / EH2 / EH3", "FlyWire ✓✓✓; male –✓✓", "mostly confirmed"],
    ["Escape EH5 (sides separate)", "crossover in 3/3 flies", "not confirmed"],
], [1.3, 1.3, 0.75])

# ---------------------------------------------------------------- V. Discussion
P.h1("V. Discussion")
P.p("Red teaming a connectome model turns a vague question—how robust is this behaviour?—into a measurable "
    "one: the size of the smallest verified attack and of the smallest verified repair. Across three connectomes, most "
    "sensorimotor pathways in this model can be blocked by a handful of neurons, repairing them costs more, and how hard "
    "a pathway is to break is predicted by how many strong drivers its output has. The attacks are specific: random "
    "interventions of the same size almost never work.")
P.p("*Brakes rather than cables.* Two-thirds of the attacks did not cut the pathway but activated inhibitory neurons "
    "that already synapse onto the output, and the conserved weak spots are overwhelmingly such inhibitory cell types. "
    "In the model, the cheapest way to stop a behaviour is to press an existing brake. This is consistent with H2's "
    "finding that attacks act close to the output and suggests that these inhibitory inputs are natural control points "
    "for experiments.")
P.p("*Conserved kinds, individual instances.* The cell types used to break a pathway are shared across animals far above "
    "chance, but an attack copied from one animal usually fails in another. One interpretation is that the wiring plan "
    "fixes *which kinds* of neuron control a pathway while the exact number of neurons and synapses needed differs "
    "between individuals, as expected from known variability in synapse counts between connectomes [2]. Predictions "
    "drawn from these models are therefore best stated at the level of cell types, not neuron sets.")
P.p("*A caution for cross-dataset comparisons.* Rescaling all synapse counts by one factor to match datasets changed "
    "BANC's break rate from 80% to 48%, and all three whole-brain attack mismatches occurred in BANC at the rescaled weights. Results "
    "that compare connectomes through a single global scale should be checked at raw counts as well. Our cross-dataset "
    "conclusions (H3, H5 overlap) held at both scales.")
P.p("*Descending neurons.* Wiring alone did not predict published DN phenotypes better than chance as a group. "
    "Phenotypes are whole-body behaviours, several grooming DNs have little or no two-step influence on front-leg motor neurons (suggesting that longer pathways matter), "
    "and the sign of glutamate in the nerve cord is uncertain (unsigned influence did better). The same analysis "
    "nevertheless showed strong male–female agreement in how individual DN types are wired to motor pools, enough "
    "to match many types across animals from their motor wiring alone.")
P.h2("Limitations")
P.p("The model is a point-neuron network without gap junctions, neuromodulation, plasticity or a body, and it was not "
    "able to simulate the nerve cord meaningfully; all attack results concern brain pathways and a descending-neuron "
    "rate threshold, not behaviour. “No attack found” is bounded by the search limits, and greedy search may "
    "miss smaller attacks. The pathway inclusion test effectively used only its “with input” condition. H1, H5 "
    "transfer and DN V1 were not confirmed and H2 was confirmed narrowly. There are three connectomes, one per animal, so "
    "individual and dataset differences cannot be fully separated. None of the predictions has yet been tested in "
    "flies; driver lines exist for many DN and central cell types [21].")
P.h2("Future work")
P.p("The weak-spot predictions can be tested by optogenetic activation of the listed inhibitory cell types while "
    "measuring the corresponding behaviour; the framework can be applied to further connectomes as they appear, to "
    "models with gap junctions and neuromodulation, and to closed-loop embodied simulations [19].")

# ---------------------------------------------------------------- VI. Conclusion
P.h1("VI. Conclusion")
P.p("Automated, pre-registered red teaming of whole-brain connectome models shows that sensorimotor pathways in these "
    "models have small, specific weak spots, that repairing them costs more than breaking them, and that the kinds of "
    "weak spot—mostly inhibitory brakes near the output—are conserved across three animals even though exact "
    "attacks are not. The approach also exposed a methodological pitfall in cross-dataset normalisation. All code, the "
    "pre-registration, result files and predictions are openly available.")

P.h1("Data and Code Availability")
P.p("Code, the pre-registration with its dated change log, and every result file are in the project repository "
    "(github.com/g0vindoh/ConnectomeLab, folder research/). Connectome data are public.", indent=False)
P.h1("Use of AI Tools")
P.p("Analysis code, figures and parts of the text were developed with an AI coding assistant (Claude, Anthropic). The "
    "authors designed the study, made all decisions, checked the results and take full responsibility for the work.",
    indent=False)
P.h1("Acknowledgment")
P.p("The authors thank Prof. Deepika Dash for mentoring this work, RV College of Engineering for its support, and the "
    "FlyWire, BANC and MaleCNS teams for making their connectomes public.", indent=False)

P.references([
    "S. Dorkenwald *et al.*, “Neuronal wiring diagram of an adult brain,” *Nature*, vol. 634, pp. 124–138, 2024.",
    "P. Schlegel *et al.*, “Whole-brain annotation and multi-connectome cell typing of *Drosophila*,” *Nature*, vol. 634, pp. 139–152, 2024.",
    "A. Lin *et al.*, “Network statistics of the whole-brain connectome of *Drosophila*,” *Nature*, vol. 634, pp. 153–165, 2024.",
    "A. S. Bates *et al.*, “Distributed control circuits across a brain-and-cord connectome,” *Nature*, vol. 656, pp. 957–970, 2026.",
    "S. Berg *et al.*, “Sexual dimorphism in the complete *Drosophila* male central nervous system connectome,” *Cell*, vol. 189, pp. 5504–5526.e15, 2026.",
    "P. K. Shiu *et al.*, “A *Drosophila* computational brain model reveals sensorimotor processing,” *Nature*, vol. 634, pp. 210–219, 2024.",
    "J. K. Lappalainen *et al.*, “Connectome-constrained networks predict neural activity across the fly visual system,” *Nature*, vol. 634, pp. 1132–1140, 2024.",
    "D. Ganguli *et al.*, “Red teaming language models to reduce harms: Methods, scaling behaviors, and lessons learned,” arXiv:2209.07858, 2022.",
    "G. Yan *et al.*, “Network control principles predict neuron function in the *Caenorhabditis elegans* connectome,” *Nature*, vol. 550, pp. 519–523, 2017.",
    "S. Namiki, M. H. Dickinson, A. M. Wong, W. Korff, and G. M. Card, “The functional organization of descending sensory-motor pathways in *Drosophila*,” *eLife*, vol. 7, e34272, 2018.",
    "J. Cande *et al.*, “Optogenetic dissection of descending behavioral control in *Drosophila*,” *eLife*, vol. 7, e34275, 2018.",
    "J. Braun, F. Hurtak, S. Wang-Chen, and P. Ramdya, “Descending networks transform command signals into population motor control,” *Nature*, vol. 630, pp. 686–694, 2024.",
    "C. R. von Reyn *et al.*, “Feature integration drives probabilistic behavior in the *Drosophila* escape response,” *Neuron*, vol. 94, pp. 1190–1204.e6, 2017.",
    "J. M. Ache *et al.*, “Neural basis for looming size and velocity encoding in the *Drosophila* giant fiber escape pathway,” *Curr. Biol.*, vol. 29, pp. 1073–1081.e4, 2019.",
    "S. S. Bidaye, C. Machacek, Y. Wu, and B. J. Dickson, “Neuronal control of *Drosophila* walking direction,” *Science*, vol. 344, pp. 97–101, 2014.",
    "S. S. Bidaye *et al.*, “Two brain pathways initiate distinct forward walking programs in *Drosophila*,” *Neuron*, vol. 108, pp. 469–485.e8, 2020.",
    "S. Hampel, R. Franconville, J. H. Simpson, and A. M. Seeds, “A neural command circuit for grooming movement control,” *eLife*, vol. 4, e08758, 2015.",
    "V. Lobato-Rios *et al.*, “NeuroMechFly, a neuromechanical model of adult *Drosophila melanogaster*,” *Nat. Methods*, vol. 19, pp. 620–627, 2022.",
    "S. Wang-Chen *et al.*, “NeuroMechFly v2: simulating embodied sensorimotor control in adult *Drosophila*,” *Nat. Methods*, vol. 21, pp. 2353–2362, 2024.",
    "E. Todorov, T. Erez, and Y. Tassa, “MuJoCo: A physics engine for model-based control,” in *Proc. IEEE/RSJ Int. Conf. Intelligent Robots and Systems (IROS)*, 2012, pp. 5026–5033.",
    "G. W. Meissner *et al.*, “A split-GAL4 driver line resource for *Drosophila* neuron types,” *eLife*, vol. 13, RP98405, 2025.",
])

P.two_columns()  # final continuous break: Word balances the last page
path = os.path.join(OUT, "NeuroRedTeam_IEEE_FULL_AllResults_v2.docx")
P.save(path)
print("saved", path)
