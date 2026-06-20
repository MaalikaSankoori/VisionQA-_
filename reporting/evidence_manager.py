from pathlib import Path


def get_latest_screenshot():

    screenshots_dir = Path("screenshots")

    if not screenshots_dir.exists():
        return None

    screenshots = list(
        screenshots_dir.glob("*.png")
    )

    if len(screenshots) == 0:
        return None

    latest = max(
        screenshots,
        key=lambda f: f.stat().st_mtime
    )

    return str(latest)