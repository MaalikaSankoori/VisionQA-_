from automation.screenshot_manager import (
    capture_screenshot
)


def execute_action(
    page,
    action,
    step_no
):

    if action["action"] == "fill":

        page.fill(
            action["locator"],
            action["value"]
        )

    elif action["action"] == "click":

        page.click(
            action["locator"]
        )

    elif action["action"] == "press":

        page.press(
            action["locator"],
            action["key"]
        )

    else:

        raise Exception(
            f"Unknown action {action['action']}"
        )

    capture_screenshot(
        page,
        f"step_{step_no}"
    )