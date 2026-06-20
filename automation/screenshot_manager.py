from pathlib import Path


def capture_screenshot(page, name):

    Path("screenshots").mkdir(
        exist_ok=True
    )

    path = f"screenshots/{name}.png"

    page.screenshot(
        path=path,
        full_page=True
    )

    return path