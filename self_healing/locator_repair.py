from automation.locator_resolver import (
    create_memory_key,
    load_locator_memory,
    save_locator_memory,
)


def repair_locator_from_coordinates(
    page,
    target,
    action_type,
    pixel_x,
    pixel_y,
):
    """
    Inspect the DOM element at UGround coordinates, generate a stable
    reusable locator, validate it, and persist it in locator memory.
    """

    try:

        element_data = page.evaluate(
            """
            ([x, y]) => {
                let element = document.elementFromPoint(x, y);

                if (!element) {
                    return null;
                }

                const interactiveParent = element.closest(
                    'button, a, input, textarea, select, ' +
                    '[role="button"], [role="link"], ' +
                    '[role="textbox"], [role="checkbox"], ' +
                    '[role="combobox"], [contenteditable="true"]'
                );

                if (interactiveParent) {
                    element = interactiveParent;
                }

                let semanticRole = element.getAttribute("role") || "";

                if (!semanticRole) {
                    const tag = element.tagName.toLowerCase();

                    if (tag === "button") {
                        semanticRole = "button";
                    } else if (tag === "a" && element.hasAttribute("href")) {
                        semanticRole = "link";
                    } else if (
                        tag === "textarea" ||
                        (tag === "input" &&
                         !["button", "submit", "reset", "checkbox", "radio"]
                         .includes((element.type || "").toLowerCase()))
                    ) {
                        semanticRole = "textbox";
                    } else if (
                        tag === "input" &&
                        (element.type || "").toLowerCase() === "checkbox"
                    ) {
                        semanticRole = "checkbox";
                    } else if (tag === "select") {
                        semanticRole = "combobox";
                    }
                }

                return {
                    tag: element.tagName.toLowerCase(),
                    id: element.id || "",
                    name: element.getAttribute("name") || "",
                    dataTestId: element.getAttribute("data-testid") || "",
                    dataTest: element.getAttribute("data-test") || "",
                    ariaLabel: element.getAttribute("aria-label") || "",
                    placeholder: element.getAttribute("placeholder") || "",
                    role: semanticRole,
                    type: element.getAttribute("type") || "",
                    text: (element.innerText || element.value || "").trim()
                };
            }
            """,
            [pixel_x, pixel_y],
        )

        if not element_data:

            return {
                "success": False,
                "reason": "no_dom_element_at_coordinates",
            }

        target_validation = validate_target_match(
            target=target,
            action_type=action_type,
            element_data=element_data,
        )

        if not target_validation["passed"]:

            return {
                "success": False,
                "reason": "target_semantic_mismatch",
                "element_data": element_data,
                "target_validation": target_validation,
            }

        candidates = []

        element_id = element_data.get("id")

        if element_id:

            candidates.append(
                {
                    "selector_type": "css",
                    "selector": f"#{css_escape(element_id)}",
                    "strategy": "repaired-id",
                }
            )

        data_test_id = element_data.get(
            "dataTestId"
        )

        if data_test_id:

            candidates.append(
                {
                    "selector_type": "css",
                    "selector": (
                        '[data-testid="'
                        + escape_attribute(data_test_id)
                        + '"]'
                    ),
                    "strategy": "repaired-data-testid",
                }
            )

        data_test = element_data.get(
            "dataTest"
        )

        if data_test:

            candidates.append(
                {
                    "selector_type": "css",
                    "selector": (
                        '[data-test="'
                        + escape_attribute(data_test)
                        + '"]'
                    ),
                    "strategy": "repaired-data-test",
                }
            )

        tag = element_data.get(
            "tag"
        )

        name_attribute = element_data.get(
            "name"
        )

        if tag and name_attribute:

            candidates.append(
                {
                    "selector_type": "css",
                    "selector": (
                        f'{tag}[name="'
                        + escape_attribute(name_attribute)
                        + '"]'
                    ),
                    "strategy": "repaired-name",
                }
            )

        aria_label = element_data.get(
            "ariaLabel"
        )

        if aria_label:

            candidates.append(
                {
                    "selector_type": "css",
                    "selector": (
                        '[aria-label="'
                        + escape_attribute(aria_label)
                        + '"]'
                    ),
                    "strategy": "repaired-aria-label",
                }
            )

        placeholder = element_data.get(
            "placeholder"
        )

        if placeholder:

            candidates.append(
                {
                    "selector_type": "css",
                    "selector": (
                        '[placeholder="'
                        + escape_attribute(placeholder)
                        + '"]'
                    ),
                    "strategy": "repaired-placeholder",
                }
            )

        role = element_data.get(
            "role"
        )

        accessible_name = normalize_accessible_name(
            element_data.get(
                "ariaLabel"
            )
            or element_data.get(
                "text"
            )
        )

        if role and accessible_name:

            candidates.append(
                {
                    "selector_type": "role",
                    "role": role,
                    "name": accessible_name,
                    "strategy": "repaired-role",
                }
            )

        for candidate_data in candidates:

            try:

                if candidate_data[
                    "selector_type"
                ] == "role":

                    locator = page.get_by_role(
                        candidate_data["role"],
                        name=candidate_data["name"],
                        exact=True,
                    )

                else:

                    locator = page.locator(
                        candidate_data["selector"]
                    )

                if locator.count() != 1:

                    continue

                candidate = locator.first

                if not candidate.is_visible(
                    timeout=1500
                ):

                    continue

                memory = load_locator_memory()

                memory_key = create_memory_key(
                    page,
                    target,
                    action_type,
                )

                old_locator = memory.get(
                    memory_key
                )

                memory_entry = {
                    "target": target,
                    "action": action_type,
                    "strategy": candidate_data[
                        "strategy"
                    ],
                    "selector_type": candidate_data[
                        "selector_type"
                    ],
                    "repaired": True,
                    "previous_selector": (
                        get_previous_locator_description(
                            old_locator
                        )
                    ),
                }

                if candidate_data[
                    "selector_type"
                ] == "role":

                    memory_entry[
                        "role"
                    ] = candidate_data[
                        "role"
                    ]

                    memory_entry[
                        "name"
                    ] = candidate_data[
                        "name"
                    ]

                else:

                    memory_entry[
                        "selector"
                    ] = candidate_data[
                        "selector"
                    ]

                memory[
                    memory_key
                ] = memory_entry

                save_locator_memory(
                    memory
                )

                return {
                    "success": True,
                    "selector_type":
                        candidate_data[
                            "selector_type"
                        ],
                    "selector":
                        candidate_data.get(
                            "selector"
                        ),
                    "role":
                        candidate_data.get(
                            "role"
                        ),
                    "name":
                        candidate_data.get(
                            "name"
                        ),
                    "strategy":
                        candidate_data[
                            "strategy"
                        ],
                    "previous_selector":
                        get_previous_locator_description(
                            old_locator
                        ),
                    "element_data":
                        element_data,
                }

            except Exception:

                continue

        return {
            "success": False,
            "reason": "no_unique_stable_selector",
            "element_data": element_data,
        }

    except Exception as error:

        return {
            "success": False,
            "reason": "locator_repair_error",
            "error": str(error),
        }


