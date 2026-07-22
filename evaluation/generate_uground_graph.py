from pathlib import Path
import matplotlib.pyplot as plt


RESULTS_DIR = Path(__file__).resolve().parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


# Evaluation result
grounding_accuracy = 90.0


plt.figure(figsize=(6, 5))

bars = plt.bar(
    ["Point-in-BBox\nAccuracy"],
    [grounding_accuracy]
)

plt.ylabel("Accuracy (%)")
plt.ylim(0, 100)

plt.title(
    "Fine-Tuned UGround Grounding Performance"
)

for bar in bars:

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        grounding_accuracy + 2,
        f"{grounding_accuracy:.1f}%",
        ha="center",
        fontsize=12
    )


plt.tight_layout()

plt.savefig(
    RESULTS_DIR / "uground_grounding_accuracy.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close()


print(
    "UGround evaluation graph saved successfully."
)