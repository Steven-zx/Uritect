"""Exercise the production Dart predictor against independent sklearn calculations."""
import argparse
import json
from pathlib import Path
from collections import Counter

import numpy as np
from exhaustive_color_features import development_records
from freeze_production_semiquant import _make_model
from semiquant_schema import ANALYTE_ORDER


def prepare(stage):
    pool, idx, train = development_records(recovered=True)
    refs = [pool[i] for i in idx]
    model = json.loads((stage/"assets/production_semiquant_model.json").read_text())
    # Local test fixtures contain feature vectors, never images or identifiers.
    fixtures = {}
    for ai, a in enumerate(ANALYTE_ORDER):
        s = model["analytes"][a]
        y = [r["labels"][a] for r in train]
        knn = _make_model(s["k"], s["metric"], s["feature_transform"]).fit(
            [r["features"][ai] for r in train], y)
        x = np.array([r["features"][ai] for r in refs])
        p = knn.predict_proba(x) / np.sqrt([Counter(y)[c] for c in knn.classes_])
        p /= p.sum(axis=1, keepdims=True)
        fixtures[a] = dict(x=x.tolist(), level=knn.classes_[p.argmax(axis=1)].tolist(),
                           confidence=p.max(axis=1).tolist())
    (stage/"private_parity.json").write_text(json.dumps(fixtures))
    service = stage/"lib/services/local_scan_analysis_service.dart"
    harness = """import 'package:flutter_test/flutter_test.dart';
""" + service.read_text(encoding="utf-8") + """
void main() {
  test('Frozen weighted votes and support policy match the research export', () {
    final text = File('assets/production_semiquant_model.json').readAsStringSync();
    final model = _ProductionModel.fromText(text);
    TrainingSupportPolicy.fromText(text, File('assets/training_support_policy.json').readAsStringSync());
    final data = jsonDecode(File('private_parity.json').readAsStringSync()) as Map;
    var levelErrors = 0;
    var confidenceErrors = 0;
    for (final a in data.keys.cast<String>()) {
      final d = data[a];
      for (var i = 0; i < d['x'].length; i++) {
        final p = model.predict(a, {a: List<double>.from(d['x'][i])});
        if (p.level != d['level'][i]) levelErrors++;
        if ((p.confidence - d['confidence'][i]).abs() > 1e-6) confidenceErrors++;
      }
    }
    expect([levelErrors, confidenceErrors], [0, 0]);
  });
}
"""
    (service.parent/"balanced_parity_test.dart").write_text(harness, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    prepare(parser.parse_args().stage)
