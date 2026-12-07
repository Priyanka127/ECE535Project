# Shashwat Singh eye gaze handoff

This package contains the gaze-only identification experiment for the EC-ENG 535/635 project Privacy and Behavioral Analysis of Mixed-Reality Sensor Data.

## Send to Priyanka

Send this entire ZIP. Priyanka needs the Python modules and pinned requirements under outputs/eye-gaze, RUN_INSTRUCTIONS.md, the feature tables and provenance manifest under work, and the result files under outputs/eye-gaze/model-comparison.

Use comparison.csv for the comparison scripts. It contains accuracy and macro-F1 at window and recording level. Use selection.json and round1_validation.csv to inspect model selection. The paired predictions under work/gaze-improved support checking which recordings changed.

The integrated gaze run should reproduce the 60-person Round 1 to Round 3 split and display the comparison figure. The included feature tables allow local model evaluation without downloading the gaze recordings. Full preprocessing reproduction requires the publisher download described in RUN_INSTRUCTIONS.md.

## Send to Anaika

Send this same ZIP and point Anaika to these report files.

- outputs/eye-gaze/Eye-gaze methodology and results.docx contains the formatted report contribution, editable table, embedded figure, dataset links, and limitations.
- outputs/eye-gaze/model-comparison/comparison.png is the standalone report figure.
- outputs/eye-gaze/model-comparison/comparison.csv contains the numeric results.
- outputs/eye-gaze/model-comparison/README.md explains the model comparison.
- outputs/eye-gaze/Eye-gaze methodology and results.md provides the editable text alternative.

Merge the eye-gaze contribution into the experimental methods and individual results sections. Retain the limitations concerning the previously examined test cohort, correlated observations, cohort selection, and simultaneous changes to features and classifier. Update Figure 1 and Table 1 numbering when merging into the team report.

## Results to communicate

Both models trained on the same 120 Round 1 recordings and were evaluated on the same 120 Round 3 recordings from 60 known participants. Recording accuracy increased from 6.67% (8/120) to 29.17% (35/120), an increase of 22.50 percentage points. Recording macro-F1 increased from 0.0418 to 0.2362. Window accuracy increased from 6.04% to 20.10%.

The revised configuration was selected by holding out each Round 1 session in turn. Its 45.00% Round 1 score is the model-selection score. The Round 3 comparison is exploratory, with the original test result known before the revision was developed.

This eye-gaze report contribution is ready for team review. Shashwat's cross-modality evaluation and presentation conclusions still depend on the other analysis owners' results and Priyanka's integrated comparison.

## Package contents

The package contains code, requirements, saved results, plots, report text, the Word document, derived feature tables, pseudonymous predictions, and a source manifest. Full gaze recordings can be retrieved from the publisher using the supplied downloader.

GazeBaseVR v2 is provided by Dillon Lohr, Samantha Aziz, Lee Friedman, and Oleg V. Komogortsev under CC BY 4.0. The feature tables are derived from its random-saccade recordings using the included scripts. The derivation retains timestamps and cyclopean gaze only before feature extraction. No claim of author endorsement is made.

Dataset and license https://doi.org/10.6084/m9.figshare.21308391.v2
Data descriptor https://doi.org/10.1038/s41597-023-02075-5

SHA256SUMS.json records the hash of every package file except the manifest itself. A ZIP CRC integrity check can be performed with python -m zipfile -t followed by the path to the ZIP.
