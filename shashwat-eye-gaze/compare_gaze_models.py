"""Select a gaze model within Round 1 and compare both models on Round 3."""
import argparse
import csv
from dataclasses import asdict, dataclass
from itertools import product
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np

from enrich_gaze_features import EVENT_FEATURES, EXTENDED_FEATURES, MOTION_FEATURES
from evaluate_gaze import aggregate_recordings, classification_scores
from preprocess_gaze import FEATURES

FEATURE_SETS = {
    "pilot": FEATURES,
    "multiscale": MOTION_FEATURES,
    "saccades": EVENT_FEATURES,
    "dynamics": EXTENDED_FEATURES,
    "combined": FEATURES + EXTENDED_FEATURES,
}


@dataclass(frozen=True)
class Model:
    features: str
    family: str
    parameter: float
    kernel_width: float = 0.0


BASELINE = Model("pilot", "centroid", 1.0)


def pairwise_squared(a, b):
    distance = (a * a).sum(axis=1)[:, None] + (b * b).sum(axis=1) - 2 * a @ b.T
    return np.maximum(distance, 0)


def matrices(train, target, columns):
    train_x, target_x = [
        np.array([[float(row[key]) for key in columns] for row in rows])
        for rows in (train, target)
    ]
    usable = np.isfinite(train_x).any(axis=0)
    train_x, target_x = train_x[:, usable], target_x[:, usable]
    train_x[~np.isfinite(train_x)] = np.nan
    medians = np.nanmedian(train_x, axis=0)
    train_x = np.where(np.isfinite(train_x), train_x, medians)
    target_x = np.where(np.isfinite(target_x), target_x, medians)
    mean = train_x.mean(axis=0)
    scale = train_x.std(axis=0)
    scale[scale == 0] = 1
    return (train_x - mean) / scale, (target_x - mean) / scale


def score_model(model, train, target):
    source, test = matrices(train, target, FEATURE_SETS[model.features])
    labels = np.array([int(row["participant"]) for row in train])
    classes, label_index = np.unique(labels, return_inverse=True)
    if model.family == "centroid":
        centers = np.array([source[labels == label].mean(axis=0) for label in classes])
        if model.parameter == 1.0:
            # Preserve the original distance calculation for the pilot comparator.
            return classes, -np.sum((test[:, None, :] - centers[None, :, :]) ** 2, axis=2)
        residuals = source - centers[label_index]
        covariance = residuals.T @ residuals / len(source)
        identity = np.eye(source.shape[1])
        pooled = (1 - model.parameter) * covariance + model.parameter * identity
        factor = np.linalg.cholesky(pooled)
        test = np.linalg.solve(factor, test.T).T
        centers = np.linalg.solve(factor, centers.T).T
        return classes, -pairwise_squared(test, centers)

    # RBF kernel ridge on one-hot training identities. Width is in units of
    # mean squared distance per feature, so it scales across feature sets.
    denominator = source.shape[1] * model.kernel_width
    train_k = np.exp(-pairwise_squared(source, source) / denominator)
    train_k.flat[::len(train_k) + 1] += model.parameter
    coefficients = np.linalg.solve(train_k, np.eye(len(classes))[label_index])
    test_k = np.exp(-pairwise_squared(test, source) / denominator)
    return classes, test_k @ coefficients


def recording_predictions(train, target, model):
    classes, scores = score_model(model, train, target)
    names, truth, pooled = aggregate_recordings(target, scores)
    return classes, scores, names, truth, classes[pooled.argmax(axis=1)]


def select_model(train):
    centroid = [Model(group, "centroid", weight)
                for group, weight in product(FEATURE_SETS, (1.0, 0.5, 0.2, 0.05))]
    kernel = [Model(group, "rbf_ridge", penalty, width)
              for group, penalty, width in product(FEATURE_SETS, (0.1, 1.0), (0.5, 2.0))]
    sessions = [[row for row in train if row["session"] == session] for session in ("1", "2")]
    results = []
    for candidate in centroid + kernel:
        folds = []
        for source, target in (sessions, sessions[::-1]):
            _, _, _, truth, predicted = recording_predictions(source, target, candidate)
            folds.append(float(np.mean(truth == predicted)))
        results.append((candidate, *folds, np.mean(folds)))
    # Stable sort breaks ties in the fixed order above, favoring the centroid.
    return sorted(results, key=lambda row: -row[-1])


