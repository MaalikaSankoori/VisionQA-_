from planner.gemini_intent_classifier import (
    classify_intent_with_gemini
)

from planner.task_registry import (
    TASK_REGISTRY
)


def classify_intent(task):

    try:

        result = (
            classify_intent_with_gemini(
                task
            )
        )

        intent = result.get(
            "intent",
            "unknown"
        )

        if intent in TASK_REGISTRY:

            return intent

    except Exception:

        pass

    # Fallback keyword matching

    task = task.lower()

    for task_type, config in (
        TASK_REGISTRY.items()
    ):

        if any(
            keyword in task
            for keyword in config["keywords"]
        ):

            return task_type

    return "unknown"