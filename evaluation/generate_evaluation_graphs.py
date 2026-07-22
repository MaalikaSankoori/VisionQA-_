from pathlib import Path
import matplotlib.pyplot as plt


# ============================================================
# OUTPUT DIRECTORY
# ============================================================

RESULTS_DIR = Path(__file__).resolve().parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# GLOBAL ACADEMIC PLOT SETTINGS
# ============================================================

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 11,
    "axes.labelsize": 11,
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "figure.dpi": 150
})


# ============================================================
# FIGURE 1: VISIONQA FRAMEWORK PERFORMANCE
# ============================================================

metrics = [
    "Step Execution\nSuccess Rate",
    "Self-Healing\nRecovery Rate"
]

values = [
    97.56,
    95.00
]


fig, ax = plt.subplots(
    figsize=(6.5, 4.5)
)

bars = ax.bar(
    metrics,
    values,
    width=0.52,
    edgecolor="black",
    linewidth=0.8
)


# Percentage labels
for bar, value in zip(
    bars,
    values
):

    ax.text(
        bar.get_x()
        + bar.get_width() / 2,

        value + 0.7,

        f"{value:.2f}%",

        ha="center",
        va="bottom",
        fontsize=11,
        fontweight="bold"
    )


ax.set_ylabel(
    "Performance (%)"
)

ax.set_ylim(
    0,
    105
)

ax.set_yticks(
    range(
        0,
        101,
        20
    )
)

ax.grid(
    axis="y",
    linestyle="--",
    linewidth=0.5,
    alpha=0.4
)

ax.set_axisbelow(
    True
)


# Remove unnecessary borders
ax.spines[
    "top"
].set_visible(
    False
)

ax.spines[
    "right"
].set_visible(
    False
)


plt.tight_layout()


# High-resolution PNG
plt.savefig(
    RESULTS_DIR
    / "visionqa_framework_performance.png",

    dpi=300,
    bbox_inches="tight"
)


# Vector PDF for research paper
plt.savefig(
    RESULTS_DIR
    / "visionqa_framework_performance.pdf",

    bbox_inches="tight"
)


plt.close()


# ============================================================
# FIGURE 2: UGROUND MODEL PERFORMANCE
# ============================================================

metric = [
    "Point-in-BBox\nGrounding Accuracy"
]

accuracy = [
    90.00
]


fig, ax = plt.subplots(
    figsize=(5.5, 4.5)
)


bars = ax.bar(
    metric,
    accuracy,
    width=0.42,
    edgecolor="black",
    linewidth=0.8
)


for bar, value in zip(
    bars,
    accuracy
):

    ax.text(
        bar.get_x()
        + bar.get_width() / 2,

        value + 0.8,

        f"{value:.1f}%",

        ha="center",
        va="bottom",
        fontsize=12,
        fontweight="bold"
    )


ax.set_ylabel(
    "Grounding Accuracy (%)"
)

ax.set_ylim(
    0,
    100
)

ax.set_yticks(
    range(
        0,
        101,
        20
    )
)

ax.grid(
    axis="y",
    linestyle="--",
    linewidth=0.5,
    alpha=0.4
)

ax.set_axisbelow(
    True
)


ax.spines[
    "top"
].set_visible(
    False
)

ax.spines[
    "right"
].set_visible(
    False
)


plt.tight_layout()


plt.savefig(
    RESULTS_DIR
    / "uground_model_performance.png",

    dpi=300,
    bbox_inches="tight"
)


plt.savefig(
    RESULTS_DIR
    / "uground_model_performance.pdf",

    bbox_inches="tight"
)


plt.close()


print(
    "Research-paper evaluation figures "
    "generated successfully."
)

print(
    f"Saved in: {RESULTS_DIR}"
)