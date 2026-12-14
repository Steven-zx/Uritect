# Class balancing in Uritect's ten reagent-pad classifiers

**Square-root inverse-frequency voting improved recognition of underrepresented reagent levels in grouped development evaluation.** Across 130 photographs, it recovered 49 more of the 373 minority-class readings, while losing 64 correct classifications among 927 modal-class readings. The reduction in disparity warrants independent evaluation. The loss of scan coverage and the errors at individual analyte thresholds argue for retaining the current application model.

## Cohort and paired comparison

The experiment addressed the visual classification stage of Uritect 1.5.20+38. Its ten separate distance-weighted k-nearest-neighbor models use normalized hue, saturation and value from localized pads. Depending on the analyte, the fitted transform scales HSV directly or represents hue on a circle before scaling. Labels are the semiquantitative levels in `pipeline/semiquant_schema.py`. Downstream Bayesian UTI interpretation and renal rules use these readings and have separate validation requirements.

The October 11 direction-verified study contained 565 events, with 453 development and 112 previously inspected confirmation events. That study explored square-root vote weighting, augmentation and feature changes together. The October 14 expanded search also tested class priors alongside neighbor, geometry and feature choices. Its baseline scored 78.77% per reading and 10.00% for an entire strip. The present paired comparison isolates class weighting using its archived validation population and baseline recipe. Historical references are the October 11 improvement report, October 14 expanded search plan and current release manifest at repository revision d027e99.

The archived cohort loader links available numeric identity aliases across batches and excludes known confirmation identities. It provides 235 eligible original development events for baseline fitting and a separate pool of 140 geometry-passing or recovered runtime-feature records. The 130 label-matched target photographs in that pool span 66 inferred groups. Each target received one out-of-fold prediction per analyte. The original three deterministic GroupKFold partitions excluded all target-fold groups from the original training pool, leaving 167, 159 and 169 training photographs respectively. Every arm used the same reference labels, target features, training observations, neighbor counts, distance metrics, scaling and fold assignment. The runner checks image and known participant-token separation, target order, and all 1,300 baseline predictions against the original archive. Baseline vote confidence also matched within numerical tolerance. No confirmation outcome was scored.

## Training distributions and intervention

For each analyte and training fold, let n be the number of photographs carrying a given reference level. Multiply that level's distance-weighted neighbor vote by n raised to the power of minus gamma, then renormalize the local votes. The fixed exponents were 0 (baseline), 0.5 (square-root inverse) and 1 (full inverse). Both candidate arms were reported without tuning an exponent or selecting analyte-specific winners on these folds. This small fixed comparison reuses the archived evaluation without repeating the earlier feature search.

| Analyte | Most frequent training level and range of photo counts | Examples of lower-support levels and counts across folds |
|---|---|---|
| Leukocytes | Neg, 89–99 | Moderate 125, 4–8. Large 500, 0–2 |
| Nitrite | Neg, 159–167 | Positive, 0–2 |
| Urobilinogen | 3.2, 132–138 | 16, 27–32 |
| Protein | Neg, 140–156 | Trace, 11–15. 0.3, 0–2. ≥20.0, 0–4 |
| pH | 5.0, 105–111 | 7.5, 0–1. 8.5, 2–4 |
| Blood | Neg, 140–148 | Small 25, 0–2. Large 200, 2–4 |
| Specific gravity | 1.025 or 1.030 depending on fold | 1.005, 8–13 |
| Ketone | Neg, 109–118 | Trace 0.5, 49–57 |
| Bilirubin | Neg, 88–99 | Moderate 50, 2–4 |
| Glucose | Neg, 145–157 | 30 ++ and 60 +++, each 0–2 |

Weighting preserves the number of observations. Its effective class share is proportional to n raised to the power of (1 − gamma) across observed training levels. In fold 1, protein had 156 negative and 11 trace readings. Their original 93.4% and 6.6% shares became 79.0% and 21.0% under square-root weighting and 50% each under full weighting. All other protein levels had zero training support in that fold. Effective shares describe the global weighting scheme. A class still needs a representative among a query's nearest neighbors to receive any vote. The fold-level table includes every schema level, raw counts, original and effective shares and validation counts. [Training distributions](training_distributions.csv)

Weighting preserves the existing neighbor geometry and all observed color variation. Duplicating rare captures through oversampling could allow one specimen to occupy multiple neighbor slots. Undersampling would discard examples of common-level variation. Color augmentation would require evidence that transformed pads retain the reference level and would introduce another experimental variable. None of these operations supplies independent specimens for an absent class.

## Results

| Metric | Baseline | Square-root inverse | Full inverse |
|---|---:|---:|---:|
| Reading accuracy | 78.77% | 77.62% | 71.38% |
| Macro F1 | 0.449 | 0.520 | 0.503 |
| Weighted F1 | 0.757 | 0.774 | 0.735 |
| Balanced accuracy | 44.72% | 53.16% | 55.49% |
| Minority-class recall | 41.55% | 54.69% | 62.73% |
| Modal-class recall | 93.74% | 86.84% | 74.87% |
| Modal minus minority recall gap | 52.19 pp | 32.15 pp | 12.13 pp |
| Strips with all ten levels correct | 13/130 | 14/130 | 8/130 |
| Strips passing the existing feature-stage gate | 41/130 | 15/130 | 16/130 |
| Entirely correct among passing strips | 6/41 | 2/15 | 0/16 |

