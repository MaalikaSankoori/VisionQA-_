class GUIDetector:

    def detect(self, image_path, instruction):

        # Placeholder output
        result = {
            "element": "Search Button",
            "bbox": [100, 120, 200, 160],
            "confidence": 0.95,
            "instruction": instruction
        }

        return result