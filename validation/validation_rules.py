VALIDATION_RULES = {

    "login": {

        "expected_url_contains":
        "logged-in-successfully",

        "required_elements": [

            ".post-title",

            ".wp-block-button"
        ]
    },

    "search": {

        "expected_url_contains":
        "search",

        "required_elements": [

            "#search"
        ]
    }
}