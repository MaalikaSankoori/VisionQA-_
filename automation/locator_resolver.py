import json
import os
import re


# ============================================================
# LOCATOR MEMORY CONFIGURATION
# ============================================================

LOCATOR_MEMORY_DIRECTORY = os.path.join(
    "self_healing",
    "locator_memory"
)

LOCATOR_MEMORY_FILE = os.path.join(
    LOCATOR_MEMORY_DIRECTORY,
    "locator_memory.json"
)


# ============================================================
# INITIALIZE LOCATOR MEMORY
# ============================================================

def initialize_locator_memory():

    os.makedirs(
        LOCATOR_MEMORY_DIRECTORY,
        exist_ok=True
    )

    if not os.path.exists(
        LOCATOR_MEMORY_FILE
    ):

        with open(
            LOCATOR_MEMORY_FILE,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                {},
                file,
                indent=4
            )


# ============================================================
# LOAD LOCATOR MEMORY
# ============================================================

def load_locator_memory():

    initialize_locator_memory()

    try:

        with open(
            LOCATOR_MEMORY_FILE,
            "r",
            encoding="utf-8"
        ) as file:

            data = json.load(
                file
            )

            if isinstance(
                data,
                dict
            ):

                return data

    except Exception:

        pass

    return {}


# ============================================================
# SAVE LOCATOR MEMORY
# ============================================================

def save_locator_memory(
    memory
):

    initialize_locator_memory()

    with open(
        LOCATOR_MEMORY_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            memory,
            file,
            indent=4,
            ensure_ascii=False
        )


# ============================================================
# CREATE MEMORY KEY
# ============================================================

def create_memory_key(
    page,
    target,
    action_type
):

    try:

        hostname = re.sub(
            r"^https?://",
            "",
            page.url
        ).split(
            "/"
        )[0]

    except Exception:

        hostname = "unknown"

    target_key = re.sub(
        r"\s+",
        " ",
        str(
            target
        ).lower().strip()
    )

    action_key = str(
        action_type
    ).lower().strip()

    return (
        f"{hostname}"
        f"::{action_key}"
        f"::{target_key}"
    )


# ============================================================
# BUILD STABLE SELECTOR
# ============================================================

def build_stable_selector(
    locator
):

    try:

        element = locator.element_handle(
            timeout=1500
        )

        if element is None:

            return None

        attributes = element.evaluate(
            """
            element => ({
                id: element.id || "",
                name: element.getAttribute("name") || "",
                dataTestId:
                    element.getAttribute("data-testid") || "",
                dataTest:
                    element.getAttribute("data-test") || "",
                ariaLabel:
                    element.getAttribute("aria-label") || "",
                placeholder:
                    element.getAttribute("placeholder") || "",
                type:
                    element.getAttribute("type") || "",
                tag:
                    element.tagName.toLowerCase()
            })
            """
        )

        element_id = attributes.get(
            "id"
        )

        if element_id:

            return {
                "selector_type":
                    "css",

                "selector":
                    f"#{element_id}"
            }


        data_test_id = attributes.get(
            "dataTestId"
        )

        if data_test_id:

            return {
                "selector_type":
                    "css",

                "selector":
                    (
                        '[data-testid="'
                        f'{data_test_id}'
                        '"]'
                    )
            }


        data_test = attributes.get(
            "dataTest"
        )

        if data_test:

            return {
                "selector_type":
                    "css",

                "selector":
                    (
                        '[data-test="'
                        f'{data_test}'
                        '"]'
                    )
            }


        element_name = attributes.get(
            "name"
        )

        if element_name:

            tag = attributes.get(
                "tag",
                "*"
            )

            return {
                "selector_type":
                    "css",

                "selector":
                    (
                        f'{tag}[name="'
                        f'{element_name}'
                        '"]'
                    )
            }


        aria_label = attributes.get(
            "ariaLabel"
        )

        if aria_label:

            return {
                "selector_type":
                    "css",

                "selector":
                    (
                        '[aria-label="'
                        f'{aria_label}'
                        '"]'
                    )
            }


        placeholder = attributes.get(
            "placeholder"
        )

        if placeholder:

            return {
                "selector_type":
                    "css",

                "selector":
                    (
                        '[placeholder="'
                        f'{placeholder}'
                        '"]'
                    )
            }


    except Exception:

        pass


    return None


