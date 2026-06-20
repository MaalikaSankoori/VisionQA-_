import json

def generate_plan(task):

    if "login" in task.lower():

        return {
            "url":
            "https://practicetestautomation.com/practice-test-login/",

            "actions":[

                {
                    "action":"fill",
                    "locator":"#username",
                    "value":"student"
                },

                {
                    "action":"fill",
                    "locator":"#password",
                    "value":"Password123"
                },

                {
                    "action":"click",
                    "locator":"#submit"
                }
            ],

            "expected_result":
            "User successfully logs in"
        }

    raise Exception(
        "Planner cannot understand task"
    )