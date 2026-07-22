from planner.task_registry import (
    TASK_REGISTRY
)


def generate_plan_from_intent(
    intent,
    parameters=None
):

    if parameters is None:
        parameters = {}

    if intent not in TASK_REGISTRY:

        raise Exception(
            f"Unknown intent: {intent}"
        )

    plan = (
        TASK_REGISTRY[
            intent
        ]["plan"].copy()
    )

    actions = []

    for action in plan["actions"]:

        action_copy = (
            action.copy()
        )

        if (
            action_copy.get("locator")
            == "#username"
        ):

            action_copy["value"] = (
                parameters.get(
                    "username",
                    action_copy["value"]
                )
            )

        if (
            action_copy.get("locator")
            == "#password"
        ):

            action_copy["value"] = (
                parameters.get(
                    "password",
                    action_copy["value"]
                )
            )

        actions.append(
            action_copy
        )

    plan["actions"] = actions

    return plan