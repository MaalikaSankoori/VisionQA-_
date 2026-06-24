from playwright.sync_api import sync_playwright


def run():

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        page.goto("https://duckduckgo.com")

        page.fill("textarea[name='q']", "VisionQA")
        # Unsupported action: press

        page.screenshot(path="final_result.png")

        browser.close()


if __name__ == "__main__":
    run()