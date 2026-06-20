import json

from playwright.sync_api import sync_playwright

from automation.action_executor import execute_action
from validation.validator import validate_login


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

        validation_result = (
            validate_login(page)
        )

        browser.close()

        return validation_result