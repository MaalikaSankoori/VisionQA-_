from planner.plan_templates import (
    LOGIN_PLAN,
    SEARCH_PLAN
)

TASK_REGISTRY = {

    "login": {

        "keywords": [
            "login",
            "sign in",
            "log in"
        ],

        "plan": LOGIN_PLAN,

        "validation_rule":
        "login"
    },

    "search": {

        "keywords": [
            "search",
            "find",
            "look up"
        ],

        "plan": SEARCH_PLAN,

        "validation_rule":
        "search"
    }
}