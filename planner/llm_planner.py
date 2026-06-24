from planner.intent_classifier import (
    classify_intent
)

from planner.task_registry import (
    TASK_REGISTRY
)

from planner.plan_generator import (
    generate_plan_from_intent
)

from planner.task_parser import (
    parse_task
)


def generate_plan(task):

    intent = classify_intent(
        task
    )

    if intent == "unknown":

        raise Exception(
            f"Planner cannot understand task: {task}"
        )

    parameters = parse_task(
        task
    )

    config = TASK_REGISTRY[
        intent
    ]

    plan = (
        generate_plan_from_intent(
            intent,
            parameters
        )
    )

    return {
        "task_type":
            intent,

        "plan":
            plan,

        "parameters":
            parameters,

        "validation_rule":
            config["validation_rule"]
    }