import re


def parse_task(task):

    result = {}

    username_match = re.search(
        r"username\s+(\S+)",
        task,
        re.IGNORECASE
    )

    password_match = re.search(
        r"password\s+(\S+)",
        task,
        re.IGNORECASE
    )

    if username_match:
        result["username"] = (
            username_match.group(1)
        )

    if password_match:
        result["password"] = (
            password_match.group(1)
        )

    return result