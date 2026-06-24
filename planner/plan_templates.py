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

SEARCH_PLAN = {

    "url": "https://duckduckgo.com",

    "actions": [

        {
            "action": "fill",
            "locator": "textarea[name='q']",
            "value": "VisionQA"
        },

        {
            "action": "press",
            "locator": "textarea[name='q']",
            "key": "Enter"
        }
    ],

    "expected_result":
    "Search results are displayed"
}