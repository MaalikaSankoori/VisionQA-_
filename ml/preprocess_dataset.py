import json
from pathlib import Path


class DatasetPreprocessor:

    def __init__(self, output_dir):
        """
        Parameters
        ----------
        output_dir : str
            Path to processed dataset folder.
        """

        self.output_dir = Path(output_dir)

        self.images_dir = self.output_dir / "images"

        self.images_dir.mkdir(
            parents=True,
            exist_ok=True
        )

    def extract_bbox(self, candidate):
        """
        Extract bounding box from a positive candidate.

        Returns
        -------
        list[float]
            [x, y, width, height]
        """

        if isinstance(candidate, str):
            candidate = json.loads(candidate)

        attributes = candidate.get("attributes", {})

        if isinstance(attributes, str):
            attributes = json.loads(attributes)

        bbox = attributes.get("bounding_box_rect")

        if bbox is None:
            return None

        return [float(value) for value in bbox.split(",")]

    def save_image(self, image, image_name):
        """
        Save screenshot to processed/images/.
        """

        image_path = self.images_dir / image_name

        image.save(image_path)

        return str(image_path)

    def create_training_record(self, sample, image_name):
        """
        Convert one raw dataset sample into one clean
        training record.
        """

        bbox = self.extract_bbox(sample["pos_candidates"][0])

        operation = json.loads(sample["operation"])["op"]

        return {
            "id": sample["action_uid"],
            "image": image_name,
            "task": sample["confirmed_task"],
            "operation": operation,
            "bbox": bbox
        }

    def process_sample(self, sample, image_index):
        
        image_name = f"{image_index:06d}.jpg"

        self.save_image(
            sample["screenshot"],
            image_name
        )

        record = self.create_training_record(
            sample,
            image_name
        )

        return record

    def save_json(self, records, filename):
        """
        Save processed records as JSON.
        """

        json_path = self.output_dir / filename

        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(records, f, indent=4)

        print(f"Saved {filename} to {json_path}")

    def process_dataset(self, dataset, max_samples=None):
        """
        Process the entire dataset.

        Parameters
        ----------
        dataset : HuggingFace Dataset
        max_samples : int or None
            Number of samples to process.
            None means process the entire dataset.
        """

        records = []

    if max_samples is None:
        max_samples = len(dataset)

    for index, sample in enumerate(dataset):

        if index >= max_samples:
            break

        record = self.process_sample(
            sample,
            image_index=index + 1
        )

        records.append(record)

        if (index + 1) % 50 == 0:
            print(f"Processed {index+1} samples")

    self.save_json(records, "train.json")

    return records