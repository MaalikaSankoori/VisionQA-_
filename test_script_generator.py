from planner.plan_templates import (
    LOGIN_PLAN
)

from automation.script_generator import (
    generate_playwright_script
)

path = generate_playwright_script(
    "login_test",
    LOGIN_PLAN
)

print(path)