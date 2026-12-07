# Eye-gaze methodology and results

## Methodology

### Dataset and identification task

We investigated whether gaze dynamics could identify a participant across recording rounds using GazeBaseVR version 2. The dataset contains eye-tracking recordings collected in a virtual-reality headset and is publicly available under a Creative Commons Attribution 4.0 license. We used timestamps and cyclopean horizontal and vertical gaze angles from the random-saccade task. Timestamps are expressed in milliseconds and gaze angles in degrees of visual angle. The nominal sampling rate is 250 Hz. [GazeBaseVR dataset](https://doi.org/10.6084/m9.figshare.21308391.v2) · [Data descriptor](https://doi.org/10.1038/s41597-023-02075-5)

Our cohort included all 60 participants in the downloaded archive with both sessions available in each of Rounds 1 and 3 for this task. Each participant contributed four recordings, producing 240 recordings in total. Both Round 1 sessions supplied training data, and both Round 3 sessions supplied evaluation data. The resulting identification problem had 60 known classes. Participant identifiers from filenames provided the class labels. Session and round identifiers determined the split. The predictive inputs were gaze-derived features, with demographic attributes, stimulus coordinates, and eye-center positions excluded.

### Preprocessing and feature extraction

We verified each reduced local recording against its saved SHA-256 manifest before feature extraction. We divided the first 80 seconds of each recording into eight nonoverlapping 10-second windows. A window was retained when it contained at least 2,000 samples with both gaze angles present and at least 1,999 valid adjacent sample pairs. Adjacent pairs required valid angles at both endpoints and a measured time interval between 1 and 12 ms. These rules excluded three training windows and retained 957 Round 1 training windows and 960 Round 3 evaluation windows. All 240 recordings contributed retained windows.

The baseline represented each window with 12 features. These comprised the standard deviation and interquartile range of horizontal and vertical gaze angles, five quantiles of angular speed, the fraction of valid pairwise speeds exceeding 30 degrees per second, and the 95th percentile of absolute horizontal and vertical coordinate speed. Angular speed was calculated from the angle between consecutive gaze-direction unit vectors divided by their measured elapsed time.

For the revised model, we added 99 features, producing a 111-feature representation before training-based column filtering. Eighty-four features described horizontal, vertical, and radial coordinate-speed quantiles at lags of 1, 3, 8, and 20 samples. Each lagged interval was required to contain valid consecutive sample pairs throughout. These quantiles were transformed using log(1 + value).

The remaining 15 features summarized candidate saccades. We applied a fixed 40 degrees-per-second threshold to a two-sample gaze-coordinate velocity estimate and retained events lasting 12–160 ms with amplitudes of 2–45 degrees. Features described event rate, amplitude, peak speed, duration, peak-speed-to-amplitude ratio, and the log–log amplitude–peak-speed relationship. Event summaries were treated as missing when fewer than three candidate events were detected. This threshold-based event extraction was implemented for the experiment, and its event labels were not independently annotated or validated.

### Models and validation

The baseline was a nearest-centroid classifier. Feature means and standard deviations were fitted using Round 1, followed by computation of one centroid per participant. A window was assigned the participant with the smallest squared Euclidean distance in standardized feature space. Recording-level identification averaged these distances across the retained windows before selecting the closest participant.

We selected the revised model through two session-held-out folds within Round 1. The first fold trained on session 1 and evaluated session 2, and the second reversed those roles. We compared 40 configurations across five feature groups, regularized centroid classifiers, and radial-basis-function (RBF) kernel ridge classifiers. Selection used mean recording-level top-1 accuracy across the two folds. Missing feature values were replaced with training medians, columns with no finite training values were removed, and feature scaling was fitted separately on each fold's training session.

The selected configuration used the combined feature group and RBF kernel ridge regression on one-hot participant labels, with ridge penalty 0.1. The kernel was exp(−squared_distance / (2d)), where d is the number of retained standardized features. Its mean Round 1 validation accuracy was 45.00%, comprising 48.33% in one direction and 41.67% in the other. We then refitted this configuration on both Round 1 sessions. For Round 3, recording-level predictions averaged the window class scores and selected the highest-scoring identity. These scores were used for ranking classes and were not calibrated identity probabilities.

Both models were evaluated on the same 120 Round 3 recordings and 960 windows. We reported top-1 accuracy and macro-F1, with macro-F1 calculated as the unweighted mean of the 60 class-specific F1 scores. Uniform guessing among the known identities has an expected accuracy of 1/60, or 1.67%.

## Results

The revised model achieved **29.17% recording-level accuracy**, compared with **6.67%** for the baseline. This represents an increase of **22.50 percentage points**, from 8 to 35 correctly identified recordings out of 120. Recording-level macro-F1 increased from 0.0418 to 0.2362. Window-level accuracy increased from 6.04% to 20.10%, and window-level macro-F1 increased from 0.0506 to 0.1841.

| Evaluation measure | Nearest-centroid baseline | Revised RBF kernel ridge model |
|---|---:|---:|
| Recording top-1 accuracy | 6.67% (8/120) | 29.17% (35/120) |
| Recording macro-F1 | 0.0418 | 0.2362 |
| 10-second window top-1 accuracy | 6.04% (58/960) | 20.10% (193/960) |
| 10-second window macro-F1 | 0.0506 | 0.1841 |

![Comparison of baseline and revised gaze identification accuracy](model-comparison/comparison.png)

*Figure 1. Gaze-only identification accuracy for the same 60 known participants, with training on Round 1 and evaluation on Round 3. The original nearest-centroid model uses 12 window features, and the revised model combines the original and added motion features with an RBF kernel ridge classifier selected within Round 1. Recording-level decisions aggregate up to eight 10-second windows from the first 80 seconds of each recording. The dashed line indicates expected uniform-guessing accuracy of 1.67%.*

A paired comparison showed that the revised model correctly identified 31 recordings missed by the baseline and missed four recordings the baseline correctly identified. The net increase was 27 correct recording predictions. The comparison reproduced all 120 original recording predictions, and a second execution reproduced the saved comparison metrics and figure byte-for-byte.

These descriptive results indicate that gaze-derived features retained information associated with participant identity across these recording rounds. The selected representation and classifier captured more of that information than the original centroid approach on this cohort. The revised model still misidentified 85 of 120 recordings.

## Limitations and privacy interpretation

**Restricted setting and cohort.** Evaluation used one prescribed task in a single public VR dataset and included only participants available in both selected rounds. Cohort selection therefore depended on longitudinal availability. Performance under other activities, devices, populations, or mixed-reality environments remains unmeasured.

**Known-identity evaluation.** Every evaluated participant had enrollment data in Round 1. The model's decision rule always selected one of those 60 identities. Unknown-person rejection, verification error rates, and identification of previously unenrolled users were outside this experiment.

**Correlated evaluation units.** Windows from the same recording and recordings from the same participant are correlated. The 960 windows therefore provide repeated measurements of 60 people. We report point estimates, and statistical significance and uncertainty intervals have not been established.

**Development history and validation scope.** The baseline Round 3 result was already known when the revised experiment was developed. Candidate ranking and parameter selection for the revised model used Round 1 session-held-out validation. Round 3 results describe an exploratory comparison on a previously examined test cohort. The 45.00% Round 1 score was also used for model selection, so it should be interpreted alongside the separate 29.17% cross-round result.

**Joint changes to representation and classifier.** The revised experiment changed both the features and the classifier. Their separate contributions to the improvement require a controlled ablation evaluated under a further agreed protocol. The feature summaries may also reflect calibration, headset fit, or sensor characteristics alongside individual eye-movement behavior.

**Event extraction and observation duration.** Candidate saccade events came from fixed velocity and duration rules with no independent event annotations. Recording-level predictions used up to 80 seconds of gaze. Performance for shorter observations or other event-detection settings was not evaluated.

The experiment demonstrates an association between gaze-derived measurements and identity labels within this closed-set cohort. It supports treating gaze data as potentially identifying information when an observer has enrollment data and comparable recordings. Inferences about attention, health, personality, or other behavioral attributes require their own labels and evaluation. This experiment measured user identification.