# ============================================================
# TRY SAVED LOCATOR
# ============================================================

def try_saved_locator(
    page,
    target,
    action_type
):

    memory = load_locator_memory()

    memory_key = create_memory_key(
        page,
        target,
        action_type
    )

    saved_locator = memory.get(
        memory_key
    )

    if not saved_locator:

        return (
            None,
            None
        )

    selector_type = saved_locator.get(
        "selector_type",
        "css"
    )

    try:

        if selector_type == "role":

            role = saved_locator.get(
                "role"
            )

            name = saved_locator.get(
                "name"
            )

            if not role or not name:

                return (
                    None,
                    "saved-locator-failed"
                )

            locator = page.get_by_role(
                role,
                name=name,
                exact=True
            )

        else:

            selector = saved_locator.get(
                "selector"
            )

            if not selector:

                return (
                    None,
                    "saved-locator-failed"
                )

            locator = page.locator(
                selector
            )

        if locator.count() == 0:

            return (
                None,
                "saved-locator-failed"
            )

        candidate = locator.first

        if candidate.is_visible(
            timeout=1500
        ):

            return (
                candidate,
                "saved-locator"
            )

    except Exception:

        pass

    return (
        None,
        "saved-locator-failed"
    )


# ============================================================
# REMEMBER SUCCESSFUL LOCATOR
# ============================================================

def remember_locator(
    page,
    target,
    action_type,
    locator,
    strategy
):

    selector_data = build_stable_selector(
        locator
    )

    if not selector_data:

        return


    memory = load_locator_memory()

    memory_key = create_memory_key(
        page,
        target,
        action_type
    )


    memory[
        memory_key
    ] = {

        "target":
            target,

        "action":
            action_type,

        "strategy":
            strategy,

        "selector_type":
            selector_data.get(
                "selector_type"
            ),

        "selector":
            selector_data.get(
                "selector"
            )
    }


    save_locator_memory(
        memory
    )


# ============================================================
# CLEAN TARGET
# ============================================================

def clean_target(
    target,
    action_type
):

    target_lower = str(
        target
    ).lower().strip()


    if action_type == "fill":

        target_lower = (
            target_lower
            .replace(
                "input field",
                ""
            )
            .replace(
                "input",
                ""
            )
            .replace(
                "field",
                ""
            )
            .replace(
                "textbox",
                ""
            )
            .strip()
        )


    elif action_type == "click":

        target_lower = (
            target_lower
            .replace(
                "button",
                ""
            )
            .replace(
                "link",
                ""
            )
            .strip()
        )


    elif action_type in [
        "check",
        "uncheck"
    ]:

        target_lower = (
            target_lower
            .replace(
                "checkbox",
                ""
            )
            .replace(
                "check box",
                ""
            )
            .strip()
        )


    elif action_type == "select":

        target_lower = (
            target_lower
            .replace(
                "dropdown",
                ""
            )
            .replace(
                "select",
                ""
            )
            .replace(
                "menu",
                ""
            )
            .strip()
        )


    elif action_type == "press":

        target_lower = (
            target_lower
            .replace(
                "input field",
                ""
            )
            .replace(
                "field",
                ""
            )
            .replace(
                "textbox",
                ""
            )
            .strip()
        )


    return target_lower


# ============================================================
# DYNAMIC SEMANTIC LOCATOR
# ============================================================

