from planner.task_parser import (
    parse_task
)

result = parse_task(
    "Login using username student password Password123"
)

print(result)