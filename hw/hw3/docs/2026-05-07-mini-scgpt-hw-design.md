# HW3 — Mini scGPT for Perturbation Prediction

**Course:** CS177
**Date:** 2026-05-07
**Status:** Design (approved v2)
**Author:** instructor (Andie)

---

## 1. Goal

Students build a proportionally scaled-down version of scGPT and apply it to single-cell genetic perturbation response prediction on the Norman 2019 K562 CRISPRi dataset. Architecture, tokenization, and conditioning faithfully mirror the real scGPT; only depth, width, and corpus size are reduced. Pretrained backbone weights are provided by the instructor so the homework also exercises the "load pretrained → finetune" workflow.

The assignment has two sections inside a single Jupyter notebook:

- **Part 1: Data preprocessing** (25 pts) — turning raw scRNA-seq counts into the `(gene_token, expression_bin)` token sequences scGPT expects.
- **Part 2: Mini scGPT** (75 pts = 40 fill-in code + 35 tier-based held-out performance) — building, loading the pretrained backbone, finetuning, and evaluating.

Total: 100 pts. No bonus.

## 2. Audience and difficulty calibration

Same class as HW2: 14 students, mixed level (1st-year undergrad to experienced). Students may use AI assistants. Calibration target: an intermediate student with AI assistance reaches ≥85 pts; a top student reaches 95–100 pts.

Strict laptop-CPU friendly: ~5k training cells, ~500 HVGs, sequence length 129, 2-layer transformer with d_model=64, ~200k parameters, 30 finetune epochs, ≈15 min CPU.

## 3. Faithfulness to scGPT

| scGPT element | Real scGPT | Mini scGPT (HW3) |
|---|---|---|
| Pretrain corpus | ~33M cells (CellxGene) | ~6k cells (Norman ctrl + train pert) — instructor provides ckpt |
| Layers / d_model / heads | 12 / 512 / 8 | 2 / 64 / 4 |
| Token = (gene_id, expr_bin) sequence | ✓ | ✓ |
| Top-K most-expressed gene sampling | top-1200 | top-128 |
| Expression bins | 51 equal-frequency | 51 equal-frequency (unchanged) |
| CLS pooling | ✓ | ✓ |
| Perturbation conditioning | `is_perturbed` flag added to perturbed gene's token embedding | ✓ |
| Pretrain task | MVC (masked value prediction) | MVC (instructor pretrain only) |
| Perturbation prediction head | gene-query cross-attention | ✓ |
| Prediction target | absolute post-perturbation expression per gene | ✓ |
| Loss | MSE on post-perturbation expression | ✓ |
| Train/test paradigm | paired (control_cell, perturbation, post-pert_cell) | ✓ |

## 4. Dataset

### 4.1 Source

GEARS-preprocessed Norman 2019 K562 CRISPRi (~92k cells, 131 perturbations). Instructor downloads via the GEARS data utility and curates a subset.

### 4.2 Curation (done in `prepare_data.py`)

- Restrict to single-gene perturbations (drop double-gene combinations).
- Select 30 perturbations: **24 train perturbations + 6 held-out perturbations**. Selection criterion: perturbations with ≥300 cells; held-out 6 sampled to span strong/weak effect magnitudes (stratified by total |Δ|).
- Cap each perturbation to 250 cells (random subsample, fixed seed).
- Keep 1,000 control (non-targeting guide) cells.
- Instructor-side output: `data/norman_subset.h5ad` containing raw counts + `obs['pert_gene']` + `obs['is_train_pert']` + `uns['train_perts']` + `uns['heldout_perts']` + `uns['canonical_hvg_ids']`.

### 4.2a Student distribution (label-leak-proof split)

To prevent students from copying test-cell raw counts as "predictions",
`prepare_data.build_student_distribution()` carves the curated AnnData into TWO student-facing files:

- **`data/norman_train.h5ad`** — ctrl cells (~1000) + train_perts × 230 cells (250 cap minus 20 held out as test_seen). Has real `X`. Distributed to students.
- **`data/test_input.json`** — `{"test_seen": [...], "test_unseen": [...]}`, each list of `{cell_id, pert_gene}` records. **No expression.** Distributed to students.

Test-cell post-perturbation expression lives only in `data/reference_part1.pkl` (instructor side) and is used by `score_submissions.py` as the grader key. Students literally do not have access to test-cell X.

### 4.3 Splits (constructed by **students** in Part 1)

