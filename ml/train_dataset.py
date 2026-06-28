import json
from pathlib import Path

try:
    from PIL import Image
except Exception:  # Pillow may not be installed or import may fail in some editors
    raise ImportError(
        "Pillow is required to run this module. Install it with: pip install pillow"
    )


class QwenTrainingDataset:

    def __init__(
        self,
        json_path,
        images_dir,
        processor
    ):
        with open(json_path, "r", encoding="utf-8") as f:
            self.records = json.load(f)

        self.images_dir = Path(images_dir)

        self.processor = processor

    def __len__(self):
        return len(self.records)

    def __getitem__(self, idx):

        record = self.records[idx]

        image = Image.open(
            self.images_dir / record["image"]
        ).convert("RGB")

        prompt = f"""
Task: {record['task']}

Identify the UI element and action.
"""

        label = f"""
Action: {record['operation']}
Bounding Box: {record['bbox']}
"""

        inputs = self.processor(
            text=prompt,
            images=image,
            return_tensors="pt"
        )

        return {
            "inputs": inputs,
            "label": label
        }