import json
from pathlib import Path
from collections import Counter


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TEST_SCENARIOS_DIR = PROJECT_ROOT / "test_scenarios"


# ============================================================
# EXPECTED OUTCOMES
#
# These represent what each scenario was intentionally designed
# to demonstrate.
#
# Add future intentional failure scenarios here.
# All other scenarios are expected to complete successfully.
# ============================================================

EXPECTED_FAILURE_SCENARIOS = {

    # Genuine execution failure
    "03_genuine_failure\\01_redbus_execution_failure":
        "EXECUTION_FAILED",

    # Genuine validation failures
    "03_genuine_failure":
        "FAILED",

    "03_genuine_failure\\02_wikipedia_validation_failure":
        "FAILED",

    # Myntra correctly reached login instead of checkout
    "myntra_self_healing_validation_failure":
        "FAILED",
}


SUCCESS_STATUSES = {
    "PASSED",
    "PASSED_AFTER_SELF_HEALING"
}


# ============================================================
# UTILITY
# ============================================================

def percentage(numerator, denominator):

    if denominator == 0:
        return 0.0

    return (
        numerator
        /
        denominator
    ) * 100


# ============================================================
# LOAD REPORTS
# ============================================================

def load_execution_reports():

    reports = []

    if not TEST_SCENARIOS_DIR.exists():

        print(
            "Test scenarios directory not found:"
        )

        print(
            TEST_SCENARIOS_DIR
        )

        return reports


    report_files = list(

        TEST_SCENARIOS_DIR.rglob(
            "execution_report.json"
        )

    )


    for report_path in report_files:

        try:

            with open(
                report_path,
                "r",
                encoding="utf-8"
            ) as file:

                report = json.load(file)


            scenario = str(

                report_path
                .parent
                .relative_to(
                    TEST_SCENARIOS_DIR
                )

            )


            reports.append(
                {
                    "path":
                        report_path,

                    "scenario":
                        scenario,

                    "report":
                        report
                }
            )


        except Exception as error:

            print(
                f"Could not read "
                f"{report_path}: "
                f"{error}"
            )


    return reports


# ============================================================
# DETERMINE EXPECTED STATUS
# ============================================================

def get_expected_status(
    scenario_name
):

    if (
        scenario_name
        in
        EXPECTED_FAILURE_SCENARIOS
    ):

        return (
            EXPECTED_FAILURE_SCENARIOS[
                scenario_name
            ]
        )


    return "SUCCESS"


# ============================================================
# CHECK WHETHER FRAMEWORK PRODUCED EXPECTED OUTCOME
# ============================================================

def is_expected_outcome(
    actual_status,
    expected_status
):

    if expected_status == "SUCCESS":

        return (
            actual_status
            in
            SUCCESS_STATUSES
        )


    return (
        actual_status
        ==
        expected_status
    )


# ============================================================
# EVALUATE REPORTS
# ============================================================

