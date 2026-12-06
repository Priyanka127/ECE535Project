"""Hand-skeleton participant identification on DHG-14/28 (ECE 535 project).

Mirrors Liz's UTD-MHAD body protocol: translation/scale normalisation, fixed
summary-statistic features, one fixed random forest, held-out-repetition
primary split and held-out-gesture exploratory split, one prediction per
complete recording.

Usage: python3 -I gesture_identification.py <dhg_skeleton_root> <out_dir>
"""
import hashlib
import json
import platform
import re
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (accuracy_score, balanced_accuracy_score,
                             confusion_matrix, f1_score)

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

SEED = 535
N_TREES = 300
WRIST, PALM = 0, 1
FINGERTIPS = [5, 9, 13, 17, 21]
# DHG skeleton: 0 wrist, 1 palm, 2-5 thumb, 6-9 index, 10-13 middle, 14-17 ring, 18-21 pinky
BONES = ([(0, 2), (2, 3), (3, 4), (4, 5)]
         + [(1, a) for a in (6, 10, 14, 18)]
         + [(a + k, a + k + 1) for a in (6, 10, 14, 18) for k in range(3)])
BONES_ALL = [(0, 1)] + BONES  # (0,1) is the scale reference, excluded from diagnostic
PATH_RE = re.compile(r"gesture_(\d+)/finger_(\d+)/subject_(\d+)/essai_(\d+)/skeleton_world\.txt$")

root, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------- loading
def load_all(root):
    rows, seqs = [], []
    for p in sorted(root.rglob("skeleton_world.txt")):
        m = PATH_RE.search(p.as_posix())
        if not m:
            continue
        g, f, s, e = map(int, m.groups())
        a = np.loadtxt(p, dtype=float)
        if a.ndim != 2 or a.shape[1] != 66 or not np.isfinite(a).all():
            raise ValueError(f"bad file {p}: shape {a.shape}")
        rows.append(dict(gesture=g, finger=f, subject=s, essai=e, frames=a.shape[0],
                         file=p.relative_to(root).as_posix()))
        seqs.append(a.reshape(-1, 22, 3))
    return pd.DataFrame(rows), seqs


meta, seqs = load_all(root)
assert len(meta) == 2800, len(meta)
assert meta.groupby(["gesture", "finger", "subject", "essai"]).size().max() == 1
print("recordings", len(meta), "subjects", meta.subject.nunique(),
      "frames min/median/max", meta.frames.min(), int(meta.frames.median()), meta.frames.max())


# --------------------------------------------------------------- features
def summ_static(x):          # x: (T,3) -> mean,std,iqr,range per axis (12)
    q75, q25 = np.percentile(x, [75, 25], axis=0)
    return np.concatenate([x.mean(0), x.std(0), q75 - q25, x.max(0) - x.min(0)])


def summ_dynamic(x):         # per-frame changes: median/p90 step length, per-axis step std (5)
    d = np.diff(x, axis=0)
    L = np.linalg.norm(d, axis=1)
    return np.concatenate([[np.median(L), np.percentile(L, 90)], d.std(0)])


STAT_N = [f"{s}_{a}" for s in ("mean", "std", "iqr", "range") for a in "xyz"]
DYN_N = ["step_median", "step_p90", "step_std_x", "step_std_y", "step_std_z"]


def features(X):
    T = X.shape[0]
    ref = np.linalg.norm(X[:, WRIST] - X[:, PALM], axis=1)
    scale = np.median(ref)
    if not scale > 0:
        raise ValueError("zero wrist-palm scale")
    Xp = (X - X[:, PALM:PALM + 1]) / scale            # palm-centred, hand-scale normalised
    joints = [j for j in range(22) if j != PALM]
    full, dyn, tips = [], [], []
    for j in joints:
        s, d = summ_static(Xp[:, j]), summ_dynamic(Xp[:, j])
        full.append(np.concatenate([s, d]))
        dyn.append(d)
        if j in FINGERTIPS:
            tips.append(np.concatenate([s, d]))
    pt = (X[:, PALM] - X[0, PALM]) / scale              # palm trajectory (global hand motion)
    palm = np.concatenate([pt.std(0), (np.percentile(pt, 75, 0) - np.percentile(pt, 25, 0)),
                           pt.max(0) - pt.min(0), pt[-1], summ_dynamic(pt)])
    bl = np.array([np.median(np.linalg.norm(Xp[:, a] - Xp[:, b], axis=1)) for a, b in BONES])
    return (np.concatenate(full), np.concatenate(dyn), np.concatenate(tips), palm, bl)


