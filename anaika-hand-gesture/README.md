# Anaika's hand gesture contribution

ECE 535 mixed reality privacy project. Prepared for Shashwat and the team, November 30, 2026.

This folder contains one participant-identification study on 3D hand-skeleton sequences, its metrics, figures, code, dataset information and limitations. **These are first-run results.** No settings were tuned on the test data, but the team has not yet confirmed them as final.

On 20 enrolled participants, a fixed random forest identified the person from a complete recording with **59.1% accuracy (331 of 560 test recordings; uniform chance 5%)** when trained on four repetitions of each gesture and tested on a fifth. When whole gestures were held out, accuracy fell to **23.1%**. A diagnostic using only 20 hand-bone proportions reached 35.5% and 27.4% on the two splits, so static hand shape carries identity information. These percentages come from a different dataset, sensor, class count and scoring unit than Liz's head and body studies and cannot establish a head-versus-hand sensing effect.

## Files

| Need | File |
|---|---|
| Metrics table | `gesture_identification_metrics.csv` |
| Code that produced everything | `gesture_identification.py` |
| Predictions for the primary test recordings | `gesture_primary_predictions.csv` |
| Which recording was train or test under each split | `gesture_split_manifest.csv` |
| Run configuration, software versions, per-participant recall, input zip hash | `gesture_run_manifest.json` |
| Figures (PNG and PDF) | `gesture_01_mean_hand_pose`, `gesture_02_identification_accuracy`, `gesture_03_primary_confusion_matrix` |

## Dataset and citation

DHG-14/28 (Dynamic Hand Gesture 14/28), De Smedt, Wannous and Vandeborre, University of Lille / IMT Lille Douai. Recorded with an Intel RealSense short-range depth camera. Each recording is a sequence of 22 3D hand joints (wrist, palm, and four joints per finger).