def evaluate_reports(
    report_entries
):

    # --------------------------------------------------------
    # SCENARIO-LEVEL METRICS
    # --------------------------------------------------------

    total_scenarios = 0

    correct_outcomes = 0

    incorrect_outcomes = 0


    # --------------------------------------------------------
    # RAW TEST OUTCOMES
    # --------------------------------------------------------

    passed_normally = 0

    passed_after_healing = 0

    validation_failures = 0

    execution_failures = 0

    other_statuses = 0


    # --------------------------------------------------------
    # STEP METRICS
    # --------------------------------------------------------

    total_steps = 0

    successful_steps = 0

    failed_steps = 0


    # --------------------------------------------------------
    # SELF-HEALING METRICS
    # --------------------------------------------------------

    healing_attempts = 0

    healing_successes = 0

    healing_failures = 0


    # --------------------------------------------------------
    # FAILURE DETECTION
    # --------------------------------------------------------

    expected_failure_scenarios = 0

    correctly_detected_failures = 0


    # --------------------------------------------------------
    # FAILURE REASONS
    # --------------------------------------------------------

    failure_reasons = Counter()


    # --------------------------------------------------------
    # SCENARIO DETAILS
    # --------------------------------------------------------

    scenario_results = []


    # ========================================================
    # PROCESS REPORTS
    # ========================================================

    for entry in report_entries:

        report = entry[
            "report"
        ]

        scenario_name = entry[
            "scenario"
        ]


        total_scenarios += 1


        actual_status = str(

            report.get(
                "test_status",
                "UNKNOWN"
            )

        ).upper()


        expected_status = (

            get_expected_status(
                scenario_name
            )

        )


        outcome_correct = (

            is_expected_outcome(
                actual_status,
                expected_status
            )

        )


        # ----------------------------------------------------
        # EXPECTED OUTCOME ACCURACY
        # ----------------------------------------------------

        if outcome_correct:

            correct_outcomes += 1

        else:

            incorrect_outcomes += 1


        # ----------------------------------------------------
        # RAW OUTCOME COUNTS
        # ----------------------------------------------------

        if actual_status == "PASSED":

            passed_normally += 1


        elif (
            actual_status
            ==
            "PASSED_AFTER_SELF_HEALING"
        ):

            passed_after_healing += 1


        elif actual_status == "FAILED":

            validation_failures += 1


        elif (
            actual_status
            ==
            "EXECUTION_FAILED"
        ):

            execution_failures += 1


        else:

            other_statuses += 1


        # ----------------------------------------------------
        # FAILURE DETECTION ACCURACY
        # ----------------------------------------------------

        if expected_status in {

            "FAILED",
            "EXECUTION_FAILED"

        }:

            expected_failure_scenarios += 1


            if (
                actual_status
                ==
                expected_status
            ):

                correctly_detected_failures += 1


        # ----------------------------------------------------
        # STEP METRICS
        # ----------------------------------------------------

        steps = report.get(
            "steps",
            []
        )


        scenario_healing_attempts = 0

        scenario_healing_successes = 0


        for step in steps:

            total_steps += 1


            step_status = str(

                step.get(
                    "status",
                    ""
                )

            ).lower()


            if step_status in {

                "passed",
                "passed_after_self_healing"

            }:

                successful_steps += 1


            else:

                failed_steps += 1


            # -----------------------------------------------
            # SELF-HEALING
            # -----------------------------------------------

            if step.get(
                "self_healing_attempted",
                False
            ):

                healing_attempts += 1

                scenario_healing_attempts += 1


                if step.get(
                    "self_healing_successful",
                    False
                ):

                    healing_successes += 1

                    scenario_healing_successes += 1


                else:

                    healing_failures += 1


            # -----------------------------------------------
            # FAILURE REASON
            # -----------------------------------------------

            if step_status not in {

                "passed",
                "passed_after_self_healing"

            }:

                reason = (

                    step.get(
                        "reason"
                    )

                    or

                    step.get(
                        "normal_failure_reason"
                    )

                    or

                    "unknown"
                )


                failure_reasons[
                    reason
                ] += 1


        # ----------------------------------------------------
        # SCENARIO RESULT
        # ----------------------------------------------------

        scenario_results.append(
            {
                "scenario":
                    scenario_name,

                "test_name":
                    report.get(
                        "test_name",
                        "Unknown Test"
                    ),

                "expected":
                    expected_status,

                "actual":
                    actual_status,

                "correct":
                    outcome_correct,

                "self_healing_used":
                    report.get(
                        "self_healing_used",
                        False
                    ),

                "healing_attempts":
                    scenario_healing_attempts,

                "healing_successes":
                    scenario_healing_successes
            }
        )


    # ========================================================
    # CALCULATE METRICS
    # ========================================================

    metrics = {

        # ----------------------------------------------------
        # CORE FRAMEWORK METRICS
        # ----------------------------------------------------

        "total_scenarios":
            total_scenarios,


        "correct_outcomes":
            correct_outcomes,


        "incorrect_outcomes":
            incorrect_outcomes,


        "expected_outcome_accuracy":

            percentage(
                correct_outcomes,
                total_scenarios
            ),


        # ----------------------------------------------------
        # STEP EXECUTION
        # ----------------------------------------------------

        "total_steps":
            total_steps,


        "successful_steps":
            successful_steps,


        "failed_steps":
            failed_steps,


        "step_success_rate":

            percentage(
                successful_steps,
                total_steps
            ),


        # ----------------------------------------------------
        # SELF-HEALING
        # ----------------------------------------------------

        "healing_attempts":
            healing_attempts,


        "healing_successes":
            healing_successes,


        "healing_failures":
            healing_failures,


        "self_healing_recovery_rate":

            percentage(
                healing_successes,
                healing_attempts
            ),


        # ----------------------------------------------------
        # FAILURE DETECTION
        # ----------------------------------------------------

        "expected_failure_scenarios":
            expected_failure_scenarios,


        "correctly_detected_failures":
            correctly_detected_failures,


        "failure_detection_accuracy":

            percentage(
                correctly_detected_failures,
                expected_failure_scenarios
            ),


        # ----------------------------------------------------
        # RAW TEST OUTCOMES
        # ----------------------------------------------------

        "passed_normally":
            passed_normally,


        "passed_after_healing":
            passed_after_healing,


        "validation_failures":
            validation_failures,


        "execution_failures":
            execution_failures,


        "other_statuses":
            other_statuses,


        "failure_reasons":
            dict(
                failure_reasons
            )
    }


    return (
        metrics,
        scenario_results
    )


# ============================================================
# PRINT RESULTS
# ============================================================

