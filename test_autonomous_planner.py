import json

from planner.autonomous_planner import generate_autonomous_plan
from automation.autonomous_executor import execute_autonomous_plan


def main():

    print("\n" + "=" * 60)
    print("VISIONQA AUTONOMOUS UI TESTING")
    print("=" * 60)

    # --------------------------------------------------------
    # Get URL from user
    # --------------------------------------------------------

    url = input("\nEnter website URL: ").strip()

    if not url:
        print("\nError: URL cannot be empty.")
        return

    if not url.startswith(("http://", "https://")):
        url = "https://" + url


    # --------------------------------------------------------
    # Get testing prompt from user
    # --------------------------------------------------------

    print("\nEnter your testing instruction:")
    user_prompt = input("> ").strip()

    if not user_prompt:
        print("\nError: Testing instruction cannot be empty.")
        return


    # --------------------------------------------------------
    # Generate autonomous test plan
    # --------------------------------------------------------

    print("\nGenerating autonomous test plan...")

    try:

        plan = generate_autonomous_plan(
            url=url,
            testing_prompt=user_prompt
        )

    except Exception as error:

        print("\nFailed to generate test plan.")
        print(error)

        return


    # --------------------------------------------------------
    # Execute autonomous test
    # --------------------------------------------------------

    print("\nStarting autonomous browser execution...")

    try:

        result = execute_autonomous_plan(plan)

    except Exception as error:

        print("\nTest execution failed.")
        print(error)

        return


    # --------------------------------------------------------
    # Clean final result
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print(
        f"FINAL RESULT: "
        f"{result.get('test_status', 'UNKNOWN')}"
    )
    print("=" * 60)

    if result.get("self_healing_used"):

        print("Self-healing: USED")

    else:

        print("Self-healing: NOT REQUIRED")


    validation = result.get("validation")

    if validation:

        print(
            "Validation:",
            validation.get(
                "reason",
                "No validation reason available."
            )
        )


    print(
        "\nFinal screenshot:",
        result.get("final_screenshot")
    )

    print(
        "Execution report:",
        result.get("execution_report")
    )

    print(
        "Execution video:",
        result.get("video")
    )


if __name__ == "__main__":
    main()