F = [features(X) for X in seqs]
sets = {
    "Hand pose + movement": np.stack([f[0] for f in F]),
    "Finger movement only": np.stack([f[1] for f in F]),
    "Fingertips only": np.stack([f[2] for f in F]),
    "Palm trajectory only": np.stack([f[3] for f in F]),
    "Bone proportions only (diagnostic)": np.stack([f[4] for f in F]),
}
for k, v in sets.items():
    assert np.isfinite(v).all(), k
    print(f"{k}: {v.shape[1]} features")

y = meta.subject.values
protocols = {
    "Held-out repetition 5 (primary)": (meta.essai.values <= 4, meta.essai.values == 5),
    "Held-out gestures 11-14 (exploratory)": (meta.gesture.values <= 10, meta.gesture.values >= 11),
}


# ---------------------------------------------------------------- modelling
def rf():
    return RandomForestClassifier(n_estimators=N_TREES, min_samples_leaf=2, max_features="sqrt",
                                  class_weight="balanced_subsample", random_state=SEED, n_jobs=-1)


def wilson(k, n, z=1.96):
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


res, preds = [], {}
for pname, (tr, te) in protocols.items():
    assert not (tr & te).any()
    for fname, Xf in sets.items():
        m = rf().fit(Xf[tr], y[tr])
        p = m.predict(Xf[te])
        k, n = int((p == y[te]).sum()), int(te.sum())
        lo, hi = wilson(k, n)
        res.append(dict(protocol=pname, feature_set=fname, participants=int(len(np.unique(y))),
                        train_recordings=int(tr.sum()), test_recordings=n, n_features=Xf.shape[1],
                        accuracy=k / n, accuracy_ci95_low=lo, accuracy_ci95_high=hi,
                        balanced_accuracy=balanced_accuracy_score(y[te], p),
                        macro_f1=f1_score(y[te], p, average="macro"), uniform_chance=1 / 20))
        preds[(pname, fname)] = p
        print(f"{pname:40s} {fname:36s} acc={k / n:.4f}")

# sanity control: shuffled training labels must give ~chance
tr, te = protocols["Held-out repetition 5 (primary)"]
rng = np.random.default_rng(SEED)
ctl = rf().fit(sets["Hand pose + movement"][tr], rng.permutation(y[tr]))
ctl_acc = float((ctl.predict(sets["Hand pose + movement"][te]) == y[te]).mean())
print("shuffled-label control accuracy", ctl_acc)

R = pd.DataFrame(res)
R.to_csv(out / "gesture_identification_metrics.csv", index=False)

# -------------------------------------------------------- manifests / preds
prim = "Held-out repetition 5 (primary)"
best = "Hand pose + movement"
te = protocols[prim][1]
pd.DataFrame(dict(file=meta.file[te].values, gesture=meta.gesture[te].values,
                  finger=meta.finger[te].values, true_subject=y[te],
                  pred_subject=preds[(prim, best)])).to_csv(out / "gesture_primary_predictions.csv", index=False)
split = meta[["file", "gesture", "finger", "subject", "essai", "frames"]].copy()
for pname, (trm, tem) in protocols.items():
    split[pname] = np.where(trm, "train", np.where(tem, "test", "unused"))
split.to_csv(out / "gesture_split_manifest.csv", index=False)

pr = pd.DataFrame(dict(subject=y[te], ok=preds[(prim, best)] == y[te])).groupby("subject").ok.mean()
cm = confusion_matrix(y[te], preds[(prim, best)], labels=sorted(np.unique(y)))
json.dump(dict(seed=SEED, n_trees=N_TREES, min_samples_leaf=2, max_features="sqrt",
               class_weight="balanced_subsample", shuffled_label_control_accuracy=ctl_acc,
               frames_min=int(meta.frames.min()), frames_median=float(meta.frames.median()),
               frames_max=int(meta.frames.max()), total_frames=int(meta.frames.sum()),
               per_participant_recall_primary={int(k): float(v) for k, v in pr.items()},
               python=platform.python_version(), numpy=np.__version__, pandas=pd.__version__,
               sklearn=sklearn.__version__, matplotlib=matplotlib.__version__,
               zip_sha256=hashlib.sha256(Path(sys.argv[3]).read_bytes()).hexdigest() if len(sys.argv) > 3 else None),
          open(out / "gesture_run_manifest.json", "w"), indent=2)

