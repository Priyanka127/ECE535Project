# Comparative evaluation and privacy implications

The team tested closed-set participant identification from gaze, head position, full-body skeletons, and hand skeletons. Each experiment tested people whose labels were represented in training. The table reports top-1 accuracy and the expected accuracy of uniformly guessing an enrolled identity.

| Study and dataset | People | Evaluation unit and split | Accuracy | Chance |
|---|---:|---|---:|---:|
| Eye gaze, GazeBaseVR | 60 | Recording, Round 1 to Round 3 | 29.17% (35/120) | 1.67% |
| Eye gaze, GazeBaseVR | 60 | 10-second window, same round split | 20.10% (193/960) | 1.67% |
| Head motion, Roma Tre | 20 | 5-second window, Stroop to mental arithmetic | 13.75% (55/400) | 5.00% |
| Body pose and movement, UTD-MHAD | 8 | Recording, held-out repetition of known actions | 100.00% (213/213) | 12.50% |
| Body pose and movement, UTD-MHAD | 8 | Recording, held-out actions | 44.21% (84/190) | 12.50% |
| Hand pose and movement, DHG-14/28 | 20 | Recording, held-out repetition of known gestures | 59.11% (331/560) | 5.00% |
| Hand pose and movement, DHG-14/28 | 20 | Recording, held-out gestures | 23.125% (185/800) | 5.00% |

The gaze comparison uses the same 120 test recordings for both models. Recording accuracy increased from 6.67% to 29.17%, a gain of 22.50 percentage points. The revised configuration was selected using the two sessions in Round 1, then evaluated on Round 3. The earlier baseline result was already known when the revision was developed, so this remains an exploratory comparison. The feature set and classifier both changed, and the experiment does not isolate their contributions.

The hand and body results fell when the held-out set contained new gestures or actions. Those splits also changed the train and test recordings, so the differences describe performance under different protocols. Relative body proportions alone achieved 93.02% balanced accuracy in Liz's primary body split. Hand bone proportions alone achieved 35.54% top-1 accuracy in Anaika's primary split. These diagnostics suggest that removing position and overall scale can leave identifying shape information. The gaze experiment also leaves open whether headset fit or calibration contributes to identification.

Together, the studies show why removing explicit identifiers may leave a privacy risk when an observer has labeled examples for the same people. The studies use different cohorts, devices, tasks, durations, and scoring units, so the results do not establish a sensor ranking. Repeated observations from the same person are correlated. Testing unseen participants, new devices, and additional tasks would clarify generalizability. The team measured identity prediction, with wider behavioral inference outside these reported experiments.

## Sources

- [Liz's head and body analyses](https://github.com/Priyanka127/ECE535Project/tree/6309cef945c27d058a191aae1e18ff4929f07651/liz-head-body)
- [Anaika's hand gesture analysis](https://github.com/Priyanka127/ECE535Project/tree/6309cef945c27d058a191aae1e18ff4929f07651/anaika-hand-gesture)
- [Gaze comparison CSV](model-comparison/comparison.csv)
- [Combined demo](https://github.com/Priyanka127/ECE535Project/blob/6309cef945c27d058a191aae1e18ff4929f07651/run_combined_demo.py) uses balanced accuracy for the head/body rows and top-1 accuracy for gaze/hand. The table above consistently uses top-1 accuracy. The most visible difference is 44.38% balanced accuracy versus 44.21% top-1 accuracy for held-out body actions.