def validate_target_match(
    target,
    action_type,
    element_data,
):
    """
    Conservatively reject obvious semantic mismatches between the
    requested target and the DOM element found at UGround coordinates.

    This is intentionally not overly strict. It rejects clear conflicts
    such as requesting a video thumbnail but finding a "Visit site" link,
    while allowing generic targets such as "Search input bar".
    """

    target_text = normalize_for_matching(
        target
    )

    element_text = normalize_for_matching(
        " ".join(
            [
                str(element_data.get("text") or ""),
                str(element_data.get("ariaLabel") or ""),
                str(element_data.get("placeholder") or ""),
                str(element_data.get("name") or ""),
                str(element_data.get("role") or ""),
                str(element_data.get("tag") or ""),
                str(element_data.get("type") or ""),
            ]
        )
    )

    target_tokens = meaningful_tokens(
        target_text
    )

    element_tokens = meaningful_tokens(
        element_text
    )

    overlap = sorted(
        target_tokens.intersection(
            element_tokens
        )
    )

    role = str(
        element_data.get("role") or ""
    ).lower()

    tag = str(
        element_data.get("tag") or ""
    ).lower()

    action_type = str(
        action_type or ""
    ).lower()

    # Fill/type actions must resolve to editable controls.
    if action_type in {
        "fill",
        "type",
    }:

        editable = (
            role in {
                "textbox",
                "combobox",
            }
            or tag in {
                "input",
                "textarea",
            }
        )

        if not editable:

            return {
                "passed": False,
                "confidence": 1.0,
                "reason": (
                    "The requested action requires an editable control, "
                    "but the grounded DOM element is not editable."
                ),
                "target": target,
                "element_summary": element_text,
                "overlap": overlap,
            }

    # Explicit input/search targets should map to input-like elements.
    if any(
        phrase in target_text
        for phrase in [
            "input",
            "search bar",
            "search field",
            "search input",
            "textbox",
            "text box",
        ]
    ):

        input_like = (
            role in {
                "textbox",
                "combobox",
            }
            or tag in {
                "input",
                "textarea",
            }
        )

        if not input_like:

            return {
                "passed": False,
                "confidence": 0.95,
                "reason": (
                    "The requested target is input-like, but the grounded "
                    "DOM element is not an input or textbox."
                ),
                "target": target,
                "element_summary": element_text,
                "overlap": overlap,
            }

    # Reject known obvious conflicts. This catches the observed YouTube
    # failure where "First video thumbnail" grounded to "Visit site".
    conflict_pairs = [
        (
            {
                "video",
                "thumbnail",
            },
            {
                "visit",
                "site",
                "sponsored",
                "ad",
                "advertisement",
            },
        ),
        (
            {
                "button",
            },
            {
                "input",
                "textbox",
            },
        ),
    ]

    for expected_words, conflicting_words in conflict_pairs:

        if (
            target_tokens.intersection(
                expected_words
            )
            and element_tokens.intersection(
                conflicting_words
            )
        ):

            return {
                "passed": False,
                "confidence": 0.95,
                "reason": (
                    "The grounded DOM element has semantics that conflict "
                    "with the requested target."
                ),
                "target": target,
                "element_summary": element_text,
                "overlap": overlap,
            }

    # If the target contains distinctive words and none appear in the
    # candidate element, reject only when both sides have enough semantic
    # information to make the mismatch meaningful.
    generic_words = {
        "first",
        "second",
        "third",
        "the",
        "a",
        "an",
        "in",
        "on",
        "of",
        "to",
        "from",
        "result",
        "results",
        "field",
        "bar",
        "button",
        "link",
        "input",
    }

    distinctive_target_tokens = (
        target_tokens
        - generic_words
    )

    if (
        len(distinctive_target_tokens) >= 2
        and len(element_tokens) >= 2
        and not distinctive_target_tokens.intersection(
            element_tokens
        )
    ):

        return {
            "passed": False,
            "confidence": 0.75,
            "reason": (
                "The grounded DOM element does not share meaningful "
                "semantics with the requested target."
            ),
            "target": target,
            "element_summary": element_text,
            "overlap": overlap,
        }

    return {
        "passed": True,
        "confidence": (
            0.9
            if overlap
            else 0.65
        ),
        "reason": (
            "The grounded DOM element is semantically compatible "
            "with the requested target."
        ),
        "target": target,
        "element_summary": element_text,
        "overlap": overlap,
    }