def print_results(
    metrics,
    scenario_results
):

    print(
        "\n"
        +
        "=" * 72
    )

    print(
        "VISIONQA FRAMEWORK EVALUATION"
    )

    print(
        "=" * 72
    )


    # ========================================================
    # MAIN FRAMEWORK METRICS
    # ========================================================

    print(
        "\nCORE FRAMEWORK METRICS"
    )

    print(
        "-" * 72
    )


    print(
        f"Total Test Scenarios:               "
        f"{metrics['total_scenarios']}"
    )


    print(
        f"Expected Outcomes Correctly Handled: "
        f"{metrics['correct_outcomes']}"
    )


    print(
        f"Incorrect Outcomes:                  "
        f"{metrics['incorrect_outcomes']}"
    )


    print()


    print(
        f"Expected Outcome Accuracy:           "
        f"{metrics['expected_outcome_accuracy']:.2f}%"
    )


    print(
        f"Step Execution Success Rate:         "
        f"{metrics['step_success_rate']:.2f}%"
    )


    print(
        f"Self-Healing Recovery Rate:          "
        f"{metrics['self_healing_recovery_rate']:.2f}%"
    )


    print(
        f"Failure Detection Accuracy:          "
        f"{metrics['failure_detection_accuracy']:.2f}%"
    )


    # ========================================================
    # STEP DETAILS
    # ========================================================

    print(
        "\nSTEP EXECUTION"
    )

    print(
        "-" * 72
    )


    print(
        f"Total Steps:                         "
        f"{metrics['total_steps']}"
    )


    print(
        f"Successful Steps:                    "
        f"{metrics['successful_steps']}"
    )


    print(
        f"Failed Steps:                        "
        f"{metrics['failed_steps']}"
    )


    # ========================================================
    # SELF-HEALING DETAILS
    # ========================================================

    print(
        "\nSELF-HEALING PERFORMANCE"
    )

    print(
        "-" * 72
    )


    print(
        f"Self-Healing Attempts:               "
        f"{metrics['healing_attempts']}"
    )


    print(
        f"Successful Recoveries:               "
        f"{metrics['healing_successes']}"
    )


    print(
        f"Failed Recoveries:                   "
        f"{metrics['healing_failures']}"
    )


    # ========================================================
    # FAILURE DETECTION
    # ========================================================

    print(
        "\nFAILURE DETECTION"
    )

    print(
        "-" * 72
    )


    print(
        f"Expected Failure Scenarios:          "
        f"{metrics['expected_failure_scenarios']}"
    )


    print(
        f"Correctly Detected Failures:         "
        f"{metrics['correctly_detected_failures']}"
    )


    # ========================================================
    # RAW TEST OUTCOMES
    # ========================================================

    print(
        "\nRAW TEST OUTCOMES"
    )

    print(
        "-" * 72
    )


    print(
        f"Passed Normally:                     "
        f"{metrics['passed_normally']}"
    )


    print(
        f"Passed After Self-Healing:           "
        f"{metrics['passed_after_healing']}"
    )


    print(
        f"Validation Failures Detected:        "
        f"{metrics['validation_failures']}"
    )


    print(
        f"Execution Failures Detected:         "
        f"{metrics['execution_failures']}"
    )


    # ========================================================
    # PER-SCENARIO RESULTS
    # ========================================================

    print(
        "\nPER-SCENARIO EXPECTED OUTCOME CHECK"
    )

    print(
        "-" * 72
    )


    for scenario in scenario_results:

        result_symbol = (

            "CORRECT"
            if scenario["correct"]
            else "INCORRECT"

        )


        print()

        print(
            "Scenario:",
            scenario["scenario"]
        )


        print(
            "Test:",
            scenario["test_name"]
        )


        print(
            "Expected:",
            scenario["expected"]
        )


        print(
            "Actual:",
            scenario["actual"]
        )


        print(
            "Framework Result:",
            result_symbol
        )


        if (
            scenario[
                "healing_attempts"
            ]
            >
            0
        ):

            print(
                "Self-Healing Recovery:",
                (
                    f"{scenario['healing_successes']}"
                    f"/"
                    f"{scenario['healing_attempts']}"
                )
            )


    # ========================================================
    # FAILURE REASONS
    # ========================================================

    if metrics[
        "failure_reasons"
    ]:

        print(
            "\nEXECUTION FAILURE REASONS"
        )

        print(
            "-" * 72
        )


        for (
            reason,
            count
        ) in metrics[
            "failure_reasons"
        ].items():

            print(
                f"{reason}: {count}"
            )


    print(
        "\n"
        +
        "=" * 72
    )


# ============================================================
# MAIN
# ============================================================

def main():

    print(
        "\nScanning VisionQA test scenarios..."
    )


    reports = (
        load_execution_reports()
    )


    if not reports:

        print(
            "No execution reports found."
        )

        return


    print(
        f"Found {len(reports)} execution reports."
    )


    metrics, scenario_results = (

        evaluate_reports(
            reports
        )

    )


    print_results(
        metrics,
        scenario_results
    )


if __name__ == "__main__":

    main()