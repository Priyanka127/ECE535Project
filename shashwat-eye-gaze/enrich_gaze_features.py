"""Add gaze-motion features for the exact windows accepted by the pilot."""
import argparse
from collections import defaultdict
import csv
from pathlib import Path

import numpy as np

from preprocess_gaze import FEATURES, KEYS, WINDOW_MS, load_recording

LAGS = (1, 3, 8, 20)
QUANTILES = (10, 25, 50, 75, 90, 95, 99)
SACCADE_MEASURES = ("amplitude", "peak_speed", "duration", "speed_amplitude_ratio")
SACCADE_QUANTILES = (25, 50, 75)
MOTION_FEATURES = tuple(
    f"lag{lag}_{axis}_speed_p{q}"
    for lag in LAGS for axis in ("x", "y", "radial") for q in QUANTILES
)
EVENT_FEATURES = (
    "saccades_per_second", "saccade_main_sequence_slope", "saccade_speed_at_10_deg",
    *(f"saccade_{metric}_p{q}" for q in SACCADE_QUANTILES for metric in SACCADE_MEASURES),
)
EXTENDED_FEATURES = MOTION_FEATURES + EVENT_FEATURES


def wrapped_delta(start, end):
    return (end - start + 180) % 360 - 180


def motion_features(t, angles, valid_step):
    # The cumulative count identifies lags with no invalid samples or timing gaps.
    broken = np.r_[0, np.cumsum(~valid_step)]
    motion = []
    for lag in LAGS:
        usable = broken[lag:] == broken[:-lag]
        delta = wrapped_delta(angles[:-lag][usable], angles[lag:][usable])
        seconds = (t[lag:][usable] - t[:-lag][usable]) / 1000
        speed = np.abs(delta) / seconds[:, None]
        for values in (speed[:, 0], speed[:, 1], np.linalg.norm(speed, axis=1)):
            motion.extend(np.log1p(np.percentile(values, QUANTILES)) if values.size
                          else np.full(len(QUANTILES), np.nan))
    return motion


def saccade_features(t, angles, valid_step):
    # Detect candidate movements with short-lag velocity and a fixed threshold.
    # Require the full interval to contain valid consecutive pairs.
    step = np.full(t.size, np.nan)
    usable = valid_step[:-1] & valid_step[1:]
    middle = np.flatnonzero(usable) + 1
    delta = wrapped_delta(angles[middle - 1], angles[middle + 1])
    step[middle] = np.linalg.norm(delta, axis=1) / ((t[middle + 1] - t[middle - 1]) / 1000)
    above_threshold = step >= 40
    transitions = np.diff(np.r_[False, above_threshold, False].astype(int))
    starts = np.flatnonzero(transitions == 1)
    stops = np.flatnonzero(transitions == -1)
    events = []
    for start, stop in zip(starts, stops, strict=True):
        if stop - start < 3 or stop >= t.size:
            continue
        amplitude = np.linalg.norm(wrapped_delta(angles[start - 1], angles[stop]))
        duration = t[stop] - t[start - 1]
        if 2 <= amplitude <= 45 and 12 <= duration <= 160:
            peak = np.max(step[start:stop])
            events.append((amplitude, peak, duration, peak / amplitude))

    if len(events) < 3:
        return [len(events) / 10, *([np.nan] * (len(EVENT_FEATURES) - 1))]
    values = np.asarray(events)
    log_amplitude, log_peak = np.log(values[:, :2]).T
    centered = log_amplitude - log_amplitude.mean()
    variation = np.dot(centered, centered)
    slope = np.dot(centered, log_peak - log_peak.mean()) / variation if variation > 0.01 else np.nan
    peak_at_ten = log_peak.mean() + slope * (np.log(10) - log_amplitude.mean())
    return [len(events) / 10, slope, peak_at_ten,
            *np.log1p(np.percentile(values, SACCADE_QUANTILES, axis=0)).ravel()]


def describe_window(t, angles):
    valid = np.isfinite(angles).all(axis=1)
    elapsed = np.diff(t)
    valid_step = valid[:-1] & valid[1:] & (elapsed >= 1) & (elapsed <= 12)
    return [*motion_features(t, angles, valid_step), *saccade_features(t, angles, valid_step)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("pilot_features", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.parent.mkdir(parents=True, exist_ok=True)

    windows = defaultdict(list)
    with args.pilot_features.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            windows[row["recording"]].append(row)
    with (args.source / "source_manifest.csv").open(newline="", encoding="utf-8") as handle:
        manifest = list(csv.DictReader(handle))
    if set(windows) != {row["local_file"] for row in manifest} or len(windows) != len(manifest):
        raise ValueError("The source manifest and pilot feature table describe different recordings.")

    fieldnames = (*KEYS, *FEATURES, *EXTENDED_FEATURES)
    count = 0
    with args.destination.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for item in manifest:
            recording, time, angles = load_recording(args.source, item)
            for row in windows[recording[-1]]:
                if tuple(row[key] for key in KEYS[:-1]) != tuple(map(str, recording)):
                    raise ValueError(f"Pilot metadata differs from source: {recording[-1]}")
                start = int(row["window_start_ms"])
                left, right = time.searchsorted([start, start + WINDOW_MS])
                values = describe_window(time[left:right], angles[left:right])
                writer.writerow(row | dict(zip(EXTENDED_FEATURES, values, strict=True)))
                count += 1
    print(f"Enriched {count} pilot windows in {len(windows)} recordings.")


if __name__ == "__main__":
    main()
