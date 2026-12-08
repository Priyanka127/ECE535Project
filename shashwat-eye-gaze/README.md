# Gaze-only identification across recording rounds

## Dataset and inputs

This pilot uses **GazeBaseVR v2**, a public CC BY 4.0 dataset from Dillon Lohr, Samantha Aziz, Lee Friedman, and Oleg V. Komogortsev. The authors recorded gaze with an eye-tracking-enabled HTC Vive at a nominal 250 Hz. The source archive contains 5,020 recordings from 407 participants across multiple tasks and rounds.

- [Dataset and license on Figshare](https://doi.org/10.6084/m9.figshare.21308391.v2)
- [Data descriptor and column definitions](https://doi.org/10.1038/s41597-023-02075-5)

From the publisher’s ZIP directory, the downloader selects every pseudonymous participant with two Random Saccade (RAN) recordings in each of Rounds 1 and 3. This gives 60 participants and 240 recordings. It reads and CRC-checks the selected ZIP members and saves only the timestamp in milliseconds and cyclopean horizontal and vertical gaze angles in degrees. The local source manifest preserves member paths, ZIP CRCs, and SHA-256 hashes of the reduced files. Participant and session labels come from the filename. The participant-details workbook, stimulus positions, and eye-center coordinates are outside the experiment inputs.

## Protocol

1. Use eight nonoverlapping 10-second windows from the first 80 seconds of each recording. Keep a window if it has at least 2,000 rows with both gaze angles and at least 1,999 adjacent valid pairs with timestamp intervals of 1–12 ms. The rule leaves 957 training and 960 test windows. Three training windows were excluded. All 240 recordings contribute.
2. Extract 12 features covering horizontal and vertical gaze dispersion, angular speed quantiles, and the fraction of speeds exceeding 30 degrees per second. Angular speed uses the angle between consecutive unit rays divided by the measured time interval. Feature extraction pools samples only within their own windows.
3. Fit the feature mean, standard deviation, and one centroid per participant using Round 1 only. Predict the known participant with the smallest standardized squared Euclidean distance in Round 3. At recording level, average the distances from the retained windows before choosing the identity.
4. Report top-1 accuracy and macro-F1 at window and recording level. The uniform baseline is the analytic expectation of 1/60. The majority baseline predicts the most frequently represented training label and breaks ties by numeric label order.

| Unit | Test units | Uniform chance | Training majority | Nearest centroid | Centroid macro-F1 |
|---|---:|---:|---:|---:|---:|
| 10-second window | 960 | 1.67% | 1.67% | 6.04% (58/960) | 0.0506 |
| Recording | 120 | 1.67% | 1.67% | 6.67% (8/120) | 0.0418 |

This is a fixed-task, same-dataset pilot with a known roster and two held-out recordings per participant. The point estimates exceed the two baseline accuracies, while most recordings are misidentified. The windows and sessions within a participant are correlated, and the pilot makes no statistical-significance claim. The protocol cannot establish performance on unfamiliar devices, activities, or identities. Participant enrollment in both rounds determines the cohort, which limits representativeness. The features can reflect hardware fit or calibration in addition to gaze behavior.

## Reproduce locally

From the root of this repository, run the PowerShell commands below with Python 3.11. The dataset step uses HTTP range reads against the official Figshare archive and can be skipped when the local source manifest and CSVs are already present.

~~~powershell
python -m venv shashwat-eye-gaze/.work/gaze-env
& ./shashwat-eye-gaze/.work/gaze-env/Scripts/python.exe -m pip install -r shashwat-eye-gaze/requirements.txt
& ./shashwat-eye-gaze/.work/gaze-env/Scripts/python.exe shashwat-eye-gaze/fetch_gazebasevr.py shashwat-eye-gaze/.work/gazebasevr-ran
& ./shashwat-eye-gaze/.work/gaze-env/Scripts/python.exe shashwat-eye-gaze/preprocess_gaze.py shashwat-eye-gaze/.work/gazebasevr-ran shashwat-eye-gaze/.work/gaze-pilot
& ./shashwat-eye-gaze/.work/gaze-env/Scripts/python.exe -B shashwat-eye-gaze/evaluate_gaze.py shashwat-eye-gaze/.work/gaze-pilot/gaze_features.csv shashwat-eye-gaze
Copy-Item shashwat-eye-gaze/.work/gaze-pilot/quality.json shashwat-eye-gaze/quality.json
~~~

The result files are `metrics.csv`, `accuracy.png`, and `quality.json`. The local work directory contains the reduced source data, provenance manifest, feature table, and per-recording predictions. The run uses NumPy for the classifier. It has no dependency on the mixed-reality team repository or on a headset.

## Team integration

See [the comparative report section](Comparative%20evaluation.md) for the head, body, gaze, and hand findings, and [slide 3 copy](Slide%203%20copy.md) for the presentation wording. The existing Word report covers the gaze experiment. The comparative section is supplied as a separate Markdown file for the combined report.

From the team repository root, install the existing handoff requirements and run the combined demo. Use the Python environment with the requirements installed.

~~~powershell
python -m pip install -r eye-gaze-handoff/outputs/eye-gaze/requirements.txt
python -X utf8 run_combined_demo.py
~~~

The demo evaluates gaze using the precomputed feature table in the existing eye-gaze-handoff folder and reads the published result CSVs for the other analyses. It writes the gaze comparison outputs inside eye-gaze-handoff/work/reproduced-comparison.
