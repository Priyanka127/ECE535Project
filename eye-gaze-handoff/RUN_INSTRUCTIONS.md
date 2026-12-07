# Run the eye gaze experiment locally

Extract the ZIP fully, open a terminal inside the extracted eye-gaze-handoff folder, and use Python 3.11. Commands below are for PowerShell. The package preserves the outputs and work directory layout so the original methods notes and scripts remain usable.

## Set up the environment

~~~powershell
python -m venv .venv
& ./.venv/Scripts/python.exe -m pip install -r outputs/eye-gaze/requirements.txt
~~~

The model uses NumPy. Matplotlib creates the comparison figures. RemoteZip supports the optional publisher download. Internet access is required for environment setup and for downloading the source recordings. The feature-based model runs use the included local tables.

## Reproduce both models from the included features

~~~powershell
& ./.venv/Scripts/python.exe -B outputs/eye-gaze/evaluate_gaze.py work/gaze-pilot/gaze_features.csv work/reproduced-baseline
& ./.venv/Scripts/python.exe -B outputs/eye-gaze/compare_gaze_models.py work/gaze-improved/gaze_features.csv work/reproduced-comparison
~~~

Expected baseline recording accuracy is 6.67% (8/120), with 6.04% (58/960) window accuracy. Expected revised recording accuracy is 29.17% (35/120), with 20.10% (193/960) window accuracy. Both commands train on Round 1 and evaluate Round 3. The comparison command selects its configuration using the two Round 1 sessions and checks that the original correct-prediction counts are reproduced.

The comparison output folder contains comparison.csv, comparison.png, round1_validation.csv, and selection.json. The scripts also write predictions beside their input feature tables. The baseline output folder contains metrics.csv and accuracy.png.

## Reproduce from the publisher recordings

The downloader selects the 240 required CSV members from the approximately 2.47 GB GazeBaseVR v2 ZIP using HTTP range requests. It saves reduced n, x, and y CSVs, plus a provenance manifest. The complete archive is larger than the selected transfer.

~~~powershell
& ./.venv/Scripts/python.exe -B outputs/eye-gaze/fetch_gazebasevr.py work/gazebasevr-ran
& ./.venv/Scripts/python.exe -B outputs/eye-gaze/preprocess_gaze.py work/gazebasevr-ran work/rebuilt-pilot
& ./.venv/Scripts/python.exe -B outputs/eye-gaze/enrich_gaze_features.py work/gazebasevr-ran work/rebuilt-pilot/gaze_features.csv work/rebuilt-improved/gaze_features.csv
& ./.venv/Scripts/python.exe -B outputs/eye-gaze/evaluate_gaze.py work/rebuilt-pilot/gaze_features.csv work/rebuilt-baseline-results
& ./.venv/Scripts/python.exe -B outputs/eye-gaze/compare_gaze_models.py work/rebuilt-improved/gaze_features.csv work/rebuilt-comparison-results
~~~

Preprocessing should retain 1,917 windows across 240 recordings from 60 participants, with 957 Round 1 windows and 960 Round 3 windows. Three candidate windows are excluded by the fixed quality rule.

## Result interpretation

This is closed-set identification from a known roster on one VR task and one headset dataset. The 45.00% Round 1 session-validation score selected the revised model. Use the 29.17% Round 3 recording score for the cross-round result. Statistical significance and uncertainty intervals have not been established. The report document contains the complete limitations and dataset citations.
