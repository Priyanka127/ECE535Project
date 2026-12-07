"""Train on GazeBaseVR Round 1 and identify the same labels in Round 3."""
import argparse
from collections import defaultdict
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np
from preprocess_gaze import FEATURES

def aggregate_recordings(rows, distances):
    recordings = defaultdict(list)
    subjects = {}
    for row, distance in zip(rows, distances, strict=True):
        name = row["recording"]
        recordings[name].append(distance)
        subjects[name] = int(row["participant"])
    names = list(recordings)
    return (
        names, np.array([subjects[name] for name in names]),
        np.array([np.mean(recordings[name], axis=0) for name in names]),
    )


def classification_scores(truth, predicted, classes):
    per_class_f1 = []
    for label in classes:
        actual = truth == label
        called = predicted == label
        correct = np.count_nonzero(actual & called)
        per_class_f1.append(2 * correct / (actual.sum() + called.sum()))
    return np.mean(truth == predicted), np.mean(per_class_f1)


def metrics_for_level(level, truth, distances, classes, majority):
    predicted = classes[np.argmin(distances, axis=1)]
    majority_prediction = np.full(truth.shape, majority)
    scores = [
        ("uniform chance (expected)", 1 / len(classes), ""),
        ("training majority", *classification_scores(truth, majority_prediction, classes)),
        ("nearest centroid", *classification_scores(truth, predicted, classes)),
    ]
    return [(level, model, len(truth), len(classes), accuracy, f1) for model, accuracy, f1 in scores]


def plot_accuracy(path, metrics):
    # Uniform chance provides a common analytic baseline at both levels.
    values = [metrics[2][4], metrics[5][4]]
    baseline = metrics[0][4]
    fig, ax = plt.subplots(figsize=(7.2, 4.2), layout="constrained")
    bars = ax.bar(
        ["10-second windows", "Per recording"], values, color="#156965", width=0.5,
        label="Nearest centroid",
    )
    ax.bar_label(bars, labels=[f"{value:.1%}" for value in values], padding=5, fontweight="bold")
    ax.axhline(baseline, color="#a65c1b", ls="--", label=f"Uniform chance ({baseline:.2%})")
    ax.set_ylim(0, min(1.1, max(values + [baseline]) * 1.3 + 0.05))
    ax.yaxis.set_major_formatter(PercentFormatter(xmax=1, decimals=0))
    ax.set_ylabel("Top-1 identification accuracy")
    ax.set_title(f"Gaze-only identification across VR recording rounds\n"
                 f"GazeBaseVR random saccades | {metrics[0][3]} known participants", loc="left")
    ax.legend(loc="upper left", frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("features", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with args.features.open(newline="", encoding="utf-8") as source:
        rows = list(csv.DictReader(source))

    train = [row for row in rows if row["round"] == "1"]
    test = [row for row in rows if row["round"] == "3"]
    train_records = {row["recording"] for row in train}
    test_records = {row["recording"] for row in test}
    window_keys = {(row["recording"], row["window_start_ms"]) for row in rows}
    if not train or not test or len(train) + len(test) != len(rows) or train_records & test_records:
        raise ValueError("Expected nonempty, disjoint Round 1 and Round 3 recording sets.")
    if len(window_keys) != len(rows):
        raise ValueError("Duplicated windows in feature table.")

    sessions = defaultdict(set)
    for row in rows:
        sessions[row["participant"]].add((row["round"], row["session"]))
    expected = {("1", "1"), ("1", "2"), ("3", "1"), ("3", "2")}
    if len(sessions) < 2 or any(recordings != expected for recordings in sessions.values()):
        raise ValueError("Each participant must have both sessions in each round.")

    x_train = np.array([[float(row[name]) for name in FEATURES] for row in train])
    x_test = np.array([[float(row[name]) for name in FEATURES] for row in test])
    y_train = np.array([int(row["participant"]) for row in train])
    y_test = np.array([int(row["participant"]) for row in test])

    classes, counts = np.unique(y_train, return_counts=True)
    majority = classes[np.argmax(counts)]
    mean = x_train.mean(axis=0)
    scale = x_train.std(axis=0)
    scale[scale == 0] = 1
    standardized_train = (x_train - mean) / scale
    standardized_test = (x_test - mean) / scale
    centroids = np.array([standardized_train[y_train == label].mean(axis=0) for label in classes])
    distances = np.sum((standardized_test[:, None, :] - centroids[None, :, :]) ** 2, axis=2)
    names, recording_truth, recording_distances = aggregate_recordings(test, distances)
    metrics = [
        *metrics_for_level("window", y_test, distances, classes, majority),
        *metrics_for_level("recording", recording_truth, recording_distances, classes, majority),
    ]

    with (args.output / "metrics.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(("level", "model", "n_test", "n_participants", "top1_accuracy", "macro_f1"))
        writer.writerows(metrics)
    with (args.features.parent / "test_recording_predictions.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.writer(handle)
        writer.writerow(("recording", "true_participant", "predicted_participant"))
        writer.writerows(zip(names, recording_truth, classes[recording_distances.argmin(axis=1)], strict=True))
    plot_accuracy(args.output / "accuracy.png", metrics)

    print(f"Train: {len(train_records)} recordings, {len(train)} windows")
    print(f"Test:  {len(test_records)} recordings, {len(test)} windows")
    for level, model, count, _, accuracy, f1 in metrics:
        print(f"{level:9} {model:26} n={count:4} accuracy={accuracy:.2%} macro-F1={f1}")


if __name__ == "__main__":
    main()
