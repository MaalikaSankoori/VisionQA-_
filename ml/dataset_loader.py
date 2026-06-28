import json
from pathlib import Path

from PIL import Image  # type: ignore[import]
from torch.utils.data import Dataset  # type: ignore[import]


class Mind2WebDataset(Dataset):

    def __init__(self, json_path, images_dir):

        with open(json_path, "r", encoding="utf-8") as f:
            self.records = json.load(f)

        self.images_dir = Path(images_dir)

    def __len__(self):
        return len(self.records)

    def __getitem__(self, idx):

        record = self.records[idx]

        image = Image.open(
            self.images_dir / record["image"]
        ).convert("RGB")

        return {
            "image": image,
            "task": record["task"],
            "operation": record["operation"],
            "bbox": record["bbox"]
        }