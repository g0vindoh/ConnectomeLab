# Part E — Statistics from zero

## Lesson 17 · Hypotheses and p-values

### Technical version
A **hypothesis** is a claim we test, e.g. "repair costs more than attack". Statistics asks: *could the pattern we see be just luck?*

- The **null hypothesis (H₀)** is the boring explanation: "there is no real effect; any pattern is chance". For H3: repair is equally likely to be larger or smaller than attack.
- The **p-value** is the probability of seeing a result *at least as extreme as ours* **if the null hypothesis were true**.
- If p is small (by convention **p < 0.05**), the result would be very surprising under pure chance, so we reject the null and call the result **statistically significant**.

What a p-value is **not**: it is not the probability that the hypothesis is true, and it says nothing about how *big* or *important* an effect is. That is why we always report an **effect size** too (a share like 80 %, a correlation like ρ = 0.78).

**One-sided vs two-sided.** If we predicted a direction in advance ("repair is *larger*"), we use a **one-sided** test (only that direction counts). If any difference counts (left vs right break rates), we use a **two-sided** test.

> You flip a coin 10 times and get 9 heads. The p-value asks: "if the coin were fair, how often would I see 9 or more heads?" About 1 % of the time. That's rare enough that you start suspecting the coin.

### Self-check
1. Define the null hypothesis and the p-value in your own words.
2. Why is p < 0.05 not the same as "the hypothesis is 95 % likely to be true"?
3. When do we use a one-sided test?

## Lesson 18 · Correlation: Pearson and Spearman

### Technical version
**Correlation** measures how strongly two quantities move together, from −1 (perfectly opposite) through 0 (no relation) to +1 (perfectly together).

- **Pearson r** measures a *straight-line* relationship using the raw values.
- **Spearman ρ (rho)** first replaces each value by its **rank** (1st, 2nd, 3rd…) and then computes Pearson on the ranks. It measures a *monotonic* relationship ("more X goes with more Y", not necessarily in a straight line) and is robust to outliers.

We use Spearman for H1 (R1 vs attack cost) because attack sizes are small whole numbers with outliers, and runs with no attack found are simply ranked above every found cost. Our pooled ρ = 0.78 means: pathways with more strong drivers almost always need bigger attacks.

We use Pearson-based distance in H4/H6: distance = 1 − r between two vectors of neuron firing rates (0 = identical pattern).

> Spearman just asks: "if I line pathways up from fewest to most strong drivers, are they also lined up from easiest to hardest to break?" At ρ = 0.78 the two line-ups agree very well.

## Lesson 19 · Sign tests and permutation tests

### The sign test (used for H3, B1)
For each run, look only at the **sign** of the difference (repair − attack): +, − or 0 (ties are dropped). Under the null hypothesis each run is a fair coin flip. With 45 "+" and 11 "−", the chance of a split at least that lopsided from a fair coin is p = 2.7 × 10⁻⁶. The sign test is simple and makes almost no assumptions — ideal for small integer sizes.

### The permutation test (used for H1, H5, V1, V2)
When there is no simple formula for "chance", we **build the chance distribution ourselves**:

1. Compute the real statistic (e.g. mean Jaccard overlap = 0.25).
2. Destroy the real relationship by **shuffling** (permuting) — e.g. pick random cell types from the same pool, or re-pair labels at random — and recompute the statistic. Repeat 10,000 times.
3. The p-value = the share of shuffles that did as well as the real data (we add 1 to top and bottom so p is never exactly 0: with 10,000 shuffles the smallest possible p is 1/10,001 ≈ 10⁻⁴).

That is why many of our p-values are exactly "p = 10⁻⁴" — the real result beat all 10,000 shuffles.

! An honest slip we caught and fixed: the first V2 run used 2,000 shuffles instead of the pre-registered 10,000. We disclosed it and re-ran with 10,000 — same statistic, p = 10⁻⁴.

> A permutation test is like asking: "if I dealt these cards randomly 10,000 times, how often would I get a hand as good as the one I got?" If never, the hand probably wasn't luck.

### Jaccard overlap (used for H5)
Jaccard = (number of items in both sets) ÷ (number of items in either set). Example: attack types {A, B, C} and {B, C, D} share {B, C} out of {A, B, C, D} → 2/4 = 0.5. Ranges from 0 (nothing shared) to 1 (identical).

### Fisher's exact test (used for the scaling sweep, mirror break rates)
Compares two proportions in a 2 × 2 table, e.g. broken/unbroken pathways in BANC vs FlyWire. Exact even for small numbers.

## Lesson 20 · Testing many hypotheses: the Holm correction

### Technical version
If you run 20 tests at p < 0.05 when nothing is real, you expect about **one false positive by chance**. Running many tests inflates the risk of being fooled. A **multiple-comparison correction** makes each individual test stricter.

The **Holm correction**: sort the m p-values from smallest to largest; multiply the smallest by m, the next by m − 1, and so on (never letting an adjusted value fall below the previous one). Compare the adjusted values with 0.05.

Our family (9 tests): after Holm, **H3, H5 overlap, V2 and H1-R1 stay significant**; H1-R2, V1 (both flies), the scaling comparison and B1 are not significant.

> If you buy 20 lottery tickets, winning a small prize is less impressive than with one ticket. Holm adjusts for the number of tickets you bought.

## Lesson 21 · Pre-registration: the backbone of the project

### Technical version
**Pre-registration** means writing down, *before* seeing the data: the hypotheses, the exact test, the pass/fail threshold, the inclusion rules and the analysis. Our `PREREGISTRATION.md` file is committed to git, so every entry has a **timestamp** that proves it came before the results.

Why it matters:

- It prevents **p-hacking** — trying many analyses and reporting only the one that "works".
- It prevents **HARKing** (Hypothesising After the Results are Known) — pretending a lucky finding was predicted.
- It prevents **moving the goalposts** — e.g. lowering a 75 % bar to 65 % after getting 70 %.

Rules we followed:

- Changes are allowed only as **dated amendments**, with reasons, made *before* the data they affect (e.g. the switch to the wiring-based DN screen).
- Analyses added after seeing results are labelled **exploratory** (e.g. the stricter H5 null, the DN follow-ups E1–E3).
- If something was done slightly differently (2,000 vs 10,000 shuffles; a smoke-test result before an entry), it is **disclosed**.
- Every result is reported, confirmed or not.

! This is why we can't "fix" the results that missed their bars. Changing a test after seeing the result would undermine *all* our results, including the strong ones. A result that misses its bar is still a finding, not a failure.

> Pre-registration is like a sealed envelope with your exam answers posted to the examiner *before* the exam. Nobody can accuse you of changing your answers after seeing the marking scheme.

### Self-check
1. What do p-hacking and HARKing mean?
2. What is the difference between a confirmatory and an exploratory analysis?
3. Why can't we lower the H4(b) bar from 75 % to 70 % now?
