import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def read_csv(rel_path):
    with open(ROOT / rel_path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def main():
    print("=" * 78)
    print("ECE 535/635: MIXED-REALITY BEHAVIORAL BIOMETRICS — INTEGRATED DEMO")
    print("=" * 78)

    # 1. Load Liz's Head & Body CSVs
    head_rows = read_csv("liz-head-body/head_identification_metrics.csv")
    body_rows = read_csv("liz-head-body/body_identification_metrics.csv")

    # 2. Load Anaika's Hand Gesture CSV
    hand_rows = read_csv("anaika-hand-gesture/gesture_identification_metrics.csv")

    # 3. Run Shashwat's Eye-Gaze Model Comparison Live
    print("\n[1/2] Running live Eye-Gaze cross-session evaluation (Round 1 -> Round 3)...")
    gaze_dir = ROOT / "eye-gaze-handoff"
    cmd = [
        sys.executable,
        "-B",
        str(gaze_dir / "outputs/eye-gaze/compare_gaze_models.py"),
        str(gaze_dir / "work/gaze-improved/gaze_features.csv"),
        str(gaze_dir / "work/reproduced-comparison"),
    ]
    proc = subprocess.run(cmd, cwd=gaze_dir, capture_output=True, text=True, check=True)
    for line in proc.stdout.splitlines():
        if line.startswith("Round 1 selection:"):
            print(f"      {line}")

    gaze_rows = read_csv("eye-gaze-handoff/work/reproduced-comparison/comparison.csv")

    # Extract key metrics
    head_scwt_ma = next(r for r in head_rows if r["direction"] == "SCWT → MA" and "Motion only" in r["feature_set"])
    head_ma_scwt = next(r for r in head_rows if r["direction"] == "MA → SCWT" and "absolute position" in r["feature_set"])
    body_seen = next(r for r in body_rows if "trial 4" in r["protocol"] and "Full body pose" in r["feature_set"])
    body_unseen = next(r for r in body_rows if "actions 22" in r["protocol"] and "Full body pose" in r["feature_set"])
    gaze_win = next(r for r in gaze_rows if r["model"] == "selected_model" and r["level"] == "window")
    gaze_rec = next(r for r in gaze_rows if r["model"] == "selected_model" and r["level"] == "recording")
    hand_seen = next(r for r in hand_rows if "repetition 5" in r["protocol"] and "Hand pose" in r["feature_set"])
    hand_unseen = next(r for r in hand_rows if "gestures 11-14" in r["protocol"] and "Hand pose" in r["feature_set"])

    # 4. Print Unified Cross-Modality Comparison Table
    print("\n[2/2] Unified Cross-Modality Identification Summary:\n")
    header = f"{'Modality & Split':<36} | {'Users':<5} | {'Unit':<9} | {'Chance':<6} | {'Accuracy':<8} | {'Macro-F1':<8}"
    print(header)
    print("-" * len(header))

    summary = [
        ("Head Motion (SCWT -> MA)", "20", "Window", "5.0%", f"{float(head_scwt_ma['balanced_accuracy'])*100:.2f}%", f"{float(head_scwt_ma['macro_f1']):.4f}"),
        ("Head + Pos (MA -> SCWT)", "20", "Window", "5.0%", f"{float(head_ma_scwt['balanced_accuracy'])*100:.2f}%", f"{float(head_ma_scwt['macro_f1']):.4f}"),
        ("Full Body Pose+Motion (Seen)", "8", "Trial", "12.5%", f"{float(body_seen['balanced_accuracy'])*100:.2f}%", f"{float(body_seen['macro_f1']):.4f}"),
        ("Full Body Pose+Motion (Unseen)", "8", "Trial", "12.5%", f"{float(body_unseen['balanced_accuracy'])*100:.2f}%", f"{float(body_unseen['macro_f1']):.4f}"),
        ("Eye-Gaze RBF Ridge (R1 -> R3)", "60", "10s Win", "1.67%", f"{float(gaze_win['top1_accuracy'])*100:.2f}%", f"{float(gaze_win['macro_f1']):.4f}"),
        ("Eye-Gaze RBF Ridge (R1 -> R3)", "60", "Recording", "1.67%", f"{float(gaze_rec['top1_accuracy'])*100:.2f}%", f"{float(gaze_rec['macro_f1']):.4f}"),
        ("Hand Pose+Motion (Seen Rep)", "20", "Recording", "5.0%", f"{float(hand_seen['accuracy'])*100:.2f}%", f"{float(hand_seen['macro_f1']):.4f}"),
        ("Hand Pose+Motion (Unseen Gest.)", "20", "Recording", "5.0%", f"{float(hand_unseen['accuracy'])*100:.2f}%", f"{float(hand_unseen['macro_f1']):.4f}"),
    ]

    for row in summary:
        print(f"{row[0]:<36} | {row[1]:<5} | {row[2]:<9} | {row[3]:<6} | {row[4]:<8} | {row[5]:<8}")

    print("\nDemo artifacts ready:")
    print(f" - Eye-Gaze comparison plot : {gaze_dir / 'work/reproduced-comparison/comparison.png'}")
    print(f" - Cross-modality summary   : {gaze_dir / 'combined_modality_comparison.png'}")
    print("=" * 78)

if __name__ == "__main__":
    main()
