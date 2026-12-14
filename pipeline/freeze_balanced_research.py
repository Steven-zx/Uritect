"""Calibrate the research scan gate and freeze a development-only balanced model."""
import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.model_selection import GroupKFold

from build_training_support_policy import build_policy
from evaluate_legacy_expansion import MODEL, export_spec, tokens, trained_predict
from exhaustive_color_features import OUT, development_records
from freeze_production_semiquant import _make_model
from audit_legacy_dataset import file_digest
from semiquant_schema import ANALYTE_ORDER

VERSION = "direction_verified_experimental_balanced_dev_20261214"
GRID = np.arange(45, 76) / 100


def predict(train, val, specs):
    assert not ({r["evaluation_group"] for r in train} & {r["evaluation_group"] for r in val})
    assert tokens(train).isdisjoint(tokens(val))
    assert not ({r["image_sha256"] for r in train} & {r["image_sha256"] for r in val})
    probabilities, predictions, plain, baseline_prediction, support = [], [], [], [], []
    for ai, a in enumerate(ANALYTE_ORDER):
        s = specs[a]
        x = [r["features"][ai] for r in train]
        y = [r["labels"][a] for r in train]
        model = _make_model(min(s["k"], len(y)), s["metric"], s["feature_transform"]).fit(x, y)
        v = model.predict_proba([r["features"][ai] for r in val])
        freq = Counter(y)
        weighted = v / np.sqrt([freq[c] for c in model.classes_])
        weighted /= weighted.sum(axis=1, keepdims=True)
        predictions.append(model.classes_[weighted.argmax(axis=1)])
        probabilities.append(weighted.max(axis=1))
        base, conf, supported = trained_predict(train, val, s, ai)
        baseline_prediction.append(base)
        plain.append(conf)
        support.append(supported)
    truth = np.array([[r["labels"][a] for a in ANALYTE_ORDER] for r in val])
    return dict(score=np.min(probabilities, axis=0), support=np.all(support, axis=0),
                correct=np.all(np.array(predictions).T == truth, axis=1),
                base_score=np.min(plain, axis=0),
                base_correct=np.all(np.array(baseline_prediction).T == truth, axis=1))


def folds(rows):
    groups = [r["evaluation_group"] for r in rows]
    for _, idx in GroupKFold(3).split(rows, groups=groups):
        yield [rows[i] for i in idx]


def exclude(rows, held):
    groups = {r["evaluation_group"] for r in held}
    return [r for r in rows if r["evaluation_group"] not in groups]


def combine(parts):
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}


def select(d):
    target = sum(d["support"] & (d["base_score"] >= .55))
    # Outcomes play no part in matching coverage. Break ties conservatively.
    return float(min(GRID, key=lambda t: (abs(int(sum(d["support"] & (d["score"] >= t))) - target), -t)))


def evaluate(d, threshold, baseline=False):
    passed = d["support"] & (d["base_score" if baseline else "score"] >= threshold)
    correct = d["base_correct" if baseline else "correct"]
    return dict(scans=len(passed), accepted=int(passed.sum()), accepted_correct=int((passed & correct).sum()),
                all_ten_correct=int(correct.sum()))


def run(out):
    if out.exists():
        raise FileExistsError(out)
    pool, indices, original = development_records(recovered=True)
    validation = [pool[i] for i in indices]
    model = json.loads(MODEL.read_text())
    specs = model["analytes"]
    outer, thresholds, fold_results = [], [], []
    for val in folds(validation):
        available = exclude(original, val)
        inner = [predict(exclude(available, held), held, specs) for held in folds(exclude(validation, val))]
        cutoff = select(combine(inner))
        d = predict(available, val, specs)
        outer.append(d)
        thresholds.extend([cutoff] * len(val))
        fold_results.append(dict(cutoff=cutoff, **evaluate(d, cutoff)))
    d = combine(outer)
    cutoff = select(d)
    baseline = evaluate(d, .55, True)
    archived = json.loads((OUT / "expanded_search/RESULTS.json").read_text())["whole_scan"]["baseline"]
    assert baseline["accepted"] == archived["feature_stage_accepted"]
    assert baseline["all_ten_correct"] == round(archived["all_ten_accuracy"] * len(validation))
    for ai, a in enumerate(ANALYTE_ORDER):
        spec = export_spec(original, specs[a], ai)
        counts = Counter(spec["train_labels"])
        spec["class_vote_weights"] = {k: 1 / np.sqrt(n) for k, n in sorted(counts.items())}
        spec["source_metadata"] = dict(model_version=VERSION, n_samples=len(original),
            n_levels=len(counts), trained_on="eligible original development records", vote_exponent=0.5)
        specs[a] = spec
    model["model_version"] = VERSION
    model["abstain_policy"]["threshold"] = cutoff
    model["pad_order_verification"]["training_features"] = "Direction-verified original development events, confirmation identities excluded"
    model_bytes = (json.dumps(model, separators=(",", ":"), allow_nan=False) + "\n").encode()
    policy = build_policy(model_bytes)
    out.mkdir(parents=True)
    (out / "model.json").write_bytes(model_bytes)
    (out / "support.json").write_bytes(json.dumps(policy, indent=2).encode())
    result = dict(frozen_cutoff=cutoff, grid=GRID.tolist(), training_events=len(original),
        target_groups=len({r["evaluation_group"] for r in validation}), basal=baseline,
        uncalibrated=evaluate(d, .55), nested=evaluate(d, np.array(thresholds)), folds=fold_results,
        fitted_cutoff_apparent=evaluate(d, cutoff),
        support_sha256=file_digest(out / "support.json"), model_sha256=policy["model_sha256"],
        baseline_model_sha256=file_digest(MODEL), independent_validation="pending",
        objective="Closest to baseline supported scan coverage on inner out-of-fold predictions; highest cutoff breaks ties.")
    (out / "calibration.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