Macro F1 and balanced accuracy average equally across reference-supported levels within each analyte, then equally across analytes. Weighted F1 weights levels by reference support within each analyte before the ten-analyte average. Minority-class recall pools the 373 readings whose reference level was less frequent than the most common level in that analyte's training fold, including levels absent from training. The other 927 readings define modal-class recall. This pooled minority measure gives more influence to levels occurring more often. Individual class metrics show the rarer outcomes. Precision and recall with undefined denominators are blank in the CSV. A supported but never correctly predicted level receives F1 of zero.

![Per-analyte macro F1 and pooled recall and accuracy](balancing_comparison.png)

Square-root weighting narrowed the recall gap by **20.04 percentage points**. A paired percentile bootstrap of 66 inferred groups, with 2,000 draws and all readings from each sampled group kept together, placed the reduction at **15.99–24.14 points** (95% interval). Minority recall increased by 13.14 points (9.35–17.16). Modal recall fell by 6.90 points (4.85–9.07), while reading accuracy changed by −1.15 points (−3.14 to +1.02). These intervals describe the fixed out-of-fold predictions, conditional on the models and inferred identities. They exclude uncertainty from refitting models or drawing new sites.

Full inverse weighting produced the narrowest gap, but modal recall fell by 18.88 points and 96 fewer readings were correct overall. Square-root weighting improved macro F1 for eight analytes. Nitrite was unchanged and bilirubin fell slightly. For pH, macro F1 rose from 0.355 to 0.545 while accuracy fell from 73.85% to 72.31%. For specific gravity, macro F1 rose from 0.493 to 0.615 and accuracy rose from 58.46% to 64.62%. [All analyte metrics](analyte_metrics.csv)

Some differences matter more than the pooled scores suggest. All arms missed both nitrite-positive targets despite 98.46% nitrite accuracy. At the protein threshold of 0.3 or higher, all arms missed all six reference-positive readings. False positives at that threshold rose from zero to two with square-root weighting and seven with full weighting. For glucose at any nonnegative level, square-root weighting recovered one additional reference-positive reading (7/11 versus 6/11) and introduced 12 false positives among 119 negatives. Per-class precision, recall, F1 and supporting-group counts are provided for every level. The JSON includes every confusion matrix in schema order (rows are reference, columns predicted), one-versus-rest counts, threshold sensitivities and specificities, and Cohen's kappa. [Class metrics](class_metrics.csv) · [Matrices, threshold results and configuration](results.json)

## Interpretation and recommendation

**Retain the current release. Carry square-root weighting forward as a research candidate.** It improved minority recognition and macro F1, with mixed analyte-specific effects. Full inverse weighting transferred too many errors to common classes. Neither arm met the earlier project's expectation that supported threshold sensitivity and specificity should hold up alongside aggregate metrics. At the archived feature-stage gate (all ten vote confidences at least 0.55 and all within support), coverage fell sharply. Weighting changes the scale of vote confidence. The gate figures measure offline feature-stage acceptance on already localized strips. Actual device retakes require end-to-end measurement.

Changing the influence of training-class frequency changed the observed disparity on these folds. This experiment cannot apportion the remaining errors among reference uncertainty, color overlap, capture conditions, localization, or site differences. Minority support sometimes came from very few inferred identities, repeated photographs can overweight a specimen, and some schema levels were entirely absent. Comparisons condition on geometry-passing or recovered captures and a repeatedly inspected development cohort. They do not establish demographic fairness, disease accuracy or prospective clinical performance.

For independent validation, collect new, identity-verified specimens with adjudicated references for missing and sparse levels, especially nitrite-positive and protein at or above 0.3. Lock the weighting recipe and any confidence calibration using development data. On a separate prospectively enrolled cohort with natural prevalence, measure per-level errors, threshold sensitivity and specificity, and end-to-end accepted-scan accuracy and coverage. Any deployment decision requires an agreed acceptable trade-off for those endpoints.

## Reproduction

Run from the repository root with the existing private local feature and evaluation archives available. Supply a new output directory on each run. The evaluator writes aggregate results only. The second command uses the local Python installation with Matplotlib 3.10.8. The numerical run used Python 3.12.1, NumPy 2.4.3, SciPy 1.17.1 and scikit-learn 1.8.0, with deterministic grouped folds, single-threaded neighbor fitting and bootstrap seed 20261214. A second execution reproduced all four numerical result files byte for byte.

~~~powershell
.\.venv\Scripts\python.exe pipeline/evaluate_class_balancing.py --out tmp/class_balancing_replica
python pipeline/plot_class_balancing.py tmp/class_balancing_replica
~~~

The results JSON records model and archive SHA-256 digests, all ten frozen recipes, weighting exponents and runtime versions. The deployed model, original datasets and historical experiments were read only.