def find_semantic_locator(
    page,
    target,
    action_type
):

    simplified_target = clean_target(
        target,
        action_type
    )

    candidates = []


    # ========================================================
    # FILL
    # ========================================================

    if action_type in [
        "fill",
        "type"
    ]:

        candidates.extend(
            [

                (
                    page.get_by_label(
                        simplified_target,
                        exact=False
                    ),
                    "label"
                ),

                (
                    page.get_by_placeholder(
                        simplified_target,
                        exact=False
                    ),
                    "placeholder"
                ),

                (
                    page.get_by_role(
                        "textbox",
                        name=simplified_target,
                        exact=False
                    ),
                    "textbox-role"
                )

            ]
        )


    # ========================================================
    # CLICK
    # ========================================================

    elif action_type == "click":

        candidates.extend(
            [

                (
                    page.get_by_role(
                        "button",
                        name=simplified_target,
                        exact=False
                    ),
                    "button-role"
                ),

                (
                    page.get_by_role(
                        "link",
                        name=simplified_target,
                        exact=False
                    ),
                    "link-role"
                )

            ]
        )


    # ========================================================
    # CHECKBOX
    # ========================================================

    elif action_type in [
        "check",
        "uncheck"
    ]:

        candidates.extend(
            [

                (
                    page.get_by_role(
                        "checkbox",
                        name=simplified_target,
                        exact=False
                    ),
                    "checkbox-role"
                ),

                (
                    page.get_by_label(
                        simplified_target,
                        exact=False
                    ),
                    "checkbox-label"
                )

            ]
        )


    # ========================================================
    # SELECT
    # ========================================================

    elif action_type == "select":

        candidates.extend(
            [

                (
                    page.get_by_label(
                        simplified_target,
                        exact=False
                    ),
                    "select-label"
                ),

                (
                    page.get_by_role(
                        "combobox",
                        name=simplified_target,
                        exact=False
                    ),
                    "combobox-role"
                )

            ]
        )


    # ========================================================
    # PRESS
    # ========================================================

    elif action_type == "press":

        candidates.extend(
            [

                (
                    page.get_by_label(
                        simplified_target,
                        exact=False
                    ),
                    "label"
                ),

                (
                    page.get_by_placeholder(
                        simplified_target,
                        exact=False
                    ),
                    "placeholder"
                ),

                (
                    page.get_by_role(
                        "textbox",
                        name=simplified_target,
                        exact=False
                    ),
                    "textbox-role"
                )

            ]
        )


    # ========================================================
    # TEST CANDIDATES
    # ========================================================

    for locator, strategy in candidates:

        try:

            if locator.count() == 0:

                continue


            candidate = locator.first


            if candidate.is_visible(
                timeout=1500
            ):

                return (
                    candidate,
                    strategy
                )


        except Exception:

            continue


    return (
        None,
        None
    )


# ============================================================
# MAIN LOCATOR RESOLVER
# ============================================================

def resolve_locator(
    page,
    target,
    action_type
):

    # --------------------------------------------------------
    # STEP 1:
    # Try locator learned during previous successful execution
    # --------------------------------------------------------

    (
        saved_locator,
        saved_strategy
    ) = try_saved_locator(
        page,
        target,
        action_type
    )


    if saved_locator is not None:

        return (
            saved_locator,
            saved_strategy
        )


    # --------------------------------------------------------
    # IMPORTANT SELF-HEALING BEHAVIOUR
    #
    # If we already had a saved locator and it has now failed,
    # we DO NOT silently rediscover the element semantically.
    #
    # The website has potentially changed.
    #
    # Returning None causes autonomous_executor.py to invoke
    # UGround self-healing.
    # --------------------------------------------------------

    if saved_strategy == "saved-locator-failed":

        return (
            None,
            "saved-locator-failed"
        )


    # --------------------------------------------------------
    # STEP 2:
    # No locator has ever been learned for this target.
    # Find it normally using semantic Playwright locators.
    # --------------------------------------------------------

    (
        locator,
        strategy
    ) = find_semantic_locator(
        page,
        target,
        action_type
    )


    if locator is None:

        return (
            None,
            None
        )


    # --------------------------------------------------------
    # STEP 3:
    # Remember the successful locator for future executions.
    # --------------------------------------------------------

    remember_locator(
        page,
        target,
        action_type,
        locator,
        strategy
    )


    return (
        locator,
        strategy
    )