# ------------------------------------------------------------------ figures
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
CAT = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False})

# G1: mean normalised hand pose, four participants
fig, ax = plt.subplots(figsize=(5.6, 5.2))
for i, s in enumerate([1, 2, 3, 4]):
    idx = np.where((meta.subject == s).values)[0]
    P = []
    for t in idx:
        X = seqs[t]
        sc = np.median(np.linalg.norm(X[:, WRIST] - X[:, PALM], axis=1))
        P.append(((X - X[:, PALM:PALM + 1]) / sc).mean(0))
    P = np.mean(P, axis=0)
    for a, b in BONES_ALL:
        ax.plot([P[a, 0], P[b, 0]], [P[a, 1], P[b, 1]], color=CAT[i], lw=2, solid_capstyle="round",
                label=f"Participant {s}" if (a, b) == (0, 1) else None)
    ax.scatter(P[:, 0], P[:, 1], s=14, color=CAT[i], edgecolor="white", linewidth=1, zorder=3)
ax.set_aspect("equal"); ax.set_xlabel("x (wrist-to-palm lengths)"); ax.set_ylabel("y (wrist-to-palm lengths)")
ax.grid(color=GRID, lw=0.8); ax.legend(frameon=False, loc="best", fontsize=9)
ax.set_title("Average hand shape, palm-centred and scaled", loc="left", fontsize=11)
fig.tight_layout(); fig.savefig(out / "gesture_01_mean_hand_pose.png", dpi=200); fig.savefig(out / "gesture_01_mean_hand_pose.pdf"); plt.close(fig)

# G2: accuracy by feature set and protocol
fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4), sharey=True)
names = list(sets)
for ax, pname in zip(axes, protocols):
    sub = R[R.protocol == pname].set_index("feature_set").loc[names]
    xs = np.arange(len(names))
    ax.bar(xs, sub.accuracy * 100, color=CAT, width=0.62)
    for x, v in zip(xs, sub.accuracy * 100):
        ax.text(x, v + 1.5, f"{v:.1f}%", ha="center", va="bottom", fontsize=9, color=INK)
    ax.axhline(5, color=MUTED, ls="--", lw=1, label="Chance (5%)")
    ax.legend(loc="upper right", frameon=False, fontsize=9)
    ax.set_xticks(xs); ax.set_xticklabels(["Pose +\nmovement", "Finger\nmovement", "Fingertips", "Palm\ntrajectory", "Bone\nproportions"], fontsize=8.5)
    ax.set_ylim(0, 108); ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
    ax.set_title(f"{pname}\n{int(sub.train_recordings.iloc[0])} train / {int(sub.test_recordings.iloc[0])} test recordings", loc="left", fontsize=10)
axes[0].set_ylabel("Recording-level identification accuracy (%)")
fig.tight_layout(); fig.savefig(out / "gesture_02_identification_accuracy.png", dpi=200); fig.savefig(out / "gesture_02_identification_accuracy.pdf"); plt.close(fig)

# G3: confusion matrix, primary
cmn = cm / cm.sum(1, keepdims=True)
cmap = LinearSegmentedColormap.from_list("seq", ["#ffffff", "#257de0", "#0b2f5c"])
fig, ax = plt.subplots(figsize=(6.4, 5.6))
im = ax.imshow(cmn, cmap=cmap, vmin=0, vmax=1)
ax.set_xticks(range(20)); ax.set_xticklabels(range(1, 21), fontsize=7)
ax.set_yticks(range(20)); ax.set_yticklabels(range(1, 21), fontsize=7)
ax.set_xlabel("Predicted participant"); ax.set_ylabel("True participant")
for s in ax.spines.values():
    s.set_visible(False)
cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03); cb.set_label("Share of that participant's test recordings")
ax.set_title("Primary: pose + movement, held-out repetition 5", loc="left", fontsize=10.5)
fig.tight_layout(); fig.savefig(out / "gesture_03_primary_confusion_matrix.png", dpi=200); fig.savefig(out / "gesture_03_primary_confusion_matrix.pdf"); plt.close(fig)
print("done")
