"""Fixed-recipe paired class-vote ablation on the archived grouped development folds."""
import argparse
import csv
import json
import platform
from pathlib import Path

import numpy as np
import scipy
import sklearn
from sklearn.metrics import f1_score
from sklearn.model_selection import GroupKFold

from audit_legacy_dataset import file_digest
from evaluate_legacy_expansion import MODEL, tokens, whole
from exhaustive_color_features import OUT, development_records
from freeze_production_semiquant import _make_model
from improve_direction_verified_knn import measure
from semiquant_schema import ANALYTE_LEVEL_SCHEMA, ANALYTE_ORDER


ARMS = {"baseline": 0, "sqrt_inverse": 0.5, "inverse": 1}
SEED = 20261214


def table(path, rows):
    with path.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def cluster_intervals(groups, correct, baseline, minority):
    # Keep all ten predictions and every photo of a sampled identity together.
    unique = np.unique(groups)
    draws = np.random.default_rng(SEED).integers(len(unique), size=(2000, len(unique)))
    rates = {}
    for name, mask in [("accuracy", np.ones_like(minority)), ("minority", minority),
                       ("modal", ~minority)]:
        size = np.array([mask[groups == g].sum() for g in unique])
        change = correct.astype(int) - baseline.astype(int)
        change = np.array([(change[groups == g] * mask[groups == g]).sum() for g in unique])
        rates[name] = change[draws].sum(axis=1) / size[draws].sum(axis=1)
    rates["modal_minus_minority_gap"] = rates["modal"] - rates["minority"]
    return {name: np.quantile(values, [.025, .975]).tolist() for name, values in rates.items()}


def run(out):
    if out.exists():
        raise FileExistsError("Choose a new experiment directory")
    pool, targets, original = development_records(recovered=True)
    val = [pool[i] for i in targets]
    groups = np.array([r["evaluation_group"] for r in val])
    truth = np.array([[r["labels"][a] for a in ANALYTE_ORDER] for r in val])
    archive = OUT / "expanded_search" / "PRIVATE_PREDICTIONS.json"
    recorded = json.loads(archive.read_text())
    hashes = [r["image_sha256"] for r in val]
    assert len(set(hashes)) == len(val) and hashes == recorded["hashes"]
    assert groups.tolist() == recorded["groups"] and truth.tolist() == recorded["truth"]
    specs = json.loads(MODEL.read_text())["analytes"]
    prediction = {arm: np.empty_like(truth, dtype=object) for arm in ARMS}
    confidence = {arm: np.empty(truth.shape) for arm in ARMS}
    minority = np.empty(truth.shape, dtype=bool)
    distributions, scores, classes = [], [], []
    for fold, (_, idx) in enumerate(GroupKFold(3).split(val, groups=groups), 1):
        held = set(groups[idx])
        train = [r for r in original if r["evaluation_group"] not in held]
        assert not {r["image_sha256"] for r in train}.intersection(hashes[i] for i in idx)
        assert tokens(train).isdisjoint(tokens([val[i] for i in idx]))
        for ai, analyte in enumerate(ANALYTE_ORDER):
            spec = specs[analyte]
            x = np.array([r["features"][ai] for r in train])
            y = np.array([r["labels"][analyte] for r in train])
            labels, counts = np.unique(y, return_counts=True)
            minority[idx, ai] = ~np.isin(truth[idx, ai], labels[counts == counts.max()])
            model = _make_model(min(spec["k"], len(y)), spec["metric"], spec["feature_transform"])
            model.fit(x, y)
            assert np.array_equal(model.classes_, labels)
            votes = model.predict_proba([val[i]["features"][ai] for i in idx])
            for arm, gamma in ARMS.items():
                weighted = votes / counts**gamma
                weighted /= weighted.sum(axis=1, keepdims=True)
                prediction[arm][idx, ai] = labels[weighted.argmax(axis=1)]
                confidence[arm][idx, ai] = weighted.max(axis=1)
                mass = counts.astype(float)**(1-gamma)
                shares = dict(zip(labels, mass / mass.sum()))
                for label in ANALYTE_LEVEL_SCHEMA[analyte]:
                    distributions.append(dict(fold=fold, analyte=analyte, arm=arm, level=label,
                        train_photos=int(sum(y == label)), train_share=float(np.mean(y == label)),
                        effective_train_share=shares.get(label, 0), validation_photos=int(sum(truth[idx, ai] == label))))
    archived = recorded["arms"]["baseline"]
    assert prediction["baseline"].tolist() == archived["prediction"]
    np.testing.assert_allclose(confidence["baseline"], archived["confidence"], atol=1e-10)
    # Identical neighbor geometry in every arm permits reuse of the archived support gate.
    support = np.array(archived["support"])
    summary, details = {}, {}
    for arm in ARMS:
        pred = prediction[arm]
        details[arm] = {}
        arm_scores = []
        for ai, analyte in enumerate(ANALYTE_ORDER):
            y, p = truth[:, ai], pred[:, ai]
            m = measure(y, p, groups, analyte)
            details[arm][analyte] = m
            score = dict(arm=arm, analyte=analyte, accuracy=m["accuracy"],
                         macro_f1=m["macro_f1_supported_reference_classes"],
                         weighted_f1=f1_score(y, p, average="weighted"), balanced_accuracy=m["macro_sensitivity"])
            scores.append(score)
            arm_scores.append(score)
            for label, v in m["class_metrics"].items():
                tp, fp, fn = v["tp"], v["fp"], v["fn"]
                classes.append(dict(arm=arm, analyte=analyte, level=label, support=tp+fn,
                    supporting_groups=len(set(groups[y == label])), predicted=tp+fp,
                    precision=tp/(tp+fp) if tp+fp else None, recall=v["sensitivity"],
                    f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None))
        correct = pred == truth
        summary[arm] = dict(**whole(truth, pred, confidence[arm], support, .55),
            **{k: np.mean([s[k] for s in arm_scores]) for k in ["macro_f1","weighted_f1","balanced_accuracy"]},
            minority_n=int(minority.sum()), minority_recall=correct[minority].mean(),
            modal_recall=correct[~minority].mean(), gap=correct[~minority].mean()-correct[minority].mean(),
            paired_delta_intervals=cluster_intervals(groups, correct, prediction["baseline"] == truth, minority))
    result = dict(summary=summary, analytes=details, model_sha256=file_digest(MODEL),
        archive_sha256=file_digest(archive), prediction_parity=True, development_training_pool=len(original),
        target_groups=len(set(groups)), exponents=ARMS, bootstrap_seed=SEED,
        recipes={a:{k:s[k] for k in ("k","metric","feature_transform")} for a,s in specs.items()},
        versions=dict(python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__, sklearn=sklearn.__version__))
    out.mkdir(parents=True)
    table(out/"training_distributions.csv", distributions)
    table(out/"analyte_metrics.csv", scores)
    table(out/"class_metrics.csv", classes)
    (out/"results.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    run(parser.parse_args().out)
