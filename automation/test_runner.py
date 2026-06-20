import json

from playwright.sync_api import sync_playwright

from automation.action_executor import execute_action
from validation.validator import (
    validate_result
)


def run_test_plan(plan):

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=False
        )

        page = browser.new_page()

        page.goto(
            plan["url"]
        )

        for index, action in enumerate(
            plan["actions"],
            start=1
        ):

            execute_action(
                page,
                action,
                index
            )

        validation_result = (validate_result(page,"login"))
        browser.close()

        return validation_result