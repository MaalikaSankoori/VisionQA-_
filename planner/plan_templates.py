LOGIN_PLAN = {
    "url": "https://practicetestautomation.com/practice-test-login/",
    "actions": [
        {
            "action": "fill",
            "locator": "#username",
            "value": "student"
        },
        {
            "action": "fill",
            "locator": "#password",
            "value": "Password123"
        },
        {
            "action": "click",
            "locator": "#submit"
        }
    ],
    "expected_result": "User successfully logs in"
}