| Subset | Source for students | Approx size | Has X (post_pert_expr)? | Purpose |
|---|---|---|---|---|
| `train` | `norman_train.h5ad`, 24 train_perts × (230 − 20) | ~5,040 | ✓ | training |
| `val` | `norman_train.h5ad`, 24 × 20 held out per pert | ~480 | ✓ | early stopping |
| `test_seen` | `test_input.json` | ~480 (24 × 20) | ✗ (dummy tokens) | seen-pert eval (per-cell expanded to per-pert) |
| `test_unseen` | `test_input.json` | ~1,500 | ✗ (dummy tokens) | unseen-pert eval |
| `ctrl` | `norman_train.h5ad` (`pert_gene == 'ctrl'`) | ~1,000 | ✓ | Δ baseline + paired-control sampling |

For `test_seen` / `test_unseen` students build **dummy tokens** with the perturbation
flag on the last slot (`[pert_gene_idx, PERT_SOURCE_VALUE_BIN, 1]`); the model never
consumes these at inference (Part 2.8 always feeds CTRL tokens with the flag overlaid).
Splits are deterministic given the fixed RNG seed and `test_input.json`.

## 5. Part 1 — Data preprocessing (25 pts)

Each sub-task is a fill-in code cell. Auto-graded via `score_submissions.py` against `data/reference_part1.pkl`.

