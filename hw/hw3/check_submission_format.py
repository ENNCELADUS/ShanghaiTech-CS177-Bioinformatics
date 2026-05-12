"""Student-side format checker for HW3 submission pkls.

Usage:
    python check_submission_format.py --name zhangsan

Inspects the local `{name}_part1_processed.pkl` and `{name}_part2_predictions.pkl`,
prints PASS / FAIL on each format requirement. Does NOT read any reference data —
running it doesn't reveal your grade, only whether the pkls are well-formed enough
to be auto-graded.
"""

from __future__ import annotations

import argparse
import pickle
import sys
from pathlib import Path

import numpy as np


NUM_HVG = 500
SEQ_LEN = 128


def _ok(msg: str) -> None:
    print(f"  [PASS] {msg}")


def _fail(msg: str) -> None:
    print(f"  [FAIL] {msg}")


def check_part1(path: Path) -> bool:
    print(f"\n=== Part 1: {path.name} ===")
    if not path.exists():
        _fail(f"file not found: {path}")
        return False
    try:
        with open(path, "rb") as f:
            d = pickle.load(f)
    except Exception as e:
        _fail(f"pickle load failed: {e}")
        return False
    _ok("file loads")

    ok = True
    required = {"train", "val", "test_seen", "test_unseen", "ctrl", "hvg_list"}
    missing = required - set(d)
    if missing:
        _fail(f"missing top-level keys: {sorted(missing)}")
        return False
    _ok("top-level keys present (train, val, test_seen, test_unseen, ctrl, hvg_list)")

    hvg = np.asarray(d["hvg_list"])
    if hvg.shape != (NUM_HVG,):
        _fail(f"hvg_list shape {hvg.shape}, expected ({NUM_HVG},)")
        ok = False
    else:
        _ok(f"hvg_list: shape ({NUM_HVG},)")

    for split in ("train", "val", "test_seen", "test_unseen"):
        sub = d[split]
        if not isinstance(sub, dict):
            _fail(f"{split} is not a dict"); ok = False; continue

        for k in ("tokens", "perturbation", "cell_id"):
            if k not in sub:
                _fail(f"{split}: missing field '{k}'"); ok = False

        if "tokens" in sub:
            t = np.asarray(sub["tokens"])
            if t.ndim != 3 or t.shape[1] != SEQ_LEN or t.shape[2] != 3:
                _fail(f"{split}.tokens shape {t.shape}, expected (N, {SEQ_LEN}, 3)")
                ok = False
            else:
                _ok(f"{split}.tokens: shape (N={t.shape[0]}, {SEQ_LEN}, 3)")
                if "perturbation" in sub:
                    pert = np.asarray(sub["perturbation"])
                    if len(pert) != t.shape[0]:
                        _fail(f"{split}.perturbation len {len(pert)} != tokens N {t.shape[0]}")
                        ok = False
                    else:
                        flagged = (t[..., 2] == 1)
                        n_per_cell = flagged.sum(axis=1)
                        if not (n_per_cell == 1).all():
                            bad = int((n_per_cell != 1).sum())
                            _fail(f"{split}: {bad}/{len(pert)} cells lack exactly one is_perturbed=1 token")
                            ok = False
                        else:
                            flagged_gene = t[..., 0][flagged]
                            if not (flagged_gene == pert).all():
                                _fail(f"{split}: flagged token's gene_id != perturbation field for some cells")
                                ok = False
                            else:
                                _ok(f"{split}: perturbation token correct on all {len(pert)} cells")

        if split in ("train", "val"):
            if "post_pert_expr" not in sub:
                _fail(f"{split}: missing 'post_pert_expr' (required for train/val)"); ok = False
            else:
                e = np.asarray(sub["post_pert_expr"])
                n = np.asarray(sub.get("tokens", np.zeros((len(e), SEQ_LEN, 3)))).shape[0]
                if e.shape != (n, NUM_HVG):
                    _fail(f"{split}.post_pert_expr shape {e.shape}, expected ({n}, {NUM_HVG})")
                    ok = False
                elif not np.isfinite(e).all():
                    _fail(f"{split}.post_pert_expr contains non-finite values"); ok = False
                else:
                    _ok(f"{split}.post_pert_expr: finite, shape ({n}, {NUM_HVG})")

    # ctrl
    ctrl = d.get("ctrl", {})
    if "tokens" in ctrl:
        t = np.asarray(ctrl["tokens"])
        if t.ndim != 3 or t.shape[1:] != (SEQ_LEN, 3):
            _fail(f"ctrl.tokens shape {t.shape}, expected (N, {SEQ_LEN}, 3)"); ok = False
        else:
            _ok(f"ctrl.tokens: shape (N={t.shape[0]}, {SEQ_LEN}, 3)")
    if "expr" in ctrl:
        e = np.asarray(ctrl["expr"])
        if e.ndim != 2 or e.shape[1] != NUM_HVG:
            _fail(f"ctrl.expr shape {e.shape}, expected (N, {NUM_HVG})"); ok = False
        elif not np.isfinite(e).all():
            _fail("ctrl.expr contains non-finite values"); ok = False
        else:
            _ok(f"ctrl.expr: finite, shape ({e.shape[0]}, {NUM_HVG})")

    # disjoint check
    sets = {}
    for k in ("train", "val", "test_seen", "test_unseen"):
        if k in d and "cell_id" in d[k]:
            sets[k] = set(map(str, np.asarray(d[k]["cell_id"]).tolist()))
    overlap_found = False
    keys = sorted(sets)
    for i, a in enumerate(keys):
        for b in keys[i+1:]:
            inter = sets[a] & sets[b]
            if inter:
                _fail(f"cell_id overlap between {a} and {b}: {len(inter)} shared")
                ok = False
                overlap_found = True
    if sets and not overlap_found:
        _ok("split cell_ids are mutually disjoint")

    return ok