Citations (confirm the preferred one on the dataset's official page):

- Q. De Smedt, H. Wannous, J.-P. Vandeborre, J. Guerry, B. Le Saux and D. Filliat, *3D Hand Gesture Recognition Using a Depth and Skeletal Dataset*, Eurographics Workshop on 3D Object Retrieval (3DOR), 2017.
- Q. De Smedt, H. Wannous and J.-P. Vandeborre, *Heterogeneous hand gesture recognition using 3D dynamic skeletal data*, Computer Vision and Image Understanding 181:60-72, 2019.

**Access.** The official page (www-rech.telecom-lille.fr/DHGdataset) did not open when we tried it and may require registration. The data used here came from a Kaggle copy (kaggle.com/datasets/team15/dhg-dataset). We did not compare it with the original files. Its structure matches the published description exactly: 2,800 recordings, 20 participants, 14 gestures, two finger configurations (one finger or whole hand), five repetitions each, and no missing or duplicate recording. Only the 3D skeleton files (`skeleton_world.txt`) were used. Depth images and 2D skeletons were not.

**Inputs.** For each frame, 22 joints x (x, y, z) = 66 values. 2,800 recordings, 225,715 frames in total. Recordings have 26 to 280 frames (median 75). The frame rate is not stated in the files we have, so durations are given in frames. Coordinate units are the dataset's own and are not asserted here. No participant demographics are reported here.

**The original study** concerns gesture recognition. This project repurposes the same recordings to ask who performed the gesture.

## Preprocessing, model and evaluation

Each complete recording is one example (the gesture-trimming frame indices in `informations_troncage_sequences.txt` were not used, so idle frames before and after the gesture are included).

**Normalisation.** Joints are centred on the palm joint in every frame and divided by the recording's median wrist-to-palm distance. This removes where the hand is in the camera view and overall hand scale. It keeps hand orientation, finger shape and relative proportions.

**Feature sets**, all computed from the same recordings and splits:

| Feature set | Features | What it contains |
|---|---|---|
| Hand pose + movement | 357 | For each of 21 non-palm joints: mean, standard deviation, interquartile range and range of each coordinate (12), plus median and 90th-percentile frame-to-frame step length and per-axis step standard deviation (5) |
| Finger movement only | 105 | Only the 5 movement summaries per joint, no static position summaries |
| Fingertips only | 85 | The same 17 summaries for the 5 fingertips |
| Palm trajectory only | 17 | Motion of the palm itself (its path relative to the first frame, scaled by hand size), i.e. where and how the whole hand moved |
| Bone proportions only (diagnostic) | 20 | Median length of 20 hand bones in wrist-to-palm units, so no movement and no position |

Participant ID, gesture, finger configuration, repetition number, filename and recording length are never used as predictors.

**Model.** One fixed random forest: 300 trees, minimum leaf size 2, square-root feature selection, balanced subsampling, seed 535. No hyperparameter search. This matches the configuration in Liz's body study.

**Splits** (all 20 participants appear in both train and test; each recording gets one prediction):

- **Primary: held-out repetition.** Repetitions 1-4 train (2,240 recordings), repetition 5 tests (560). Every gesture and finger setting appears in both.
- **Exploratory: held-out gestures.** Gestures 1-10 train (2,000 recordings), gestures 11-14 test (800). The classifier never saw those four gestures from anyone.

**Sanity check.** Training the primary model on shuffled participant labels gave exactly 5.0% test accuracy, as chance requires.

## Saved results

Accuracy with a 95% Wilson interval, balanced accuracy and macro F1. Uniform chance is 5% (20 participants).

| Protocol | Features | Train / test | Accuracy [95% CI] | Balanced acc. | Macro F1 |
|---|---|---:|---|---:|---:|
| Held-out repetition 5 (primary) | Hand pose + movement | 2240 / 560 | 59.11% [55.0, 63.1] | 59.11% | 0.586 |
| Held-out repetition 5 (primary) | Finger movement only | 2240 / 560 | 25.36% [21.9, 29.1] | 25.36% | 0.243 |
| Held-out repetition 5 (primary) | Fingertips only | 2240 / 560 | 55.71% [51.6, 59.8] | 55.71% | 0.550 |
| Held-out repetition 5 (primary) | Palm trajectory only | 2240 / 560 | 40.54% [36.6, 44.7] | 40.54% | 0.400 |
| Held-out repetition 5 (primary) | Bone proportions only (diagnostic) | 2240 / 560 | 35.54% [31.7, 39.6] | 35.54% | 0.343 |
| Held-out gestures 11-14 (exploratory) | Hand pose + movement | 2000 / 800 | 23.12% [20.3, 26.2] | 23.12% | 0.211 |
| Held-out gestures 11-14 (exploratory) | Finger movement only | 2000 / 800 | 11.75% [9.7, 14.2] | 11.75% | 0.086 |
| Held-out gestures 11-14 (exploratory) | Fingertips only | 2000 / 800 | 22.75% [20.0, 25.8] | 22.75% | 0.202 |
| Held-out gestures 11-14 (exploratory) | Palm trajectory only | 2000 / 800 | 14.75% [12.5, 17.4] | 14.75% | 0.113 |
| Held-out gestures 11-14 (exploratory) | Bone proportions only (diagnostic) | 2000 / 800 | 27.37% [24.4, 30.6] | 27.37% | 0.265 |

Per-participant recall in the primary run ranges from 25% (participant 17) to 79% (participant 19); see the manifest. The confusion matrix (Figure G3) shows errors are spread across many participants rather than concentrated in one pair.

## Interpretation

- Hand pose and movement together carry clear identity information within a session. Performance is well above chance but far from perfect, unlike the body skeleton study.
- Fingertip features alone nearly match the full set (55.7% vs 59.1%), so most of the signal is in where the fingertips are relative to the palm.
- Movement of the fingers alone is much weaker than static pose plus movement. How the whole hand moves (palm trajectory, 17 features) is more identifying than the finger motion summaries.
- The proportions-only diagnostic (20 features) scores higher than the 357 pose-and-movement features on the held-out gesture split (27.4% vs 23.1%). Part of what looks like behavioural identification is therefore static hand shape and how the tracker fits it, as Liz found with body proportions. The diagnostic did not change or tune any other model.
- Dropping to 23% when whole gestures are held out suggests the classifier relies partly on how each person performs particular gestures, not only on a gesture-independent hand signature.

## Limitations

- **Same-session test.** The five repetitions of a gesture were recorded together, so held-out repetition 5 is not a different-day or different-device test. Nothing here shows identification would survive a new session, a new headset or tracker, or an unenrolled person.
- **Closed set, small cohort.** 20 enrolled participants, and all of them appear in training. The study cannot say how well someone outside the enrolled group could be recognised or rejected.
- **Intervals are optimistic.** The Wilson intervals treat recordings as independent. Recordings from one participant are correlated, so the true uncertainty is wider.
- **Feature sets are not capacity-matched.** They differ in dimension and information, so differences among them are descriptive, not a controlled sensor comparison.
- **Orientation and context.** Normalisation removes position and scale but not hand orientation or camera placement, so some signal may reflect how the camera was set up rather than the hand.
- **Idle frames included.** Recordings were not trimmed to the gesture, so some features reflect resting posture. Using the dataset's trimming indices is a possible follow-up.
- **Laboratory depth camera, gesture-recognition task.** The skeletons come from a RealSense depth camera's hand tracking, not from a headset's hand tracking, and the participants performed prescribed gestures. Correspondence to deployed mixed-reality hand tracking is limited.
- **Source.** Data came from a third-party Kaggle copy and was not compared against the original release.
- **Preliminary.** One run, one random seed. No variance across seeds is reported.

## Figures and report captions

PNG and matching PDF versions are included. Numbering is local to this contribution and can be adjusted in the combined report.

### Figure G1 Average hand shape

![Average hand shape](gesture_01_mean_hand_pose.png)

**Caption:** Average hand skeleton (x-y view) for four participants, after centring on the palm and dividing by wrist-to-palm distance, averaged over all of each participant's recordings. Differences in finger length and spread remain after position and scale are removed. This is an illustration of static shape, not a result.

### Figure G2 Identification accuracy

![Identification accuracy](gesture_02_identification_accuracy.png)

**Caption:** Recording-level accuracy for identifying 20 enrolled participants from DHG-14/28 hand skeletons, comparing five feature sets on identical splits. Left: trained on repetitions 1-4, tested on repetition 5 (2,240 train, 560 test). Right: trained on gestures 1-10, tested on gestures 11-14 (2,000 train, 800 test). Dashed line: 5% uniform chance. Feature dimensions differ between sets. Bone proportions are a diagnostic of static hand shape.

### Figure G3 Primary confusion matrix

![Primary confusion matrix](gesture_03_primary_confusion_matrix.png)

**Caption:** Row-normalised confusion matrix for the primary hand pose and movement classifier on held-out repetition 5. Each row is one participant's 28 test recordings; darker cells mark a larger share predicted as the column participant. 331 of 560 recordings are correctly identified. Errors are spread across many participants.

## Reproducing the analysis

Dependencies: Python 3, NumPy, pandas, scikit-learn, Matplotlib (versions are in the run manifest). Put the extracted `skeleton_world.txt` files in their original `gesture_X/finger_Y/subject_Z/essai_W/` folders, then run:

```
python3 -I gesture_identification.py <folder_with_gesture_folders> <output_folder> [dhg_skeleton_world.zip]
```

The optional third argument only records the input zip's hash in the manifest. A full run takes about a minute on two CPU cores. A combined team demo command and integration interface are not established by this code and need to be agreed with the integration owner.

## Comparison and privacy interpretation

Keep DHG-14/28 separate from Liz's Roma Tre and UTD-MHAD studies in the combined results table. The datasets differ in sensor (RealSense hand tracking vs Kinect body tracking vs headset head position), participants (20, 20, 8), chance level (5%, 5%, 12.5%), task, recording length and scoring unit. The hand study scores a complete recording, as Liz's body study does, whereas her head study scores five-second windows. No direct cross-dataset ranking is supported.

For privacy: within this enrolled cohort, hand-skeleton data contained enough information to pick out a person well above chance, even after position and scale were removed, and hand proportions alone carried part of it. The findings are specific to these data and conditions.

## Remaining handoff items

- Confirm whether this first run is the one to use in the final report or whether more experiments (other seeds, cross-session data, trimmed gestures) are required.
- Insert the selected figures and captions using the combined report's numbering and citation style.
- Agree comparison metrics, prediction unit and demo integration with Priyanka.
- Verify the dataset citation against the official DHG page.
