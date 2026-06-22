from planner.task_registry import (
    TASK_REGISTRY
)


def generate_plan_from_intent(
    intent
):

    if intent not in TASK_REGISTRY:

        raise Exception(
            f"Unknown intent: {intent}"
        )

    return TASK_REGISTRY[
        intent
    ]["plan"]