| Sub | Task | Pts | Grading rule |
|---|---|---|---|
| 1.1 | QC filter cells (`min_genes=200`); **do NOT filter genes** (it would drop canonical HVGs the pretrained backbone was trained with) | 3 | cell count within ±5% of reference |
| 1.2 | Total-count normalize → log1p | 3 | post-norm matrix close to reference (max rel diff < 1e-3) |
| 1.3 | Subset to the canonical 500-HVG list saved in `adata.uns['canonical_hvg_ids']` **in its saved order** (do NOT run `sc.pp.highly_variable_genes` yourself — the instructor's pretrained backbone was trained on this exact ordering, and a different order silently breaks gene-embedding semantics even though `load_state_dict` succeeds) | 4 | HVG list overlap ≥ 80% with reference AND order match ≥ 95% |
| 1.4 | 51 equal-frequency bins per cell (per-cell quantile binning) | 5 | per-cell bin_edges max diff < 1e-2; bin assignment 95% match |
| 1.5 | Top-128 token sampling: per cell take top-128 most-expressed genes; force-include the perturbed gene with `is_perturbed=1` | 5 | shape `(N, 128, 3)` for `(gene_id, value_bin, is_perturbed)`; perturbed gene present in 100% of perturbed-cell sequences (CLS is prepended inside the model at runtime, not in the saved tokens) |
| 1.6 | Build `train` / `val` / `test_seen` / `test_unseen` / `ctrl` splits per §4.3 (test_seen and test_unseen built from `test_input.json` with dummy tokens, no `post_pert_expr`) | 5 | split sizes within ±20% of reference; cell_id disjoint across train / val / test_seen / test_unseen; each cell has exactly one `is_perturbed=1` token whose gene_id matches its `perturbation` field |

**Submission for Part 1:** `{name}_part1_processed.pkl` containing:
```python
{
    "train": {"tokens":         ndarray (N_train, 128, 3) int32,   # (gene_id, value_bin, is_perturbed)
              "post_pert_expr": ndarray (N_train, 500) float32,    # log1p target
              "perturbation":   ndarray (N_train,) of gene_idx,
              "cell_id":        ndarray (N_train,) of str},
    "val":         {... same structure ...},
    "test_seen": {"tokens":       ndarray (N_test_seen, 128, 3) int32,   # dummy: flag at slot -1
                  "perturbation": ndarray (N_test_seen,) of gene_idx,
                  "cell_id":      ndarray (N_test_seen,) of str},
                  # NO post_pert_expr — students don't have it; grader supplies its own
    "test_unseen": {... same as test_seen ...},
    "ctrl": {"tokens": ndarray (N_ctrl, 128, 3) int32,
             "expr":   ndarray (N_ctrl, 500) float32},
    "hvg_list": ndarray of 500 Ensembl gene_id strings,
}
```

## 6. Part 2 — Mini scGPT (75 pts = 40 fill-in + 35 tier)

### 6.1 Architecture (split for ckpt loading)

```python
class MiniSCGPTBackbone(nn.Module):
    """Pretrained on MVC by instructor. Students must reconstruct exact param names/shapes."""
    self.gene_embedding   = nn.Embedding(502, 64)   # 500 HVGs + [CLS] + [PAD]
    self.value_embedding  = nn.Embedding(54, 64)    # 51 bins + [PERT_SOURCE] + [CTRL] + [MASK]
    self.pert_embedding   = nn.Embedding(2, 64)     # 0=normal, 1=perturbed
    self.cls_token        = nn.Parameter(torch.zeros(1, 1, 64))
    self.encoder = nn.TransformerEncoder(
        nn.TransformerEncoderLayer(d_model=64, nhead=4, dim_feedforward=128,
                                   dropout=0.1, norm_first=True, batch_first=True),
        num_layers=2)

class MiniSCGPT(nn.Module):
    self.backbone = MiniSCGPTBackbone(...)
    self.gene_query_head = GeneQueryHead(d_model=64, num_genes=500)  # cross-attn
```

`MiniSCGPTBackbone.state_dict()` keys are pinned by the instructor. If a student's fill-in misnames or mis-shapes a parameter, `model.backbone.load_state_dict(ckpt)` raises a `RuntimeError` immediately — exposing the bug.

### 6.2 Sub-tasks (40 pts fill-in code, manually checked from notebook)

| Sub | Task | Pts |
|---|---|---|
| 2.1 | Scaled-dot-product `MultiHeadAttention` from scratch (reused inside `GeneQueryHead` in 2.4 — not just pedagogical) | 10 |
| 2.2 | Token embedding combination: `gene_emb + value_emb + pert_emb` → `(B, L, D)` | 5 |
| 2.3 | `MiniSCGPTBackbone.__init__` and `forward` (must match instructor ckpt schema; uses `nn.TransformerEncoderLayer` for the encoder body) | 10 |
| 2.4 | `GeneQueryHead`: instantiate the student's own `MultiHeadAttention` from 2.1 with 500 learned gene query embeddings as Q and the encoder output as K/V → predict per-gene scalar | 8 |
| 2.5 | `model.backbone.load_state_dict(torch.load("data/pretrained_backbone.pt"))` — 1 line | 2 |
| 2.6 | `PairedControlPerturbDataset`: yields (ctrl_tokens, perturbed_gene_idx, post_pert_target) by randomly pairing each train sample with a ctrl cell | 5 |

### 6.3 Sub-tasks (35 pts tier-based, scored by `score_submissions.py` from `.pkl`)

| Sub | Task | Max pts | Note |
|---|---|---|---|
| 2.7 | Finetune loop (Adam lr=1e-3, MSE, grad clip 1.0, early stop on val MSE) | — | required to get any pkl |
| 2.8 | Generate test predictions: for each test perturbation, sample 20 ctrl cells, run model, average → per-perturbation prediction; save `.pkl` | — | required to get any pkl |

**Tier:** primary score `P = 0.5 × P(test_unseen) + 0.5 × P(test_seen)`, where each `P` is PearsonΔ on top-20 ground-truth DEGs (computed against ctrl mean):

- `.pkl` missing or invalid (wrong shape, wrong keys, fails to load): **0 pts**
- valid `.pkl` (loads, correct shape): **10 pts**
- `P >` mean-Δ baseline (~0.33 on Norman): **20 pts**
- `P >` strong baseline (≈ mean-Δ + 0.6 × (reference − mean-Δ) ≈ 0.37): **35 pts**

Numbers are measured from `data/baselines.json` after the canonical reference run
(post-filter-cells, no gene filter). The `linear_regression` baseline is computed and
recorded but no longer used as a tier threshold — on Norman it lands within 0.005 of
mean-Δ, so it gives no real separation.

> **Honest disclosure on seen vs unseen.** The mini scGPT reference (and any student
> faithfully reproducing it at this scale) gets PearsonΔ ≈ **0.72** on the 24 *seen*
> perturbations but only ≈ **0.09** on the 6 *held-out* perturbations — actually below
> the mean-Δ baseline of 0.32 on unseen. With ~5k training cells and 24 train perts,
> the model memorizes seen-pert response patterns but does not robustly generalize to
> entirely new perturbations. This reflects a real research gap, not a bug. The 0.5/0.5
> combined weighting means strong submissions will be lifted primarily by their seen
> performance; do not interpret a `beats_strong` tier as evidence of unseen
> generalization.

### 6.4 Submission for Part 2

`{name}_part2_predictions.pkl`:
```python
{
    "test_seen":   {cell_id: ndarray (500,) of predicted absolute log1p expression},
    "test_unseen": {cell_id: ndarray (500,) of predicted absolute log1p expression},
}
```
Δ is computed during scoring as `pred - ctrl_mean`, where `ctrl_mean` = the mean log1p expression across the ~1,000 ctrl cells in `norman_subset.h5ad` (a fixed 500-dim vector saved in `data/ctrl_mean.npy`). Top-20 DEGs per perturbation are computed once from ground truth using the per-gene |mean(post_pert) − ctrl_mean| ranking, frozen in `data/test_top20_degs.json` as `{perturbation_gene_name: [hvg_indices...]}`.

## 7. Baselines (instructor pre-computes → `data/baselines.json`)

| Baseline | test_seen P | test_unseen P | Combined P (0.5/0.5) |
|---|---|---|---|
| always-zero (Δ=0) | 0.00 | 0.00 | **0.00** |
| mean-Δ over train perts | 0.34 | 0.32 | **0.33** |
| linear regression on perturbation one-hot | 0.35 | 0.32 | **0.33** |
| reference mini scGPT (with pretrain init) | 0.72 | 0.09 | **0.41** |

Numbers are measured from the actual reference solution (`data/baselines.json`).
Norman has very strong cross-perturbation similarity, so the mean-Δ baseline already
captures most of the signal on `test_seen`; the meaningful gap is on `test_unseen`.
The reference's seen ≫ unseen pattern reflects its tendency to memorize training
perturbations — for the 6 held-out perts the reference is actually *worse* than mean-Δ
(0.09 vs 0.32). Closing that unseen gap is the real research challenge; lifting both is
what separates a strong submission from a typical one.

## 8. Submission and grading flow

Students submit three files per assignment:

1. `{name}_hw3_notebook.ipynb` — archived, not graded
2. `{name}_part1_processed.pkl` — auto-graded for 25 pts
3. `{name}_part2_predictions.pkl` — auto-graded for 35 pts (tier); the other 40 pts of Part 2 come from manual notebook code review against rubric in §6.2

`score_submissions.py` produces a JSON report per student with `part1_breakdown`, `part2_tier_pts`, and `notes`.

## 9. File structure

Files marked **[student]** are distributed in the student package; **[instructor]**
files are kept on the instructor side and used by graders / TAs only.

```
mini_scgpt_hw/
├── MiniSCGPT_Homework.ipynb     # [student]    Part 1 + Part 2 fill-in notebook
├── README.md                    # [student/instructor variants]
├── requirements.txt             # [student]
├── check_submission_format.py   # [student]    self-check pkl shape/keys before submission
├── prepare_data.py              # [instructor] download Norman → curate → save canonical HVG list
├── pretrain_backbone.py         # [instructor] MVC pretrain → pretrained_backbone.pt
├── reference_solution.py        # [instructor] full reference solution; produces baselines
├── score_submissions.py         # [instructor] Part 1 sanity grader + Part 2 tier grader
├── create_notebook.py           # [instructor] generates MiniSCGPT_Homework.ipynb
├── create_notebook_filled.py    # [instructor] generates the filled (TA self-check) notebook
├── utils.py                     # [instructor] shared helpers (binning, tokenize, metrics)
└── data/
    ├── norman_subset.h5ad             # [instructor] full curated raw counts (incl. test cells)
    ├── norman_train.h5ad              # [student]    ctrl + train_perts × 230 cells (no test X)
    ├── test_input.json                # [student]    cell_id + pert_gene for test_* (no X)
    ├── pretrained_backbone.pt         # [student]    MVC-pretrained backbone weights
    ├── reference_part1.pkl            # [instructor] grader key for Part 1 (incl. test X)
    ├── reference_predictions.pkl      # [instructor] reference Part 2 preds (e2e test)
    ├── test_top20_degs.json           # [instructor] frozen top-20 DEGs per test pert
    ├── ctrl_mean.npy                  # [instructor] 500-dim ctrl mean for Δ scoring
    └── baselines.json                 # [instructor] tier thresholds
```

## 10. Open items

- Confirm `prepare_data.py` can run end-to-end on the instructor's machine without GPU. Pretrain is ~6k cells × ~30 epochs MVC; estimate 30–60 min CPU.
- Final Δ-magnitude stratification for held-out 6 perturbations needs to be validated (avoid all-strong or all-weak picks).
- Decide whether to provide a `# expected shape: (..., 129, 3)` comment template inside fill-in cells (helps debug) — recommend **yes** for Part 1 cells, **no** for Part 2 architecture cells (those should fail loud via ckpt load).
