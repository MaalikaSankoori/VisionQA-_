from validation.validation_rules import (
    VALIDATION_RULES
)


def validate_result(
    page,
    rule_name
):

    rules = VALIDATION_RULES[
        rule_name
    ]

    results = {
        "url_check": False,
        "elements_check": False
    }

    if (
        rules["expected_url_contains"]
        in page.url
    ):
        results["url_check"] = True

    elements_ok = True

    for selector in rules[
        "required_elements"
    ]:

        try:

            page.wait_for_selector(
                selector,
                timeout=3000
            )

        except Exception:

            elements_ok = False

    results[
        "elements_check"
    ] = elements_ok

    results["overall"] = all(
        results.values()
    )

    return results