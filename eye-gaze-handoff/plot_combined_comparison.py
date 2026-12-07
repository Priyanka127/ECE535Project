import matplotlib.pyplot as plt
import numpy as np

plt.rcParams["font.sans-serif"] = "DejaVu Sans"
plt.rcParams["axes.edgecolor"] = "#CCCCCC"
plt.rcParams["axes.linewidth"] = 0.8

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.5), dpi=300)
fig.patch.set_facecolor("white")

# PANEL A: Same-Task / Within-Task Identification
labels_a = [
    "Head & Body\n(UTD-MHAD, n=8)\n[Trial]",
    "Hand Gestures\n(Depth Skeleton, n=20)\n[Recording]",
    "Eye-Gaze\n(GazeBaseVR, n=60)\n[Recording]",
    "Eye-Gaze\n(GazeBaseVR, n=60)\n[10s Window]",
]
acc_a = [100.0, 59.1, 29.17, 20.10]
chance_a = [12.5, 5.0, 1.67, 1.67]
colors_a = ["#2b5c8f", "#1b9e77", "#d95f02", "#f28e2b"]

x_a = np.arange(len(labels_a))
ax1.bar(x_a, acc_a, width=0.52, color=colors_a, edgecolor="none", zorder=3)

for i, ch in enumerate(chance_a):
    ax1.hlines(ch, i - 0.3, i + 0.3, colors="#d62728", linestyles="--", linewidth=1.8, zorder=4)
    ax1.text(i, acc_a[i] + 2.2, f"{acc_a[i]:.1f}%", ha="center", va="bottom", fontweight="bold", fontsize=10, color="#222222")
    ax1.text(i, ch + 1.5, f"Chance: {ch}%", ha="center", va="bottom", fontsize=8, color="#b30000", fontweight="bold")

ax1.set_title("A. Same-Task / Cross-Session Identification", fontsize=12, fontweight="bold", pad=12)
ax1.set_ylabel("Top-1 / Balanced Identification Accuracy (%)", fontsize=10.5)
ax1.set_xticks(x_a)
ax1.set_xticklabels(labels_a, fontsize=9)
ax1.set_ylim(0, 114)
ax1.grid(axis="y", linestyle=":", alpha=0.6, zorder=0)
ax1.spines["top"].set_visible(False)
ax1.spines["right"].set_visible(False)

# PANEL B: Cross-Task / Unseen-Action Generalization
labels_b = [
    "Full Body Pose+Motion\n(UTD-MHAD, n=8)\n[Unseen Action]",
    "Hand Gestures\n(Depth Skeleton, n=20)\n[Unseen Gesture]",
    "Head + Abs. Position\n(VR Tasks, n=20)\n[MA -> SCWT, Window]",
    "Head Motion Only\n(VR Tasks, n=20)\n[SCWT -> MA, Window]",
]
acc_b = [44.4, 23.0, 17.0, 13.8]
chance_b = [12.5, 5.0, 5.0, 5.0]
colors_b = ["#4e79a7", "#59a14f", "#8c564b", "#bab0ac"]

x_b = np.arange(len(labels_b))
ax2.bar(x_b, acc_b, width=0.52, color=colors_b, edgecolor="none", zorder=3)

for i, ch in enumerate(chance_b):
    ax2.hlines(ch, i - 0.3, i + 0.3, colors="#d62728", linestyles="--", linewidth=1.8, zorder=4)
    ax2.text(i, acc_b[i] + 2.2, f"{acc_b[i]:.1f}%", ha="center", va="bottom", fontweight="bold", fontsize=10, color="#222222")
    ax2.text(i, ch + 1.5, f"Chance: {ch}%", ha="center", va="bottom", fontsize=8, color="#b30000", fontweight="bold")

ax2.set_title("B. Cross-Task / Unseen-Action Generalization", fontsize=12, fontweight="bold", pad=12)
ax2.set_xticks(x_b)
ax2.set_xticklabels(labels_b, fontsize=9)
ax2.set_ylim(0, 114)
ax2.grid(axis="y", linestyle=":", alpha=0.6, zorder=0)
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)

fig.suptitle(
    "Mixed-Reality Behavioral Biometrics: Identification Accuracy vs. Random Chance Across Modalities",
    fontsize=13.5,
    fontweight="bold",
    y=0.98,
)
plt.tight_layout(rect=[0, 0, 1, 0.93])
plt.savefig("combined_modality_comparison.png", dpi=300)
print("Saved combined_modality_comparison.png")
