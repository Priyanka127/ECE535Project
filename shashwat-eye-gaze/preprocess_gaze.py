"""Extract 10-second gaze-motion features from verified GazeBaseVR recordings."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re

import numpy as np

FILENAME = re.compile(r"S_([13])(\d{3})_S([12])_5_RAN\.csv")
WINDOW_MS = 10_000
WINDOWS_PER_RECORDING = 8
MIN_VALID = 2_000  # 80% of expected samples at the nominal 250 Hz
FEATURES = (
    "horizontal_sd_deg", "vertical_sd_deg",
    "horizontal_iqr_deg", "vertical_iqr_deg",
    "speed_median_deg_s", "speed_p75_deg_s", "speed_p90_deg_s",
    "speed_p95_deg_s", "speed_p99_deg_s", "fraction_speed_over_30_deg_s",
    "horizontal_speed_p95_deg_s", "vertical_speed_p95_deg_s",
)
KEYS = ("participant", "round", "session", "recording", "window_start_ms")


def compute_features(t, angles):
    valid = np.isfinite(angles).all(axis=1)
    dt = np.diff(t)
    adjacent = valid[:-1] & valid[1:] & (dt >= 1) & (dt <= 12)
    if np.count_nonzero(valid) < MIN_VALID or np.count_nonzero(adjacent) < MIN_VALID - 1:
        return None

    clean = angles[valid]
    spread = np.std(clean, axis=0)
    q25, q75 = np.percentile(clean, [25, 75], axis=0)
    horizontal, vertical = np.deg2rad(angles).T
    rays = np.column_stack((
        np.sin(horizontal),
        np.cos(horizontal) * np.sin(vertical),
        np.cos(horizontal) * np.cos(vertical),
    ))
    chord = np.linalg.norm(np.diff(rays, axis=0)[adjacent], axis=1)
    elapsed_seconds = dt[adjacent] / 1000
    speed = np.rad2deg(2 * np.arcsin(np.clip(chord / 2, 0, 1))) / elapsed_seconds
    axis_change = (np.diff(angles, axis=0)[adjacent] + 180) % 360 - 180
    axis_speed = np.abs(axis_change) / elapsed_seconds[:, None]
    return [
        *spread, *(q75 - q25), *np.percentile(speed, [50, 75, 90, 95, 99]),
        np.mean(speed > 30), *np.percentile(axis_speed, 95, axis=0),
    ]


def load_recording(source, manifest_row):
    name = manifest_row["local_file"]
    match = FILENAME.fullmatch(name)
    if match is None:
        raise ValueError(f"Unexpected recording name: {name}")
    round_number, participant, session = map(int, match.groups())
    data = (source / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != manifest_row["local_sha256"]:
        raise ValueError(f"File differs from the source manifest: {name}")

    t, x, y = np.genfromtxt(io.BytesIO(data), delimiter=",", names=True, unpack=True)
    if not np.isfinite(t).all() or (np.diff(t) < 0).any():
        raise ValueError(f"Invalid timestamps: {name}")
    return (participant, round_number, session, name), t, np.column_stack((x, y))


def read_recording(source, manifest_row):
    recording, t, angles = load_recording(source, manifest_row)
    offsets = np.arange(WINDOWS_PER_RECORDING + 1) * WINDOW_MS
    positions = np.searchsorted(t, offsets)
    rows = []
    for start, left, right in zip(offsets[:-1], positions[:-1], positions[1:]):
        features = compute_features(t[left:right], angles[left:right])
        if features is not None:
            rows.append([*recording, start, *features])
    if not rows:
        raise ValueError(f"No usable windows in {recording[-1]}")
    return rows, t.size, np.count_nonzero(~np.isfinite(angles).all(axis=1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=True)
    manifest = args.source / "source_manifest.csv"
    with manifest.open(newline="", encoding="utf-8") as handle:
        files = list(csv.DictReader(handle))
    if not files or len({row["local_file"] for row in files}) != len(files):
        raise ValueError("Expected a nonempty manifest with unique recordings.")

    rows = []
    raw_samples = invalid_samples = 0
    for file in files:
        features, samples, invalid = read_recording(args.source, file)
        rows.extend(features)
        raw_samples += samples
        invalid_samples += invalid

    with (args.destination / "gaze_features.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow((*KEYS, *FEATURES))
        writer.writerows(rows)
    quality = {
        "recordings": len(files),
        "participants": len({row[0] for row in rows}),
        "raw_samples": int(raw_samples),
        "raw_samples_missing_either_gaze_angle": int(invalid_samples),
        "window_seconds": WINDOW_MS / 1000,
        "candidate_windows": WINDOWS_PER_RECORDING * len(files),
        "retained_windows": len(rows),
        "excluded_windows": WINDOWS_PER_RECORDING * len(files) - len(rows),
        "manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
    }
    (args.destination / "quality.json").write_text(json.dumps(quality, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(quality, indent=2))


if __name__ == "__main__":
    main()
