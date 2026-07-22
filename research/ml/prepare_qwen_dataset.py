import json
from pathlib import Path


class QwenDatasetPreparer:

    def __init__(self, processed_dir):

        self.processed_dir = Path(processed_dir)

        self.train_json = self.processed_dir / "train.json"

        self.images_dir = self.processed_dir / "images"

    def load_records(self):

        with open(self.train_json, "r", encoding="utf-8") as f:
            return json.load(f)
        
    def convert_record(self, record):
        x, y, w, h = record["bbox"]

        x2 = x + w
        y2 = y + h

        prompt = (
            "Locate the UI element for the following task.\n\n"
            f"Task: {record['task']}\n"
            f"Operation: {record['operation']}"
        )

        answer = (
            f"<box>({x:.2f},{y:.2f}),"
            f"({x2:.2f},{y2:.2f})</box>"
        )

        return {
            "image": str(
                self.images_dir / record["image"]
            ),
            "prompt": prompt,
            "response": answer
        }
    
    def prepare_dataset(self):
        records = self.load_records()
        conversations = []
        for record in records:
            conversations.append(
                self.convert_record(record)
            )
        return conversations
    
    def save_dataset(self, conversations, filename="qwen_train.json"):
        output_file = self.processed_dir / filename

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(conversations, f, indent=4)

        print(f"Saved dataset to {output_file}")
    
if __name__ == "__main__":
    preparer = QwenDatasetPreparer(
        "datasets/processed"
    )

    dataset = preparer.prepare_dataset()

    preparer.save_dataset(dataset)