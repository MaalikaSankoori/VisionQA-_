from planner.llm_planner import (
    generate_plan
)

plan = generate_plan(
    "Login using username admin password secret123"
)

print(plan)