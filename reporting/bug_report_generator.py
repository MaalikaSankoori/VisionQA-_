from pathlib import Path
from textwrap import wrap

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
)


def generate_bug_report(
    run_directory,
    failure_type,
    failed_validation,
    observed_behavior,
    root_cause,
    proposed_recovery,
    automation_status,
    self_healing_status,
    final_status,
):
    """
    Generate a PDF bug report for a failed VisionQA test.

    The function should only be called when the final test status
    represents a genuine failure.

    Returns:
        Path to the generated PDF report.
    """

    # ============================================================
    # VALIDATE FAILURE STATUS
    # ============================================================

    failure_statuses = {
        "FAILED",
        "EXECUTION_FAILED",
        "VALIDATION_ERROR",
    }

    final_status = str(
        final_status
    ).upper()

    if final_status not in failure_statuses:
        return None

    # ============================================================
    # CREATE OUTPUT PATH
    # ============================================================

    run_directory = Path(
        run_directory
    )

    run_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    report_path = (
        run_directory
        / "bug_report.pdf"
    )

    # ============================================================
    # PDF DOCUMENT
    # ============================================================

    document = SimpleDocTemplate(
        str(report_path),
        pagesize=A4,
        rightMargin=22 * mm,
        leftMargin=22 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )

    # ============================================================
    # STYLES
    # ============================================================

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "BugReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=20,
        leading=26,
        spaceAfter=20,
    )

    heading_style = ParagraphStyle(
        "BugReportHeading",
        parent=styles["Heading2"],
        fontSize=11,
        leading=15,
        spaceBefore=10,
        spaceAfter=5,
    )

    body_style = ParagraphStyle(
        "BugReportBody",
        parent=styles["BodyText"],
        fontSize=10,
        leading=15,
        spaceAfter=8,
    )

    status_style = ParagraphStyle(
        "BugReportStatus",
        parent=styles["Heading2"],
        alignment=TA_CENTER,
        fontSize=14,
        leading=18,
        spaceBefore=15,
    )

    # ============================================================
    # HELPER FUNCTION
    # ============================================================

    def safe_text(value):
        """
        Convert values to safe PDF paragraph text.
        """

        if value is None:
            return "Not available."

        text = str(value)

        text = (
            text
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace("\n", "<br/>")
        )

        return text

    # ============================================================
    # BUILD REPORT
    # ============================================================

    story = []

    story.append(
        Paragraph(
            "VISIONQA FAILURE REPORT",
            title_style,
        )
    )

    # ------------------------------------------------------------
    # Failure Type
    # ------------------------------------------------------------

    story.append(
        Paragraph(
            "Failure Type",
            heading_style,
        )
    )

    story.append(
        Paragraph(
            safe_text(
                failure_type
            ),
            body_style,
        )
    )

    # ------------------------------------------------------------
    # Failed Validation
    # ------------------------------------------------------------

    story.append(
        Paragraph(
            "Failed Validation",
            heading_style,
        )
    )

    story.append(
        Paragraph(
            safe_text(
                failed_validation
            ),
            body_style,
        )
    )

    # ------------------------------------------------------------
    # Observed Behavior
    # ------------------------------------------------------------

    story.append(
        Paragraph(
            "Observed Behavior",
            heading_style,
        )
    )

    story.append(
        Paragraph(
            safe_text(
                observed_behavior
            ),
            body_style,
        )
    )

    # ------------------------------------------------------------
    # Root Cause
    # ------------------------------------------------------------

    story.append(
        Paragraph(
            "Root Cause",
            heading_style,
        )
    )

    story.append(
        Paragraph(
            safe_text(
                root_cause
            ),
            body_style,
        )
    )

    # ------------------------------------------------------------
    # Proposed Recovery
    # ------------------------------------------------------------

    story.append(
        Paragraph(
            "Proposed Recovery",
            heading_style,
        )
    )

    if isinstance(
        proposed_recovery,
        list,
    ):

        for index, recovery_step in enumerate(
            proposed_recovery,
            start=1,
        ):

            story.append(
                Paragraph(
                    safe_text(
                        f"{index}. {recovery_step}"
                    ),
                    body_style,
                )
            )

    else:

        story.append(
            Paragraph(
                safe_text(
                    proposed_recovery
                ),
                body_style,
            )
        )

    # ------------------------------------------------------------
    # Automation Status
    # ------------------------------------------------------------

    story.append(
        Paragraph(
            "Automation Status",
            heading_style,
        )
    )

    story.append(
        Paragraph(
            safe_text(
                automation_status
            ),
            body_style,
        )
    )

    # ------------------------------------------------------------
    # Self-Healing
    # ------------------------------------------------------------

    story.append(
        Paragraph(
            "Self-Healing",
            heading_style,
        )
    )

    story.append(
        Paragraph(
            safe_text(
                self_healing_status
            ),
            body_style,
        )
    )

    # ------------------------------------------------------------
    # Final Status
    # ------------------------------------------------------------

    story.append(
        Spacer(
            1,
            8,
        )
    )

    story.append(
        Paragraph(
            f"Final Status: {safe_text(final_status)}",
            status_style,
        )
    )

    # ============================================================
    # GENERATE PDF
    # ============================================================

    document.build(
        story
    )

    return str(
        report_path
    )