def normalize_for_matching(
    value
):
    """
    Normalize text for lightweight semantic target matching.
    """

    import re

    text = str(
        value or ""
    ).lower()

    text = re.sub(
        r"[^a-z0-9]+",
        " ",
        text,
    )

    return " ".join(
        text.split()
    )


def meaningful_tokens(
    value
):
    """
    Convert normalized text into a small set of meaningful tokens.
    """

    stop_words = {
        "the",
        "a",
        "an",
        "in",
        "on",
        "at",
        "of",
        "to",
        "for",
        "with",
        "and",
        "or",
        "from",
    }

    return {
        token
        for token in str(value).split()
        if (
            len(token) > 1
            and token not in stop_words
        )
    }


def normalize_accessible_name(
    value
):
    """
    Normalize visible text for Playwright role-based locator memory.
    """

    if not value:

        return ""

    return " ".join(
        str(value).split()
    )


def get_previous_locator_description(
    old_locator
):
    """
    Return the old saved locator in a readable form.
    """

    if not old_locator:

        return None

    if old_locator.get(
        "selector_type"
    ) == "role":

        return {
            "selector_type": "role",
            "role": old_locator.get(
                "role"
            ),
            "name": old_locator.get(
                "name"
            ),
        }

    return old_locator.get(
        "selector"
    )


def escape_attribute(
    value
):
    """
    Escape a value used inside a quoted CSS attribute selector.
    """

    return (
        str(value)
        .replace("\\", "\\\\")
        .replace('"', '\\"')
    )


def css_escape(
    value
):
    """
    Basic CSS ID escaping.
    """

    value = str(
        value
    )

    escaped = ""

    for character in value:

        if (
            character.isalnum()
            or character in [
                "-",
                "_",
            ]
        ):

            escaped += character

        else:

            escaped += (
                "\\"
                + character
            )

    return escaped
