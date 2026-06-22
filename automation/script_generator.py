import os


def generate_playwright_script(
    task_name,
    plan,
    output_dir="generated_tests"
):
    """
    Converts a test plan into a reusable
    Playwright Python script.
    """

    os.makedirs(
        output_dir,
        exist_ok=True
    )

    filename = (
        task_name.lower()
        .replace(" ", "_")
        + ".py"
    )

    output_path = os.path.join(
        output_dir,
        filename
    )

    lines = [

        "from playwright.sync_api import sync_playwright",
        "",
        "",
        "def run():",
        "",
        "    with sync_playwright() as p:",
        "",
        "        browser = p.chromium.launch(headless=False)",
        "        page = browser.new_page()",
        "",
        f'        page.goto("{plan["url"]}")',
        ""
    ]

    for action in plan["actions"]:

        action_type = action["action"]

        if action_type == "fill":

            lines.append(
                f'        page.fill("{action["locator"]}", "{action["value"]}")'
            )

        elif action_type == "click":

            lines.append(
                f'        page.click("{action["locator"]}")'
            )

        elif action_type == "type":

            lines.append(
                f'        page.fill("{action["locator"]}", "{action["value"]}")'
            )

        else:

            lines.append(
                f"        # Unsupported action: {action_type}"
            )

    lines.extend([

        "",
        '        page.screenshot(path="final_result.png")',
        "",
        "        browser.close()",
        "",
        "",
        'if __name__ == "__main__":',
        "    run()"
    ])

    with open(
        output_path,
        "w",
        encoding="utf-8"
    ) as f:

        f.write(
            "\n".join(lines)
        )

    return output_path