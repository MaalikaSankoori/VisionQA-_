import json


class DatasetPreprocessor:

    def extract_bbox(self, candidate):

        if isinstance(candidate, str):
            candidate = json.loads(candidate)

        attributes = candidate.get("attributes", {})

        if isinstance(attributes, str):
            attributes = json.loads(attributes)

        bbox = attributes.get("bounding_box_rect")

        if bbox is None:
            return None

        return [float(x) for x in bbox.split(",")]