from planner.plan_templates import (
    LOGIN_PLAN
)


def generate_plan(task):

    task = task.lower()

    if "login" in task:
        return LOGIN_PLAN

    raise Exception(
        f"Planner cannot understand task: {task}"
    )