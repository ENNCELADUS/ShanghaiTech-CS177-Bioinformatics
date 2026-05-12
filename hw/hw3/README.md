# CS177 HW3 — Mini scGPT for Genetic Perturbation Prediction

Build a proportionally scaled-down scGPT and apply it to perturbation response
prediction on a curated subset of Norman 2019 (K562 CRISPRi).

## Setup

```bash
pip install -r requirements.txt
```

CPU-only. About 15-25 minutes total wall-clock on a typical laptop.

## Data layout

| File | Contents |
|---|---|
| `data/norman_train.h5ad` | Raw counts: ctrl + 24 train perturbations × 230 cells each |
| `data/test_input.json` | `cell_id` + `pert_gene` for test_seen / test_unseen — no expression |
| `data/pretrained_backbone.pt` | MVC-pretrained backbone weights |

Test-cell post-perturbation expression is intentionally NOT distributed (prevents
label leakage). At inference you forward CTRL cells through the model with the
perturbation flag overlaid; test cells' raw counts are never consumed.

## What to do

1. Read the spec: `docs/2026-05-07-mini-scgpt-hw-design.md`
2. Open `MiniSCGPT_Homework.ipynb` in Jupyter or VS Code.
3. Replace `YOUR_NAME` in cell 1.6 with your name (no spaces, e.g. `zhangsan`).
4. Fill in every cell marked `# YOUR CODE`. Cells labeled `(provided, read-only)`
   are walkthroughs and don't need editing.
5. Run the notebook top to bottom. For a quick smoke test of shape/wiring before
   committing to the full 30-epoch finetune, set `FAST_DEV_RUN = True` in
   Section 0 — caps the training loop to 2 epochs (~30 s).

## Self-check before submission

```bash
python check_submission_format.py --name your_name
```

Verifies your pkl files load, have the right keys + shapes, perturbation tokens
are correctly placed, splits are disjoint, and predictions are finite. PASS
doesn't guarantee full marks, but FAIL means the auto-grader will reject you.

## What to submit

Three files (replace `your_name` with yours):

| File | Produced by | What it is |
|---|---|---|
| `your_name_hw3_notebook.ipynb` | save your notebook | manually reviewed (Part 2 code, 40 pts) |
| `your_name_part1_processed.pkl` | cell 1.6 | auto-graded (Part 1, 25 pts) |
| `your_name_part2_predictions.pkl` | cell 2.8 | auto-graded by tier (Part 2, 35 pts) |

## Grading (100 pts)

| Part | pts | how |
|---|---|---|
| Part 1 — preprocessing | 25 | auto from `*_part1_processed.pkl` |
| Part 2 — code (2.1-2.6) | 40 | manual review of your notebook |
| Part 2 — performance tier | 35 | auto from `*_part2_predictions.pkl` |

Performance tier (combined PearsonΔ on top-20 DEGs, 0.5 × seen + 0.5 × unseen):

| tier | criterion | pts |
|---|---|---|
| invalid | pkl missing / wrong shape / fails to load | 0 |
| valid | loads cleanly, correct shape | 10 |
| beats_meanΔ | combined > mean-Δ baseline (~0.34) | 20 |
| beats_strong | combined > strong baseline (~0.37) | 35 |

A faithfully-completed homework reaches `beats_strong`. See the spec doc for details.

> Expect strong `test_seen` PearsonΔ (~0.7) and weak `test_unseen` PearsonΔ (~0.1)
> at this scale — the seen half carries most of your tier score. This is a known
> limitation of mini scGPT at ~5k training cells, not a bug. See spec §7.

## Common errors

| Symptom | Likely cause |
|---|---|
| `RuntimeError: Error(s) in loading state_dict` | attribute name / Embedding shape in 2.3 doesn't match ckpt |
| `IndexError: ... is out of range in self` | gene_id exceeds 502 — usually un-subset HVG indices in 1.5 |
| Part 1 `hvg_overlap = 0` | ran `sc.pp.highly_variable_genes` yourself instead of using `adata.uns['canonical_hvg_ids']` |
| Pkl shape `(N,)` instead of `(N, 500)` | predictor returned scalar — make sure 2.8 returns 500-dim per cell |
| `YOUR_NAME_*.pkl` files not produced | forgot to replace `student_name = "YOUR_NAME"` in cell 1.6 |
