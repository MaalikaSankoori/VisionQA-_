from validation.validation_rules import LOGIN_RULES


def validate_login(page):

    results = {
        "url_check": False,
        "elements_check": False
    }

    if LOGIN_RULES["expected_url_contains"] in page.url:
        results["url_check"] = True

    elements_ok = True

    for selector in LOGIN_RULES["required_elements"]:

        try:
            page.wait_for_selector(
                selector,
                timeout=3000
            )

        except Exception:
            elements_ok = False

    results["elements_check"] = elements_ok

    results["overall"] = all(
        results.values()
    )

    return results