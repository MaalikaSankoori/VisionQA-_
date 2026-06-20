from planner.plan_templates import (
    LOGIN_PLAN,
    SEARCH_PLAN
)


def generate_plan(task):

    task = task.lower()

    if "login" in task:
        return LOGIN_PLAN

    if "search" in task:
        return SEARCH_PLAN

    raise Exception(
        f"Planner cannot understand task: {task}"
    )