def compare_models(train, test, chosen):
    data = []
    window_truth = np.array([int(row["participant"]) for row in test])
    for name, model in (("pilot_centroid", BASELINE), ("selected_model", chosen)):
        classes, scores, names, truth, predicted = recording_predictions(train, test, model)
        for level, actual, assigned in (
            ("window", window_truth, classes[scores.argmax(axis=1)]),
            ("recording", truth, predicted),
        ):
            accuracy, macro_f1 = classification_scores(actual, assigned, classes)
            data.append({
                "model": name, "level": level, "n_test": len(actual), "n_participants": len(classes),
                "correct": int(np.count_nonzero(actual == assigned)),
                "top1_accuracy": float(accuracy), "macro_f1": float(macro_f1),
            })
        yield data[-2:], names, truth, predicted


def graph(output, metrics):
    fig, ax = plt.subplots(figsize=(7, 4), layout="constrained")
    labels = ("10-second window", "Recording")
    for name, legend, offset, color in (
        ("pilot_centroid", "Original centroid", -0.18, "#64748b"),
        ("selected_model", "Selected model", 0.18, "#156965"),
    ):
        values = [row["top1_accuracy"] for row in metrics if row["model"] == name]
        bars = ax.bar(np.arange(2) + offset, values, width=0.33, color=color, label=legend)
        ax.bar_label(bars, labels=[f"{value:.2%}" for value in values], padding=4)
    ax.axhline(1 / metrics[0]["n_participants"], linestyle="--", color="#9a5c29", label="Uniform chance")
    ax.set_ylim(0, max(row["top1_accuracy"] for row in metrics) * 1.35 + 0.025)
    ax.set_xticks(range(2), labels)
    ax.yaxis.set_major_formatter(PercentFormatter(xmax=1))
    ax.set_ylabel("Top-1 identification accuracy")
    ax.set_title("Gaze identification on identical Round 3 recordings", loc="left")
    ax.legend(frameon=False, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(output, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("features", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with args.features.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    train = [row for row in rows if row["round"] == "1"]
    test = [row for row in rows if row["round"] == "3"]
    roster = {row["participant"] for row in train}
    if len(roster) != 60 or roster != {row["participant"] for row in test}:
        raise ValueError("The original 60-person roster is required in each round.")
    windows = {(row["recording"], row["window_start_ms"]) for row in rows}
    if (len(windows) != len(rows) or len(train) != 957 or len(test) != 960
            or any(len({row["recording"] for row in split}) != 120 for split in (train, test))):
        raise ValueError("Expected the original, unique pilot recordings and windows.")

    validation = select_model(train)
    selected, _, _, within_round_accuracy = validation[0]
    with (args.output / "round1_validation.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(("features", "family", "parameter", "kernel_width",
                         "train_s1_test_s2", "train_s2_test_s1", "mean_recording_accuracy"))
        writer.writerows([*asdict(model).values(), fold1, fold2, mean]
                         for model, fold1, fold2, mean in validation)
    print(f"Round 1 selection: {selected}, held-session accuracy={within_round_accuracy:.2%}", flush=True)

    origin, revised = compare_models(train, test, selected)
    pilot_metrics, names, truth, original_prediction = origin
    new_metrics, new_names, new_truth, new_prediction = revised
    if names != new_names or not np.array_equal(truth, new_truth):
        raise RuntimeError("The models returned different test sets.")
    if [row["correct"] for row in pilot_metrics] != [58, 8]:
        raise RuntimeError("Original pilot model failed to reproduce the published counts.")
    original_correct, new_correct = truth == original_prediction, truth == new_prediction
    results = {
        "selected_model": asdict(selected),
        "round1_validation_recording_accuracy": float(within_round_accuracy),
        "round3_additional_correct_recordings": int(new_correct.sum() - original_correct.sum()),
        "round3_correct_only_with_selected_model": int(np.count_nonzero(new_correct & ~original_correct)),
        "round3_correct_only_with_original_model": int(np.count_nonzero(original_correct & ~new_correct)),
    }
    (args.output / "selection.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    metrics = pilot_metrics + new_metrics
    with (args.output / "comparison.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(metrics[0]))
        writer.writeheader()
        writer.writerows(metrics)
    with (args.features.parent / "paired_recording_predictions.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.writer(handle)
        writer.writerow(("recording", "true_participant", "original_prediction", "selected_prediction"))
        writer.writerows(zip(names, truth, original_prediction, new_prediction, strict=True))
    graph(args.output / "comparison.png", metrics)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
