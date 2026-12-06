# Eye-gaze model comparison

The original nearest-centroid model and the selected model were evaluated on the same 60 GazeBaseVR participants and the same 120 Round 3 random-saccade recordings. Both trained on the same 120 Round 1 recordings. The comparison reproduces the original 120 recording predictions exactly. Each recording contributes up to eight nonoverlapping 10-second windows from its first 80 seconds.

| Round 3 evaluation | Original nearest centroid | Selected RBF kernel ridge |
|---|---:|---:|
| Recording top-1 accuracy | 6.67% (8/120) | 29.17% (35/120) |
| Recording macro-F1 | 0.0418 | 0.2362 |
| Window top-1 accuracy | 6.04% (58/960) | 20.10% (193/960) |
| Window macro-F1 | 0.0506 | 0.1841 |

Recording accuracy increased by **22.50 percentage points**. The selected model correctly identified 31 recordings the original missed, and missed 4 that the original identified. Uniform chance among 60 known identities is 1.67%.

## Changes and model selection

- Added 84 motion features covering angular-coordinate speed quantiles at 1, 3, 8, and 20 sample lags, plus 15 features covering candidate saccade rates, amplitudes, peak speeds, durations, and the relationship between amplitude and peak speed. Lags cannot cross invalid samples or timing gaps. Candidate saccades are velocity-threshold events from the gaze stream. Their biological labels were not independently validated.
- Compared 40 combinations of feature sets, covariance-regularized centroids, and RBF kernel ridge models. Candidate selection used only Round 1: fit on session 1 and predict session 2, then reverse the roles. Each fold fitted the missing-value medians and feature scaling from its training session.
- Selected by mean top-1 recording accuracy across the two Round 1 folds. The selected model used the 12 original features plus the 99 new features, with ridge penalty 0.1 and kernel denominator equal to twice the number of retained features. Its Round 1 validation accuracy was 45.00%. This is a model-selection score.
- Refit the selected model on both Round 1 sessions. It averages window class scores within each Round 3 recording to produce the recording prediction. The original centroid averages squared distances over the same windows.

This is closed-set identification for one VR device and one prescribed task. Test recordings and windows are clustered by participant. The comparison reports descriptive performance on this cohort. Motion features may capture headset fit, calibration, or eye-tracking characteristics alongside behavior.

## Reproduce locally

The commands assume the pilot data and feature table already exist. See the [pilot instructions](../README.md) to recreate those inputs.

~~~powershell
& ./shashwat-eye-gaze/.work/gaze-env/Scripts/python.exe -B shashwat-eye-gaze/enrich_gaze_features.py shashwat-eye-gaze/.work/gazebasevr-ran shashwat-eye-gaze/.work/gaze-pilot/gaze_features.csv shashwat-eye-gaze/.work/gaze-improved/gaze_features.csv
& ./shashwat-eye-gaze/.work/gaze-env/Scripts/python.exe -B shashwat-eye-gaze/compare_gaze_models.py shashwat-eye-gaze/.work/gaze-improved/gaze_features.csv shashwat-eye-gaze/model-comparison
~~~

The result folder contains the comparison CSV and chart, the full Round 1 validation table, and the selected configuration with paired outcome counts. The intermediate features and pseudonymous predictions are in the local work directory.
