# Live Demo Quick Reference (What You Will See)

### 1. Interactive Presenter Mode (Recommended for Evaluators)
```powershell
py validation/live_demo.py --present
```
Pauses before each step and waits for you to press `[Enter]`.

---

### 2. Run Individual Steps
* **Step 1 Only (Real Brain 100 Hz Sugar Stimulus):**
  ```powershell
  py validation/live_demo.py --step 1
  ```
  *Output:* MN9 fires at **76.0 ± 4.4 Hz** across 5 trials in ~0.78s per trial. Top-20 active bar chart saved to `results/live/`.

* **Step 2 Only (The Scrambled Brain Null Model):**
  ```powershell
  py validation/live_demo.py --step 2
  ```
  *Output:* Real brain fires at **76.0 Hz**; Scrambled brain drops to **0.0 Hz** (silenced/starved). Proves biological wiring specificity.

* **Step 3 Only (Comparison with Nature 2024 Benchmark):**
  ```powershell
  py validation/live_demo.py --step 3
  ```
  *Output:* Whole-brain Spearman correlation $\rho = \mathbf{+0.9464}$, 86% top-50 active neuron overlap.

* **Run All Steps Non-Stop:**
  ```powershell
  py validation/live_demo.py --step all
  ```
