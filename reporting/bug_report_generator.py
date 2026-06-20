from reporting.evidence_manager import (
    get_latest_screenshot
)


def generate_bug_report(
    task,
    analysis
):

    screenshot = get_latest_screenshot()

    report = f"""
BUG REPORT
==================================================

Task:
{task}

Status:
{analysis["status"]}

Failure Type:
{analysis["failure_type"]}

Severity:
{analysis["severity"]}

Summary:
{analysis["summary"]}

Root Cause:
{analysis["root_cause"]}

Recommended Fix:
{analysis["recommended_fix"]}

Evidence Screenshot:
{screenshot}

==================================================
"""

    return report