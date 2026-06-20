from playwright.sync_api import sync_playwright

from planner.llm_planner import generate_plan
from automation.action_executor import execute_action

from validation.validator import validate_login

from reporting.failure_analyzer import (
    analyze_failure
)

from reporting.bug_report_generator import (
    generate_bug_report
)


def run():

    task = "Test login functionality"

    test_case = generate_plan(task)

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=False
        )

        page = browser.new_page()

        page.goto(
            test_case["url"]
        )

        print("\nExecuting Actions...\n")

        for index, action in enumerate(
        test_case["actions"],
        start=1):
            execute_action(page, action, index)

        page.screenshot(
            path="validation_result.png"
        )

        print("Execution Completed")

        print("\nRunning Validation...\n")

        validation_result = validate_login(
            page
        )

        print(
            "Validation Result:"
        )

        print(
            validation_result
        )

        print("\nAnalyzing Result...\n")

        analysis = analyze_failure(
            validation_result
        )

        print(
            analysis
        )

        print("\nGenerating Bug Report...\n")

        report = generate_bug_report(
            task,
            analysis
        )

        print(report)

        browser.close()


if __name__ == "__main__":
    run()