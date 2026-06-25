from datasets import load_dataset


def load_multimodal_mind2web():
    """
    Load the Multimodal-Mind2Web dataset.

    Returns:
        DatasetDict
    """
    dataset = load_dataset("osunlp/Multimodal-Mind2Web")
    return dataset