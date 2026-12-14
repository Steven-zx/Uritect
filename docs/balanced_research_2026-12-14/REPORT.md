# Balanced research build and cutoff calibration

The research candidate applies square-root inverse-frequency votes to all ten analytes. It uses 235 eligible original development photographs for the final fit. Each analyte retains its original k, distance metric, normalized HSV representation and training-fitted scaler. A fresh distance support policy is bound by SHA-256 to the exact exported model. The candidate model version is `direction_verified_experimental_balanced_dev_20261214`.

## Selecting the scan cutoff

We chose baseline coverage as an engineering comparison target because the previous experiment showed a sharp loss of coverage when the weighted votes used the original 0.55 cutoff. We tested cutoffs from 0.45 to 0.75 in increments of 0.01. For each cutoff we counted the strips for which all ten pad scores passed and all ten colors fell within training support. We selected the count closest to baseline coverage on the same calibration photographs, choosing the higher cutoff for ties. Reference outcomes played no role in this selection. This matches a scan operating point and does not calibrate a probability of correctness.

The three outer folds reused the 130 development photographs from 66 inferred groups. For each outer fold, three inner grouped folds generated out-of-fold calibration scores. Training excluded groups held out at either level, and the evaluator checked identity tokens and photo hashes. Unknown identities remain a limitation. Inner-selected cutoffs of 0.52, 0.50 and 0.54 were applied to the corresponding outer folds. The final cutoff of **0.52** was selected using out-of-fold scores from all 130 photographs, then frozen with the development-trained model.

| Feature-stage comparison | Scans passing / 130 | All ten correct among passing | All ten correct across all scans |
|---|---:|---:|---:|
| Original classifier, fixed 0.55 | 41 (31.5%) | 6/41 (14.6%) | 13/130 |
| Balanced classifier, fixed 0.55 | 15 (11.5%) | 2/15 (13.3%) | 14/130 |
| Balanced classifier, nested cutoff selection | 34 (26.2%) | 5/34 (14.7%) | 14/130 |
| Balanced classifier, final 0.52 fitted on these out-of-fold scores | 34 (26.2%) | 6/34 (17.6%) | 14/130 |

The nested estimate recovered 19 passing scans compared with the uncalibrated balanced classifier. Seven fewer passed than with the baseline. Five entirely correct accepted strips provide too little evidence to establish equivalent accepted-scan accuracy. The final row reuses data that selected 0.52 and is an apparent result. Cutoff selection changes which readings are sent for review. It cannot repair incorrect classifications, including the previously observed misses on both nitrite-positive targets. These estimates condition on successful localization and do not measure camera-to-result retakes. The Android scan gate uses 0.52 for the candidate. Existing timing, provenance, distance support and downstream interpretation checks still apply, including the existing 0.55 per-input threshold for interpretation. [Calibration data](calibration.json) · [Original class-balancing experiment](../class_balancing_2026-12-14/REPORT.md)

## Build and verification

The separately labeled, debug-signed Android package is `ph.edu.wvsu.uritect.balancedresearch`. Staging copies the thesis app into a fresh directory and packages the frozen model and its matching policy there. Both builds can coexist on a device with separate app storage. The Dart predictor reads optional class vote multipliers from the model and normalizes their weighted vote totals. The unweighted path continues to use the original distance-voting convention. A Flutter host-side test exercised the packaged predictor's source on all 1,300 development feature inputs against a freshly fitted Python reference. Every predicted level matched and every confidence difference was within 0.000001. This is implementation parity. The evaluation above uses grouped refits, while this parity check uses the final frozen fit.

## Independent validation

The repository's prospective identity manifest and acceptance contract are templates. No completed independent, adjudicated specimen cohort or approved numerical acceptance limits were found. The previously inspected confirmation events were excluded from training and cutoff calibration. Physical-device performance and independent concordance remain open.

Before prospective scoring, record the two APK hashes, candidate model hash, clinical and statistical reviewers' acceptance limits and required independent specimen counts. Use the same new captures and adjudicated reagent levels for both builds, with participant and specimen identifiers verified against development records. Include all attempted scans and record image-quality rejection, localization failure, support rejection, low-confidence review, partial interpretation eligibility and completion separately. Compare paired per-analyte and per-level confusion counts, minority recall, threshold sensitivity and specificity, overall coverage and accepted all-ten accuracy with participant-group uncertainty. Report missing reference levels and undefined metrics explicitly. Keep a natural-prevalence cohort for coverage and label any separate rare-level enrichment. Retain the thesis release pending these observations.

## Local reproduction

Use a new freeze and staging directory. The local stage includes research model vectors and local parity fixtures and belongs with the project's private research material. The release signing key is unnecessary. From the repository root run the following commands with the project's existing local caches.

~~~powershell
.\.venv\Scripts\python.exe pipeline/freeze_balanced_research.py --out tmp/balanced_freeze_replica
python pipeline/stage_balanced_research.py tmp/balanced_freeze_replica tmp/balanced_app_replica
.\.venv\Scripts\python.exe pipeline/prepare_balanced_parity.py tmp/balanced_app_replica
Set-Location tmp/balanced_app_replica
flutter pub get --offline
flutter test --no-pub --reporter expanded lib/services/balanced_parity_test.dart
Set-Location android
$env:JAVA_HOME = 'C:\Program Files\Android\Android Studio\jbr'
$env:GRADLE_USER_HOME = Join-Path $env:USERPROFILE '.gradle'
.\gradlew.bat --offline assembleDebug --console=plain
~~~

The APK is generated under the staged app's `build/app/outputs/apk/debug/` directory. Debug signatures and build-system metadata can vary between machines. Use the verification receipt for the delivered artifact.
