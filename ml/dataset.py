import json
from torch.utils.data import Dataset


class VisionQADataset(Dataset):

    def __init__(self, json_path):

        with open(json_path, "r", encoding="utf-8") as f:
            self.data = json.load(f)

    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):

        sample = self.data[idx]

        return {
            "instruction": sample["instruction"],
            "action": sample["action"],
            "website": sample["website"],
            "action_uid": sample["action_uid"]
        }