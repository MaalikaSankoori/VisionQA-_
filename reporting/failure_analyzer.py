def analyze_failure(validation_result):

    # -------------------------
    # PASS CASE
    # -------------------------

    if validation_result.get("overall", False):

        return {
            "status": "PASS",
            "failure_type": None,
            "severity": "NONE",
            "root_cause": None,
            "recommended_fix": None,
            "summary": "All validations passed."
        }

    # -------------------------
    # URL FAILURE
    # -------------------------

    if not validation_result.get("url_check", True):

        return {
            "status": "FAIL",
            "failure_type": "Navigation Failure",
            "severity": "HIGH",
            "root_cause": (
                "Expected page was not reached after "
                "test execution."
            ),
            "recommended_fix": (
                "Verify credentials, page redirects, "
                "network requests, and target URL."
            ),
            "summary": (
                "Expected URL was not reached."
            )
        }

    # -------------------------
    # ELEMENT FAILURE
    # -------------------------

    if not validation_result.get("elements_check", True):

        return {
            "status": "FAIL",
            "failure_type": "UI Element Failure",
            "severity": "MEDIUM",
            "root_cause": (
                "Required UI elements could not "
                "be located on the page."
            ),
            "recommended_fix": (
                "Verify element locators and inspect "
                "recent UI changes."
            ),
            "summary": (
                "Required UI elements were not found."
            )
        }

    # -------------------------
    # UNKNOWN FAILURE
    # -------------------------

    return {
        "status": "FAIL",
        "failure_type": "Unknown Failure",
        "severity": "LOW",
        "root_cause": (
            "Validation failed but no specific "
            "reason was identified."
        ),
        "recommended_fix": (
            "Review execution logs and screenshots."
        ),
        "summary": "Unknown validation failure."
    }