def check_part2(path: Path) -> bool:
    print(f"\n=== Part 2: {path.name} ===")
    if not path.exists():
        _fail(f"file not found: {path}")
        return False
    try:
        with open(path, "rb") as f:
            d = pickle.load(f)
    except Exception as e:
        _fail(f"pickle load failed: {e}")
        return False
    _ok("file loads")

    ok = True
    if not isinstance(d, dict) or not {"test_seen", "test_unseen"} <= set(d):
        _fail(f"top-level keys {sorted(d) if isinstance(d, dict) else type(d)}; "
              "expected at least 'test_seen' and 'test_unseen'")
        return False
    _ok("has 'test_seen' and 'test_unseen' keys")

    for split in ("test_seen", "test_unseen"):
        sub = d[split]
        if not isinstance(sub, dict) or len(sub) == 0:
            _fail(f"{split} is empty or not a dict"); ok = False; continue
        bad_shape = 0
        bad_finite = 0
        for v in sub.values():
            arr = np.asarray(v)
            if arr.shape != (NUM_HVG,):
                bad_shape += 1
            elif not np.isfinite(arr).all():
                bad_finite += 1
        if bad_shape:
            _fail(f"{split}: {bad_shape}/{len(sub)} predictions wrong shape (expect ({NUM_HVG},))")
            ok = False
        if bad_finite:
            _fail(f"{split}: {bad_finite}/{len(sub)} predictions contain non-finite values")
            ok = False
        if not bad_shape and not bad_finite:
            _ok(f"{split}: {len(sub)} predictions, all shape ({NUM_HVG},) and finite")
    return ok


def main() -> None:
    ap = argparse.ArgumentParser(description="Self-check your HW3 submission format")
    ap.add_argument("--name", required=True, help="student_name used in your pkl filenames")
    args = ap.parse_args()
    name = args.name
    r1 = check_part1(Path(f"{name}_part1_processed.pkl"))
    r2 = check_part2(Path(f"{name}_part2_predictions.pkl"))
    print()
    print(f"SUMMARY: part1={'PASS' if r1 else 'FAIL'}  part2={'PASS' if r2 else 'FAIL'}")
    sys.exit(0 if (r1 and r2) else 1)


if __name__ == "__main__":
    main()
