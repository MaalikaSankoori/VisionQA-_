import os
import re
import json
import time
import hashlib
from datetime import datetime

from dotenv import load_dotenv
from google import genai
from playwright.sync_api import sync_playwright

from automation.locator_resolver import resolve_locator
from self_healing.uground_client import ground_element
from reporting.bug_report_generator import generate_bug_report
from self_healing.locator_repair import (
    repair_locator_from_coordinates,
)

# ============================================================
# ENVIRONMENT SETUP
# ============================================================

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError(
        "GEMINI_API_KEY was not found in the .env file."
    )

client = genai.Client(
    api_key=GEMINI_API_KEY
)


# ============================================================
# CONFIGURATION
# ============================================================

ACTION_DELAY_SECONDS = 2

VIEWPORT_WIDTH = 1280
VIEWPORT_HEIGHT = 900

GEMINI_MODEL = "gemini-3.1-flash-lite"


# ============================================================
# CREATE RUN DIRECTORY
# ============================================================

def create_run_directory():

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    run_directory = os.path.join(
        "artifacts",
        f"run_{timestamp}"
    )

    screenshots_directory = os.path.join(
        run_directory,
        "screenshots"
    )

    video_directory = os.path.join(
        run_directory,
        "video"
    )

    os.makedirs(
        screenshots_directory,
        exist_ok=True
    )

    os.makedirs(
        video_directory,
        exist_ok=True
    )

    return (
        run_directory,
        screenshots_directory,
        video_directory
    )


# ============================================================
# SAFE SCREENSHOT
# ============================================================

def save_screenshot(
    page,
    screenshot_path,
    full_page=False
):

    try:

        page.screenshot(
            path=screenshot_path,
            full_page=full_page
        )

        return screenshot_path

    except Exception:

        return None


# ============================================================
# CAPTURE PAGE STATE
# ============================================================

def capture_page_state(page):

    try:
        url = page.url
    except Exception:
        url = ""

    try:
        title = page.title()
    except Exception:
        title = ""

    try:

        body_text = page.locator(
            "body"
        ).inner_text(
            timeout=3000
        )

    except Exception:

        body_text = ""

    body_text = re.sub(
        r"\s+",
        " ",
        body_text
    ).strip()

    text_hash = hashlib.md5(
        body_text.encode(
            "utf-8",
            errors="ignore"
        )
    ).hexdigest()

    return {
        "url": url,
        "title": title,
        "text": body_text,
        "text_hash": text_hash
    }


# ============================================================
# VERIFY WHETHER CLICK HAD AN EFFECT
# ============================================================

def verify_click_effect(
    before_state,
    after_state,
    page=None,
    target=""
):
    """
    Verify whether a click produced a meaningful effect.

    Navigation/search controls may succeed by focusing or revealing
    an editable control even when URL, title, and body text do not change.
    """

    signals = []

    if before_state["url"] != after_state["url"]:
        signals.append("url_changed")

    if before_state["title"] != after_state["title"]:
        signals.append("title_changed")

    if before_state["text_hash"] != after_state["text_hash"]:
        signals.append("page_content_changed")

    if page is not None:
        try:
            active_info = page.evaluate(
                """
                () => {
                    const el = document.activeElement;
                    if (!el) return null;
                    return {
                        tag: (el.tagName || "").toLowerCase(),
                        role: el.getAttribute("role") || "",
                        contenteditable: el.getAttribute("contenteditable") || ""
                    };
                }
                """
            )

            if active_info and (
                active_info.get("tag") in {"input", "textarea", "select"}
                or active_info.get("role") in {"textbox", "combobox", "searchbox"}
                or active_info.get("contenteditable") == "true"
            ):
                signals.append("editable_control_focused")
        except Exception:
            pass

        normalized_target = str(target or "").lower()

        if any(
            term in normalized_target
            for term in ("search", "tab", "navigation", "sidebar", "menu")
        ):
            try:
                editable_count = page.locator(
                    'input:visible, textarea:visible, '
                    '[contenteditable="true"]:visible, '
                    '[role="textbox"]:visible, '
                    '[role="combobox"]:visible, '
                    '[role="searchbox"]:visible'
                ).count()

                if editable_count > 0:
                    signals.append("editable_control_available")
            except Exception:
                pass

    if "url_changed" in signals or "title_changed" in signals:
        return True, {
            "passed": True,
            "strength": "strong",
            "signals": signals,
            "reason": "The click produced a strong navigation or page-state signal.",
        }

    if (
        "editable_control_focused" in signals
        or "editable_control_available" in signals
    ):
        return True, {
            "passed": True,
            "strength": "strong",
            "signals": signals,
            "reason": (
                "The click activated navigation/search UI and an editable "
                "control is now focused or available."
            ),
        }

    if "page_content_changed" in signals:
        return True, {
            "passed": True,
            "strength": "weak",
            "signals": signals,
            "reason": (
                "Visible page content changed after the click. Final "
                "expected-result validation confirms overall success."
            ),
        }

    return False, {
        "passed": False,
        "strength": "none",
        "signals": signals,
        "reason": (
            "The click produced no detectable navigation, visible-content "
            "change, or interactive-control activation."
        ),
    }


# ============================================================
# VERIFY WHETHER PRESS HAD AN EFFECT
# ============================================================

def verify_press_effect(
    page,
    before_state,
    after_state,
    wait_ms=7000
):
    """
    Verify keyboard actions such as Enter using progressive polling.

    Dynamic web applications may update the URL, title, or visible content
    asynchronously. Poll the page state for a short period instead of relying
    on a single delayed snapshot.
    """

    def get_signals(before, after):
        signals = []

        if before["url"] != after["url"]:
            signals.append("url_changed")

        if before["title"] != after["title"]:
            signals.append("title_changed")

        if before["text_hash"] != after["text_hash"]:
            signals.append("page_content_changed")

        return signals

    def build_success(signals, delayed=False):
        if "url_changed" in signals or "title_changed" in signals:
            return True, {
                "passed": True,
                "strength": "strong",
                "signals": signals,
                "reason": (
                    "The press action produced a delayed navigation or "
                    "page-state transition."
                    if delayed
                    else
                    "The press action produced a navigation or page-state transition."
                ),
            }

        if "page_content_changed" in signals:
            return True, {
                "passed": True,
                "strength": "medium",
                "signals": signals,
                "reason": (
                    "The press action produced a meaningful visible-page "
                    "transition after stabilization."
                    if delayed
                    else
                    "The press action produced a meaningful visible-page transition."
                ),
            }

        return None

    # Check the state captured immediately after the action first.
    immediate_signals = get_signals(
        before_state,
        after_state
    )

    immediate_result = build_success(
        immediate_signals,
        delayed=False
    )

    if immediate_result:
        return immediate_result

    # Poll progressively because SPA navigation and dynamic search results
    # can appear several seconds after Enter is pressed.
    poll_interval_ms = 500
    elapsed_ms = 0
    latest_signals = immediate_signals

    while elapsed_ms < wait_ms:

        try:
            page.wait_for_timeout(
                poll_interval_ms
            )
        except Exception:
            time.sleep(
                poll_interval_ms / 1000
            )

        elapsed_ms += poll_interval_ms

        delayed_state = capture_page_state(
            page
        )

        latest_signals = get_signals(
            before_state,
            delayed_state
        )

        delayed_result = build_success(
            latest_signals,
            delayed=True
        )

        if delayed_result:
            return delayed_result

    return False, {
        "passed": False,
        "strength": "none",
        "signals": latest_signals,
        "reason": (
            "The press action produced no detectable navigation or "
            "meaningful visible-page transition within the verification window."
        ),
    }


# ============================================================
# EXECUTE NORMAL ACTION
# ============================================================

def execute_normal_action(
    locator,
    action,
    value
):

    if action in [
        "fill",
        "type"
    ]:

        locator.click()

        locator.fill(
            str(
                value or ""
            )
        )

    elif action == "click":

        locator.click()

    elif action == "check":

        locator.check()

    elif action == "uncheck":

        locator.uncheck()

    elif action == "select":

        locator.select_option(
            label=str(
                value
            )
        )

    elif action == "press":

        key = str(
            value or "Enter"
        )

        try:
            locator.focus()
        except Exception:
            locator.click()

        locator.press(
            key
        )

    else:

        raise ValueError(
            f"Unsupported action: {action}"
        )


# ============================================================
# TARGET SEMANTIC EFFECT VALIDATION
# ============================================================

def verify_target_semantic_effect(
    before_state,
    after_state,
    target
):
    """
    Validate whether a self-healed click produced a result that is
    semantically compatible with the intended target.

    General rules:
    - Reject clear navigation to an unrelated external website.
    - Accept same-site navigation for product/result/item/card targets.
    - Accept meaningful same-site URL or page-state changes.
    - Apply stronger checks for media/video targets.
    - Avoid rejecting valid visual/ordinal interactions when there is
      no strong contradictory evidence.
    """

    from urllib.parse import urlparse

    target_text = str(
        target or ""
    ).lower()

    before_url = str(
        before_state.get("url", "") or ""
    )

    after_url = str(
        after_state.get("url", "") or ""
    )

    after_title = str(
        after_state.get("title", "") or ""
    ).lower()

    after_text = str(
        after_state.get("text", "") or ""
    ).lower()


    # --------------------------------------------------------
    # GET HOST NAMES
    # --------------------------------------------------------

    try:

        before_host = (
            urlparse(before_url).hostname
            or ""
        ).lower().removeprefix(
            "www."
        )

        after_host = (
            urlparse(after_url).hostname
            or ""
        ).lower().removeprefix(
            "www."
        )

    except Exception:

        before_host = ""
        after_host = ""


    # --------------------------------------------------------
    # DETECT NAVIGATION
    # --------------------------------------------------------

    url_changed = (
        before_url
        and after_url
        and before_url != after_url
    )

    same_site = (
        before_host
        and after_host
        and (
            before_host == after_host
            or before_host.endswith(
                "." + after_host
            )
            or after_host.endswith(
                "." + before_host
            )
        )
    )

    external_navigation = (
        before_host
        and after_host
        and not same_site
    )


    # --------------------------------------------------------
    # VISUAL / ORDINAL TARGET DETECTION
    # --------------------------------------------------------

    visual_terms = (

        "thumbnail",
        "image",
        "photo",
        "picture",

        "result",
        "product",
        "item",
        "card",
        "tile",

        "first",
        "second",
        "third",

        "video",
        "track",
        "song"
    )


    requires_semantic_check = any(

        term in target_text

        for term in visual_terms
    )


    if not requires_semantic_check:

        return (
            True,
            "No additional target-semantic effect check required."
        )


    # --------------------------------------------------------
    # REJECT CLEAR EXTERNAL NAVIGATION
    # --------------------------------------------------------

    if external_navigation:

        return (

            False,

            (
                "The recovered click navigated to a different "
                "website and is inconsistent with the requested "
                "on-page target."
            )
        )


    # --------------------------------------------------------
    # PRODUCT / RESULT / ITEM TARGETS
    # --------------------------------------------------------

    commerce_terms = (

        "product",
        "result",
        "item",
        "card",
        "tile"
    )


    if any(

        term in target_text

        for term in commerce_terms
    ):

        # Opening a detail page on the same website is a valid
        # result of clicking a product/result/card.

        if same_site and url_changed:

            return (

                True,

                (
                    "The recovered click produced same-site "
                    "navigation consistent with opening the "
                    "requested product or result."
                )
            )


        # Some SPAs update the page without changing the URL.

        product_page_evidence = (

            "add to bag",
            "add to cart",
            "buy now",
            "select size",
            "choose size",
            "product details",
            "delivery options"
        )


        if any(

            evidence in after_text

            for evidence in product_page_evidence
        ):

            return (

                True,

                (
                    "The resulting page contains product-detail "
                    "evidence consistent with the requested target."
                )
            )


    # --------------------------------------------------------
    # VIDEO / MEDIA TARGETS
    # --------------------------------------------------------

    media_terms = (

        "video",
        "track",
        "song"
    )


    if any(

        term in target_text

        for term in media_terms
    ):

        media_evidence = (

            "watch",
            "video",
            "player",
            "playing",
            "pause",
            "track",
            "song"
        )


        combined_state = (

            after_url.lower()
            + " "
            + after_title
            + " "
            + after_text
        )


        if any(

            evidence in combined_state

            for evidence in media_evidence
        ):

            return (

                True,

                (
                    "The resulting page state is compatible "
                    "with the requested media target."
                )
            )


        # If the click caused navigation but there is no
        # evidence of the requested media target, reject it.

        if url_changed:

            return (

                False,

                (
                    "The recovered click changed the page but "
                    "the resulting state does not contain evidence "
                    "of the requested media target."
                )
            )


    # --------------------------------------------------------
    # GENERIC SAME-SITE VISUAL NAVIGATION
    # --------------------------------------------------------

    if same_site and url_changed:

        return (

            True,

            (
                "The recovered visual interaction produced a "
                "valid same-site navigation."
            )
        )


    # --------------------------------------------------------
    # NO CONTRADICTORY EVIDENCE
    # --------------------------------------------------------

    return (

        True,

        (
            "No contradictory target-semantic effect "
            "was detected."
        )
    )
# ============================================================
# GROUNDED TARGET VALIDATION + ALREADY-SATISFIED STATE
# ============================================================

def inspect_element_at_coordinates(page, pixel_x, pixel_y):
    """Return a compact semantic description of the element at a point."""
    try:
        return page.evaluate(
            """
            ([x, y]) => {
                let el = document.elementFromPoint(x, y);
                if (!el) return null;

                const interactive = el.closest(
                    'button, a, input, textarea, select, [role="button"], ' +
                    '[role="link"], [role="menuitem"], [role="tab"], ' +
                    '[role="option"], [contenteditable="true"]'
                );
                el = interactive || el;

                const text = (
                    el.innerText || el.textContent || el.value || ''
                ).replace(/\\s+/g, ' ').trim();

                return {
                    tag: (el.tagName || '').toLowerCase(),
                    text: text.slice(0, 300),
                    ariaLabel: el.getAttribute('aria-label') || '',
                    title: el.getAttribute('title') || '',
                    href: el.getAttribute('href') || '',
                    role: el.getAttribute('role') || '',
                    name: el.getAttribute('name') || '',
                    type: el.getAttribute('type') || ''
                };
            }
            """,
            [pixel_x, pixel_y]
        )
    except Exception:
        return None


def validate_grounded_control_semantics(target, element_data):
    """
    Reject only clear control-level contradictions before clicking.
    This is generic: action phrases such as "add to cart" must ground to an
    element expressing that full action, not merely a navigation item named
    "Cart" or "Bag".
    """
    if not element_data:
        return True, "No DOM element semantics were available at the grounded point."

    target_text = re.sub(r"\\s+", " ", str(target or "").lower()).strip()
    element_text = " ".join(
        str(element_data.get(key, "") or "")
        for key in ("text", "ariaLabel", "title", "href", "role", "name", "type")
    ).lower()
    element_text = re.sub(r"\\s+", " ", element_text).strip()

    add_intents = (
        "add to bag", "add to cart", "add to basket",
        "add item to bag", "add item to cart"
    )
    if any(intent in target_text for intent in add_intents):
        has_add = "add" in element_text
        has_container = any(word in element_text for word in ("bag", "cart", "basket"))
        if not (has_add and has_container):
            return False, (
                "Grounded element does not express the requested add-to-cart/bag action. "
                f"Observed element semantics: {element_text[:180]}"
            )

    checkout_intents = ("proceed to checkout", "checkout button", "go to checkout")
    if any(intent in target_text for intent in checkout_intents):
        if not any(word in element_text for word in ("checkout", "proceed", "place order")):
            return False, (
                "Grounded element does not express the requested checkout action. "
                f"Observed element semantics: {element_text[:180]}"
            )

    return True, "Grounded element semantics do not contradict the requested control action."


def is_action_already_satisfied(page, action, target):
    """Detect a small set of generic navigation states that are already active."""
    if str(action or "").lower().strip() != "click":
        return False, None

    target_text = re.sub(r"\\s+", " ", str(target or "").lower()).strip()
    try:
        state = capture_page_state(page)
    except Exception:
        return False, None

    url = str(state.get("url", "") or "").lower()
    text = str(state.get("text", "") or "").lower()
    title = str(state.get("title", "") or "").lower()
    combined = url + " " + title + " " + text[:5000]

    # Cart/bag navigation is already satisfied when the current state clearly
    # represents the cart/bag page. This prevents redundant no-effect clicks.
    if any(term in target_text for term in ("bag icon", "cart icon", "shopping bag", "open bag", "open cart")):
        url_cart = any(term in url for term in ("/cart", "/bag", "checkout/cart", "shopping-bag"))
        page_cart = any(term in combined for term in ("shopping bag", "your bag", "your cart", "cart summary"))
        if url_cart or page_cart:
            return True, "The requested cart/bag state is already active."

    # Checkout navigation is already satisfied if the browser is already in a
    # checkout/delivery/address stage.
    if any(term in target_text for term in ("checkout", "delivery details", "delivery address")):
        if any(term in combined for term in ("/checkout", "checkout", "delivery address", "delivery details")):
            return True, "The requested checkout/delivery state is already active."

    return False, None

# ============================================================
# MULTI-TAB / NEW-PAGE HANDLING
# ============================================================

def detect_new_active_page(context, current_page, pages_before, timeout_ms=4000):
    """Detect a new browser tab/window and return it as the active page."""
    deadline = time.time() + (timeout_ms / 1000)

    while time.time() < deadline:
        try:
            new_pages = [
                candidate
                for candidate in context.pages
                if not candidate.is_closed() and candidate not in pages_before
            ]

            if new_pages:
                new_page = new_pages[-1]

                try:
                    new_page.wait_for_load_state("domcontentloaded", timeout=5000)
                except Exception:
                    pass

                try:
                    new_page.bring_to_front()
                except Exception:
                    pass

                return new_page, True

        except Exception:
            pass

        time.sleep(0.2)

    return current_page, False


# ============================================================
# UGROUND SELF-HEALING
# ============================================================

def attempt_uground_self_healing(
    page,
    context,
    action,
    target,
    value,
    step_number,
    screenshots_directory
):

    print(
        "Self-healing with UGround..."
    )

    # --------------------------------------------------------
    # CAPTURE FAILURE STATE
    # --------------------------------------------------------

    failure_screenshot_path = os.path.join(
        screenshots_directory,
        f"{step_number:02d}_before_self_healing.png"
    )

    save_screenshot(
        page,
        failure_screenshot_path,
        full_page=False
    )

    # --------------------------------------------------------
    # ASK UGROUND TO FIND THE TARGET
    # --------------------------------------------------------

    grounding_result = ground_element(
        screenshot_path=
            failure_screenshot_path,

        target=
            target
    )

    if not grounding_result.get(
        "success",
        False
    ):

        healing_result_path = os.path.join(
            screenshots_directory,
            f"{step_number:02d}_after_self_healing_failed.png"
        )

        save_screenshot(
            page,
            healing_result_path,
            full_page=False
        )

        return {

            "success":
                False,

            "reason":
                "uground_failed",

            "error":
                grounding_result.get(
                    "error"
                ),

            "failure_screenshot":
                failure_screenshot_path,

            "healing_result_screenshot":
                healing_result_path
        }

    # --------------------------------------------------------
    # GET PREDICTED PIXEL COORDINATES
    # --------------------------------------------------------

    pixel_x = float(
        grounding_result[
            "pixel_x"
        ]
    )

    pixel_y = float(
        grounding_result[
            "pixel_y"
        ]
    )

    # --------------------------------------------------------
    # VALIDATE COORDINATES
    # --------------------------------------------------------

    viewport = page.viewport_size

    if viewport:

        if not (
            0
            <= pixel_x
            <= viewport["width"]

            and

            0
            <= pixel_y
            <= viewport["height"]
        ):

            healing_result_path = os.path.join(
                screenshots_directory,
                f"{step_number:02d}_after_self_healing_failed.png"
            )

            save_screenshot(
                page,
                healing_result_path,
                full_page=False
            )

            return {

                "success":
                    False,

                "reason":
                    "coordinates_outside_viewport",

                "pixel_x":
                    pixel_x,

                "pixel_y":
                    pixel_y,

                "failure_screenshot":
                    failure_screenshot_path,

                "healing_result_screenshot":
                    healing_result_path
            }

    try:

        before_healing_state = capture_page_state(
            page
        )

        # ----------------------------------------------------
        # MOVE MOUSE TO PREDICTED ELEMENT
        # ----------------------------------------------------

        page.mouse.move(
            pixel_x,
            pixel_y,
            steps=20
        )

        time.sleep(
            1
        )

        # ----------------------------------------------------
        # PERSISTENT LOCATOR REPAIR
        # ----------------------------------------------------
        # Inspect the DOM while the target is still present,
        # before the UGround coordinate action changes the page.
        repair_result = None

        try:
            repair_result = repair_locator_from_coordinates(
                page=page,
                target=target,
                action_type=action,
                pixel_x=pixel_x,
                pixel_y=pixel_y,
            )

            if repair_result and repair_result.get("success"):
                print("✓ Persistent locator repair saved")
            else:
                print("⚠ Persistent locator repair could not save a locator")

                # Context-aware semantic mismatch handling.
                # Visual and ordinal targets often point to nested DOM
                # elements whose literal text does not match the prompt.
                if (
                    repair_result
                    and repair_result.get("reason")
                    == "target_semantic_mismatch"
                ):

                    normalized_target = target.lower().strip()

                    visual_target_terms = {
                        "thumbnail", "image", "photo", "picture",
                        "video", "result", "card", "item", "tile",
                        "first", "second", "third",
                    }

                    strict_control_terms = {
                        "button", "input", "field", "textbox",
                        "text box", "checkbox", "radio", "dropdown",
                        "select", "menu", "tab",
                    }

                    is_visual_or_ordinal_target = any(
                        term in normalized_target
                        for term in visual_target_terms
                    )

                    is_strict_control_target = any(
                        term in normalized_target
                        for term in strict_control_terms
                    )

                    if (
                        is_strict_control_target
                        and not is_visual_or_ordinal_target
                    ):
                        healing_result_path = os.path.join(
                            screenshots_directory,
                            f"{step_number:02d}_after_self_healing_failed.png"
                        )

                        save_screenshot(
                            page,
                            healing_result_path,
                            full_page=False
                        )

                        return {
                            "success": False,
                            "reason": "target_semantic_mismatch",
                            "verification": repair_result.get(
                                "target_validation"
                            ),
                            "pixel_x": pixel_x,
                            "pixel_y": pixel_y,
                            "failure_screenshot":
                                failure_screenshot_path,
                            "healing_result_screenshot":
                                healing_result_path,
                            "persistent_locator_repair":
                                repair_result,
                        }

                    print(
                        "⚠ Semantic mismatch ignored for visual/ordinal "
                        "target; validating the actual action effect instead."
                    )

        except Exception as repair_error:
            repair_result = {
                "success": False,
                "error": str(repair_error),
            }

            print(
                "⚠ Persistent locator repair failed:",
                str(repair_error)
            )

        # ----------------------------------------------------
        # VALIDATE THE ACTUAL GROUNDED CONTROL BEFORE CLICKING
        # ----------------------------------------------------

        if action == "click":
            grounded_element = inspect_element_at_coordinates(
                page,
                pixel_x,
                pixel_y
            )

            grounded_semantics_ok, grounded_semantics_reason = (
                validate_grounded_control_semantics(
                    target,
                    grounded_element
                )
            )

            if not grounded_semantics_ok:
                healing_result_path = os.path.join(
                    screenshots_directory,
                    f"{step_number:02d}_after_self_healing_failed.png"
                )

                save_screenshot(
                    page,
                    healing_result_path,
                    full_page=False
                )

                return {
                    "success": False,
                    "reason": "grounded_control_semantic_mismatch",
                    "verification": {
                        "passed": False,
                        "reason": grounded_semantics_reason,
                        "grounded_element": grounded_element
                    },
                    "pixel_x": pixel_x,
                    "pixel_y": pixel_y,
                    "failure_screenshot": failure_screenshot_path,
                    "healing_result_screenshot": healing_result_path,
                    "persistent_locator_repair": repair_result,
                }

        # ----------------------------------------------------
        # EXECUTE HEALED ACTION
        # ----------------------------------------------------

        pages_before_action = list(context.pages)

        if action == "click":

            page.mouse.click(
                pixel_x,
                pixel_y
            )

            try:
                page.wait_for_load_state(
                    "domcontentloaded",
                    timeout=5000
                )
            except Exception:
                pass

        elif action in [
            "fill",
            "type"
        ]:

            page.mouse.click(
                pixel_x,
                pixel_y
            )

            time.sleep(
                0.5
            )

            page.keyboard.press(
                "Control+A"
            )

            page.keyboard.press(
                "Backspace"
            )

            page.keyboard.type(
                str(
                    value or ""
                ),
                delay=80
            )

        elif action == "press":

            key = str(
                value or "Enter"
            )

            healed_press_executed = False

            try:
                element_handle = page.evaluate_handle(
                    """
                    ([x, y]) => {
                        let element = document.elementFromPoint(x, y);

                        if (!element) {
                            return null;
                        }

                        const interactive = element.closest(
                            'input, textarea, select, [contenteditable="true"], ' +
                            '[role="textbox"], [role="combobox"], button, a'
                        );

                        return interactive || element;
                    }
                    """,
                    [pixel_x, pixel_y],
                )

                element = element_handle.as_element()

                if element is not None:
                    element.focus()
                    element.press(key)
                    healed_press_executed = True

            except Exception:
                healed_press_executed = False

            if not healed_press_executed:
                page.mouse.click(
                    pixel_x,
                    pixel_y
                )

                page.keyboard.press(
                    key
                )

        else:

            healing_result_path = os.path.join(
                screenshots_directory,
                f"{step_number:02d}_after_self_healing_failed.png"
            )

            save_screenshot(
                page,
                healing_result_path,
                full_page=False
            )

            return {

                "success":
                    False,

                "reason":
                    "unsupported_healing_action",

                "failure_screenshot":
                    failure_screenshot_path,

                "healing_result_screenshot":
                    healing_result_path
            }

        time.sleep(
            ACTION_DELAY_SECONDS
        )

        # ----------------------------------------------------
        # DETECT NEW TAB / WINDOW BEFORE VERIFICATION
        # ----------------------------------------------------

        new_page_opened = False

        if action == "click":
            page, new_page_opened = detect_new_active_page(
                context,
                page,
                pages_before_action,
                timeout_ms=4000
            )

            if new_page_opened:
                print("✓ New browser tab/page detected; switched active execution page")

        # ----------------------------------------------------
        # VERIFY HEALED CLICK
        # ----------------------------------------------------

        verification = None

        if action in [
            "click",
            "press"
        ]:

            after_healing_state = capture_page_state(
                page
            )

            if action == "press":

                (
                    healing_effective,
                    verification
                ) = verify_press_effect(
                    page,
                    before_healing_state,
                    after_healing_state
                )

            else:

                (
                    healing_effective,
                    verification
                ) = verify_click_effect(
                    before_healing_state,
                    after_healing_state,
                    page=page,
                    target=target
                )

                if new_page_opened:
                    healing_effective = True
                    verification = {
                        "passed": True,
                        "strength": "strong",
                        "signals": ["new_page_opened"],
                        "reason": (
                            "The click opened a new browser tab/page and execution "
                            "switched to that page."
                        )
                    }

                if not healing_effective:

                    try:
                        page.wait_for_timeout(
                            2500
                        )
                    except Exception:
                        time.sleep(
                            2.5
                        )

                    delayed_after_healing_state = capture_page_state(
                        page
                    )

                    (
                        healing_effective,
                        verification
                    ) = verify_click_effect(
                        before_healing_state,
                        delayed_after_healing_state,
                        page=page,
                        target=target
                    )

            if healing_effective and action == "click":
                semantic_after_state = capture_page_state(page)

                semantic_effective, semantic_reason = verify_target_semantic_effect(
                    before_healing_state,
                    semantic_after_state,
                    target
                )

                if not semantic_effective:
                    healing_result_path = os.path.join(
                        screenshots_directory,
                        f"{step_number:02d}_after_self_healing_failed.png"
                    )

                    save_screenshot(
                        page,
                        healing_result_path,
                        full_page=False
                    )

                    return {
                        "success": False,
                        "reason": "target_semantic_effect_mismatch",
                        "verification": {
                            "passed": False,
                            "reason": semantic_reason
                        },
                        "pixel_x": pixel_x,
                        "pixel_y": pixel_y,
                        "failure_screenshot": failure_screenshot_path,
                        "healing_result_screenshot": healing_result_path,
                        "persistent_locator_repair": repair_result,
                    }

            if not healing_effective:

                healing_result_path = os.path.join(
                    screenshots_directory,
                    f"{step_number:02d}_after_self_healing_failed.png"
                )

                save_screenshot(
                    page,
                    healing_result_path,
                    full_page=False
                )

                return {

                    "success":
                        False,

                    "reason":
                        (
                            "healing_click_no_effect"
                            if action == "click"
                            else "healing_press_no_effect"
                        ),

                    "verification":
                        verification,

                    "pixel_x":
                        pixel_x,

                    "pixel_y":
                        pixel_y,

                    "failure_screenshot":
                        failure_screenshot_path,

                    "healing_result_screenshot":
                        healing_result_path
                }

        # ----------------------------------------------------
        # HEALING SUCCESSFUL
        # ----------------------------------------------------

        healing_result_path = os.path.join(
            screenshots_directory,
            f"{step_number:02d}_after_self_healing_passed.png"
        )

        save_screenshot(
            page,
            healing_result_path,
            full_page=False
        )

        return {

            "success":
                True,

            "strategy":
                "UGround-coordinate",

            "verification":
                verification,

            "normalized_x":
                grounding_result.get(
                    "normalized_x"
                ),

            "normalized_y":
                grounding_result.get(
                    "normalized_y"
                ),

            "pixel_x":
                pixel_x,

            "pixel_y":
                pixel_y,

            "uground_raw_output":
                grounding_result.get(
                    "raw_output"
                ),

            "failure_screenshot":
                failure_screenshot_path,

            "healing_result_screenshot":
                healing_result_path,

            "persistent_locator_repair":
                repair_result,

            "active_page":
                page,

            "new_page_opened":
                new_page_opened
        }

    except Exception as error:

        healing_result_path = os.path.join(
            screenshots_directory,
            f"{step_number:02d}_after_self_healing_failed.png"
        )

        save_screenshot(
            page,
            healing_result_path,
            full_page=False
        )

        return {

            "success":
                False,

            "reason":
                "healing_action_failed",

            "error":
                str(
                    error
                ),

            "failure_screenshot":
                failure_screenshot_path,

            "healing_result_screenshot":
                healing_result_path
        }


# ============================================================
# FINAL VALIDATION
# ============================================================

def validate_final_result(
    page,
    expected_result
):

    print(
        "\nFINAL VALIDATION"
    )

    page_url = page.url

    page_title = page.title()

    try:

        page_text = page.locator(
            "body"
        ).inner_text(
            timeout=5000
        )

    except Exception:

        page_text = ""

    validation_prompt = f"""
You are validating the final result of an autonomous UI test.

EXPECTED RESULT:
{expected_result}

FINAL PAGE URL:
{page_url}

FINAL PAGE TITLE:
{page_title}

VISIBLE PAGE CONTENT:
{page_text[:12000]}

Determine whether the expected result was achieved.

Return ONLY valid JSON:

{{
    "passed": true,
    "confidence": 0.95,
    "reason": "Short specific explanation",
    "evidence": [
        "Specific evidence"
    ]
}}
"""

    try:

        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=validation_prompt
        )

        response_text = (
            response.text
            or ""
        ).strip()

        response_text = re.sub(
            r"^```(?:json)?",
            "",
            response_text
        ).strip()

        response_text = re.sub(
            r"```$",
            "",
            response_text
        ).strip()

        validation = json.loads(
            response_text
        )

        passed = bool(
            validation.get(
                "passed",
                False
            )
        )

        return {

            "status":
                "passed"
                if passed
                else "failed",

            "passed":
                passed,

            "confidence":
                validation.get(
                    "confidence"
                ),

            "reason":
                validation.get(
                    "reason",
                    ""
                ),

            "evidence":
                validation.get(
                    "evidence",
                    []
                ),

            "expected_result":
                expected_result,

            "page_url":
                page_url,

            "page_title":
                page_title
        }

    except Exception as error:

        error_text = str(
            error
        )

        if (
            "429" in error_text
            or
            "RESOURCE_EXHAUSTED"
            in error_text
        ):

            reason = (
                "Gemini API quota exceeded."
            )

        else:

            reason = (
                "Final validation service error."
            )

        return {

            "status":
                "validation_error",

            "passed":
                False,

            "confidence":
                0,

            "reason":
                reason,

            "evidence":
                [],

            "expected_result":
                expected_result,

            "page_url":
                page_url,

            "page_title":
                page_title
        }


# ============================================================
# SAVE EXECUTION REPORT
# ============================================================

def save_execution_report(
    run_directory,
    execution_result
):

    report_path = os.path.join(
        run_directory,
        "execution_report.json"
    )

    with open(
        report_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            execution_result,
            file,
            indent=4,
            ensure_ascii=False
        )

    return report_path


# ============================================================
# FIND RECORDED VIDEO
# ============================================================

def find_video(
    video_directory
):

    if not os.path.exists(
        video_directory
    ):

        return None

    video_files = [

        os.path.join(
            video_directory,
            filename
        )

        for filename
        in os.listdir(
            video_directory
        )

        if filename.lower().endswith(
            ".webm"
        )
    ]

    if not video_files:

        return None

    return video_files[0]



# ============================================================
# BUILD FAILURE REPORT DETAILS
# ============================================================

def build_failure_report_details(final_test_status, validation, execution_results):

    if final_test_status == "FAILED":

        expected_result = validation.get(
            "expected_result",
            "The expected result was not achieved."
        ) if validation else "The expected result was not achieved."

        reason = validation.get(
            "reason",
            "The final page did not satisfy the expected result."
        ) if validation else "The final page did not satisfy the expected result."

        evidence = validation.get(
            "evidence",
            []
        ) if validation else []

        observed_behavior = (
            "\n".join(f"- {item}" for item in evidence)
            if evidence
            else reason
        )

        return {
            "failure_type": "EXPECTED_RESULT_NOT_MET",
            "failed_validation": expected_result,
            "observed_behavior": observed_behavior,
            "root_cause": reason,
            "proposed_recovery": [
                "Verify whether the requested expected result is correct.",
                "Check whether the requested content or functionality is actually available.",
                "Search for semantically related alternatives when an exact result is unavailable."
            ],
            "automation_status": "Browser actions completed successfully.",
            "self_healing_status": "Not required because no UI locator failure occurred."
        }

    if final_test_status == "EXECUTION_FAILED":

        failed_step = next(
            (
                step for step in execution_results
                if step.get("status") == "failed"
            ),
            None
        )

        if failed_step:
            target = failed_step.get("target", "Unknown UI element")
            action = failed_step.get("action", "unknown action")
            normal_reason = failed_step.get(
                "normal_failure_reason",
                "Normal execution failed."
            )
            healing_reason = failed_step.get(
                "reason",
                "Self-healing failed."
            )

            failed_validation = (
                f"The automation could not complete the "
                f"'{action}' action on '{target}'."
            )

            observed_behavior = (
                f"The normal execution failed with reason: {normal_reason}. "
                f"UGround self-healing was attempted but did not recover "
                f"the action. Self-healing failure reason: {healing_reason}."
            )

            root_cause = (
                f"The target UI element '{target}' could not be reliably "
                f"located or interacted with using either the normal "
                f"locator strategy or UGround."
            )

        else:
            failed_validation = (
                "The autonomous browser execution could not complete "
                "all required test steps."
            )
            observed_behavior = (
                "Execution stopped before the complete test workflow could finish."
            )
            root_cause = "An unrecovered browser automation failure occurred."

        return {
            "failure_type": "UI_EXECUTION_FAILURE",
            "failed_validation": failed_validation,
            "observed_behavior": observed_behavior,
            "root_cause": root_cause,
            "proposed_recovery": [
                "Inspect the failed UI element using the captured failure screenshot and execution video.",
                "Verify whether the target element is visible, enabled, and interactable.",
                "Review the normal locator strategy for the failed target.",
                "Review the UGround predicted coordinates and confirm that they point to the intended element.",
                "Retry the test after confirming that the required UI state is available."
            ],
            "automation_status": "Browser execution failed before final validation could be completed.",
            "self_healing_status": "Self-healing was attempted but could not recover the failed UI action."
        }

    if final_test_status == "VALIDATION_ERROR":

        reason = validation.get(
            "reason",
            "The final validation service returned an error."
        ) if validation else "The final validation service returned an error."

        return {
            "failure_type": "VALIDATION_SERVICE_ERROR",
            "failed_validation": (
                "The framework could not determine whether the final "
                "expected result was achieved."
            ),
            "observed_behavior": reason,
            "root_cause": reason,
            "proposed_recovery": [
                "Verify that the Gemini API service is available.",
                "Check the configured Gemini API key and selected model.",
                "Check whether the Gemini API quota has been exhausted.",
                "Retry final validation when the validation service is available."
            ],
            "automation_status": (
                "Browser actions completed, but final AI validation "
                "could not be completed."
            ),
            "self_healing_status": (
                "Self-healing is unrelated to the final validation service failure."
            )
        }

    return None



# ============================================================
# PAGE READINESS AND DYNAMIC STATE STABILIZATION
# ============================================================

def _page_render_snapshot(page):
    """Return lightweight signals used to decide whether a page has rendered."""
    try:
        url = page.url or ""
    except Exception:
        url = ""

    try:
        title = (page.title() or "").strip()
    except Exception:
        title = ""

    try:
        body_text = page.locator("body").inner_text(timeout=3000)
    except Exception:
        body_text = ""

    body_text = re.sub(r"\s+", " ", body_text or "").strip()

    try:
        visible_elements = page.locator(
            "input:visible, textarea:visible, button:visible, a:visible, "
            "[role='button']:visible, [role='textbox']:visible, "
            "[role='combobox']:visible, [contenteditable='true']:visible"
        ).count()
    except Exception:
        visible_elements = 0

    try:
        html_length = len(page.content())
    except Exception:
        html_length = 0

    return {
        "url": url,
        "title": title,
        "body_text": body_text,
        "visible_elements": visible_elements,
        "html_length": html_length,
    }


def _page_has_meaningful_content(snapshot):
    """Avoid treating a genuinely blank/failed initial render as a usable page."""
    url = snapshot.get("url", "")
    body_text = snapshot.get("body_text", "")
    visible_elements = snapshot.get("visible_elements", 0)
    html_length = snapshot.get("html_length", 0)

    if url in {"", "about:blank"}:
        return False

    # A rendered application may contain little text but still expose controls.
    if visible_elements > 0:
        return True

    if len(body_text) >= 40:
        return True

    # Keep this conservative so an empty browser shell is not accepted.
    if html_length >= 1500 and len(body_text) >= 10:
        return True

    return False


def wait_for_page_stability(page, timeout_ms=8000, stable_checks=3):
    """
    Wait until the visible page state stops changing for a few consecutive polls.
    This is intentionally website-independent and is used before resolving targets.
    """
    poll_ms = 500
    elapsed_ms = 0
    previous_signature = None
    consecutive_stable = 0

    while elapsed_ms < timeout_ms:
        try:
            page.wait_for_timeout(poll_ms)
        except Exception:
            time.sleep(poll_ms / 1000)

        elapsed_ms += poll_ms
        snapshot = _page_render_snapshot(page)

        signature = (
            snapshot["url"],
            snapshot["title"],
            hashlib.md5(
                snapshot["body_text"].encode("utf-8", errors="ignore")
            ).hexdigest(),
            snapshot["visible_elements"],
        )

        if signature == previous_signature:
            consecutive_stable += 1
        else:
            consecutive_stable = 0
            previous_signature = signature

        if (
            consecutive_stable >= stable_checks
            and _page_has_meaningful_content(snapshot)
        ):
            return True

    return _page_has_meaningful_content(_page_render_snapshot(page))


def open_page_with_recovery(page, url, max_attempts=3):
    """
    Open the initial URL and recover from blank/incomplete first renders by
    retrying navigation/reload before Step 1 is allowed to execute.
    """
    last_error = None

    for attempt in range(1, max_attempts + 1):
        try:
            if attempt == 1:
                page.goto(
                    url,
                    wait_until="domcontentloaded",
                    timeout=60000,
                )
            else:
                print(
                    f"⚠ Initial page was not ready. "
                    f"Retrying page load ({attempt}/{max_attempts})..."
                )
                try:
                    page.reload(
                        wait_until="domcontentloaded",
                        timeout=60000,
                    )
                except Exception:
                    page.goto(
                        url,
                        wait_until="domcontentloaded",
                        timeout=60000,
                    )

            # Do not require networkidle: many modern SPAs keep network activity open.
            try:
                page.wait_for_load_state("load", timeout=10000)
            except Exception:
                pass

            if wait_for_page_stability(
                page,
                timeout_ms=10000,
                stable_checks=2,
            ):
                print("✓ Initial page rendered and is ready for execution")
                return True

        except Exception as error:
            last_error = error

        try:
            page.wait_for_timeout(1500)
        except Exception:
            time.sleep(1.5)

    snapshot = _page_render_snapshot(page)

    raise RuntimeError(
        "Initial page did not render meaningful interactive content "
        f"after {max_attempts} attempts. "
        f"Final URL: {snapshot.get('url')}. "
        f"Last navigation error: {last_error}"
    )


# ============================================================
# MAIN AUTONOMOUS EXECUTOR
# ============================================================

def execute_autonomous_plan(
    test_plan
):

    print(
        "\n" + "=" * 60
    )

    print(
        "VISIONQA AUTONOMOUS EXECUTION"
    )

    print(
        "=" * 60
    )

    (
        run_directory,
        screenshots_directory,
        video_directory
    ) = create_run_directory()

    execution_results = []

    self_healing_used = False

    execution_failed = False

    validation = None

    final_test_status = "UNKNOWN"

    final_page_url = ""

    final_screenshot_path = os.path.join(
        screenshots_directory,
        "final.png"
    )

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=False,
            slow_mo=500
        )

        context = browser.new_context(

            viewport={
                "width":
                    VIEWPORT_WIDTH,

                "height":
                    VIEWPORT_HEIGHT
            },

            record_video_dir=
                video_directory,

            record_video_size={
                "width":
                    VIEWPORT_WIDTH,

                "height":
                    VIEWPORT_HEIGHT
            }
        )

        page = context.new_page()

        url = test_plan[
            "url"
        ]

        print(
            "\nOpening:",
            url
        )

        open_page_with_recovery(
            page,
            url
        )

        # ====================================================
        # EXECUTE TEST ACTIONS
        # ====================================================

        for action_data in test_plan.get(
            "actions",
            []
        ):

            step_number = action_data.get(
                "step",
                len(
                    execution_results
                ) + 1
            )

            action = str(
                action_data.get(
                    "action",
                    ""
                )
            ).lower().strip()

            target = str(
                action_data.get(
                    "target",
                    ""
                )
            ).strip()

            value = action_data.get(
                "value",
                ""
            )

            print(
                f"\nSTEP {step_number}: "
                f"{action} -> {target}"
            )

            # Wait for asynchronous SPA/page updates to settle before
            # resolving the target for the next action.
            wait_for_page_stability(
                page,
                timeout_ms=6000,
                stable_checks=2
            )

            already_satisfied, satisfied_reason = is_action_already_satisfied(
                page,
                action,
                target
            )

            if already_satisfied:
                print("✓ Step already satisfied; skipping redundant action")

                execution_results.append(
                    {
                        "step": step_number,
                        "action": action,
                        "target": target,
                        "status": "passed_already_satisfied",
                        "locator_strategy": "state-aware-skip",
                        "verification": {
                            "passed": True,
                            "strength": "strong",
                            "reason": satisfied_reason
                        },
                        "self_healing_attempted": False
                    }
                )
                continue

            before_state = capture_page_state(
                page
            )

            # =================================================
            # USE CENTRAL LOCATOR RESOLVER
            # =================================================

            locator, locator_strategy = (
                resolve_locator(
                    page,
                    target,
                    action
                )
            )

            normal_action_successful = False

            verification_reason = None

            normal_failure_reason = None

            # =================================================
            # NORMAL EXECUTION
            # =================================================

            if locator is not None:

                try:

                    pages_before_action = list(context.pages)

                    execute_normal_action(
                        locator,
                        action,
                        value
                    )

                    time.sleep(
                        ACTION_DELAY_SECONDS
                    )

                    if action in [
                        "click",
                        "press"
                    ]:

                        normal_new_page_opened = False

                        if action == "click":
                            page, normal_new_page_opened = detect_new_active_page(
                                context,
                                page,
                                pages_before_action,
                                timeout_ms=4000
                            )

                            if normal_new_page_opened:
                                print(
                                    "✓ New browser tab/page detected; "
                                    "switched active execution page"
                                )

                        after_state = capture_page_state(
                            page
                        )

                        if action == "press":

                            (
                                action_effective,
                                verification_reason
                            ) = verify_press_effect(
                                page,
                                before_state,
                                after_state
                            )

                        else:

                            (
                                action_effective,
                                verification_reason
                            ) = verify_click_effect(
                                before_state,
                                after_state,
                                page=page,
                                target=target
                            )

                        if action == "click" and normal_new_page_opened:
                            action_effective = True
                            verification_reason = {
                                "passed": True,
                                "strength": "strong",
                                "signals": ["new_page_opened"],
                                "reason": (
                                    "The click opened a new browser tab/page and execution "
                                    "switched to that page."
                                )
                            }

                        if action_effective:

                            normal_action_successful = True

                        else:

                            normal_failure_reason = (
                                "click_no_effect"
                                if action == "click"
                                else "press_no_effect"
                            )

                    else:

                        normal_action_successful = True

                except Exception as error:

                    normal_action_successful = False

                    normal_failure_reason = (
                        str(
                            error
                        )
                    )

            else:

                normal_failure_reason = (
                    "target_not_found"
                )

            # =================================================
            # RETRY PRESS BEFORE VISUAL SELF-HEALING
            # =================================================

            if (
                not normal_action_successful
                and action == "press"
                and locator is not None
                and normal_failure_reason == "press_no_effect"
            ):

                try:
                    retry_before_state = capture_page_state(
                        page
                    )

                    try:
                        locator.focus()
                    except Exception:
                        locator.click()

                    page.keyboard.press(
                        str(
                            value or "Enter"
                        )
                    )

                    try:
                        page.wait_for_load_state(
                            "domcontentloaded",
                            timeout=5000
                        )
                    except Exception:
                        pass

                    time.sleep(
                        ACTION_DELAY_SECONDS
                    )

                    retry_after_state = capture_page_state(
                        page
                    )

                    (
                        retry_effective,
                        retry_verification
                    ) = verify_press_effect(
                        page,
                        retry_before_state,
                        retry_after_state
                    )

                    if retry_effective:
                        normal_action_successful = True
                        verification_reason = retry_verification
                        normal_failure_reason = None

                except Exception as retry_error:
                    normal_failure_reason = str(
                        retry_error
                    )

            # =================================================
            # NORMAL EXECUTION SUCCESS
            # =================================================

            if normal_action_successful:

                print(
                    "✓ Step passed"
                )

                execution_results.append(

                    {

                        "step":
                            step_number,

                        "action":
                            action,

                        "target":
                            target,

                        "status":
                            "passed",

                        "locator_strategy":
                            locator_strategy,

                        "verification":
                            verification_reason,

                        "self_healing_attempted":
                            False
                    }
                )

                continue

            # =================================================
            # NORMAL EXECUTION FAILED
            # =================================================

            print(
                "Normal locator failed."
            )

            print(
                "Attempting self-healing..."
            )

            self_healing_used = True

            # =================================================
            # UGROUND SELF-HEALING
            # =================================================

            healing_result = (
                attempt_uground_self_healing(

                    page=
                        page,

                    context=
                        context,

                    action=
                        action,

                    target=
                        target,

                    value=
                        value,

                    step_number=
                        step_number,

                    screenshots_directory=
                        screenshots_directory
                )
            )

            # =================================================
            # SELF-HEALING SUCCESS
            # =================================================

            if healing_result.get(
                "success"
            ):

                returned_active_page = healing_result.get(
                    "active_page"
                )

                if returned_active_page is not None:
                    page = returned_active_page

                print(
                    "✓ Step recovered using UGround"
                )

                execution_results.append(

                    {

                        "step":
                            step_number,

                        "action":
                            action,

                        "target":
                            target,

                        "status":
                            "passed_after_self_healing",

                        "locator_strategy":
                            "UGround-coordinate",

                        "normal_failure_reason":
                            normal_failure_reason,

                        "self_healing_attempted":
                            True,

                        "self_healing_successful":
                            True,

                        "verification":
                            healing_result.get(
                                "verification"
                            ),

                        "uground_coordinates":
                            [
                                healing_result.get(
                                    "pixel_x"
                                ),

                                healing_result.get(
                                    "pixel_y"
                                )
                            ],

                        "before_self_healing_screenshot":
                            healing_result.get(
                                "failure_screenshot"
                            ),

                        "after_self_healing_screenshot":
                            healing_result.get(
                                "healing_result_screenshot"
                            ),

                        "persistent_locator_repair":
                            healing_result.get(
                                "persistent_locator_repair"
                            )
                    }
                )

                continue

            # =================================================
            # SELF-HEALING FAILED
            # =================================================

            print(
                "❌ Step failed after self-healing"
            )

            execution_results.append(

                {

                    "step":
                        step_number,

                    "action":
                        action,

                    "target":
                        target,

                    "status":
                        "failed",

                    "normal_failure_reason":
                        normal_failure_reason,

                    "reason":
                        healing_result.get(
                            "reason"
                        ),

                    "self_healing_attempted":
                        True,

                    "self_healing_successful":
                        False,

                    "before_self_healing_screenshot":
                        healing_result.get(
                            "failure_screenshot"
                        ),

                    "after_self_healing_screenshot":
                        healing_result.get(
                            "healing_result_screenshot"
                        )
                }
            )

            execution_failed = True

            break

        # ====================================================
        # FINAL VALIDATION
        # ====================================================

        time.sleep(
            ACTION_DELAY_SECONDS
        )

        if not execution_failed:

            validation = validate_final_result(

                page,

                test_plan.get(
                    "expected_result",
                    "The requested UI task should "
                    "complete successfully."
                )
            )

        # ====================================================
        # DETERMINE FINAL STATUS
        # ====================================================

        if execution_failed:

            final_test_status = (
                "EXECUTION_FAILED"
            )

        elif (
            validation
            and
            validation.get(
                "status"
            ) == "validation_error"
        ):

            final_test_status = (
                "VALIDATION_ERROR"
            )

        elif (
            validation
            and
            validation.get(
                "passed"
            )
        ):

            if self_healing_used:

                final_test_status = (
                    "PASSED_AFTER_SELF_HEALING"
                )

            else:

                final_test_status = (
                    "PASSED"
                )

        else:

            final_test_status = (
                "FAILED"
            )

        # ====================================================
        # FINAL SCREENSHOT
        # ====================================================

        save_screenshot(
            page,
            final_screenshot_path,
            full_page=True
        )

        final_page_url = page.url

        print(
            "\n" + "=" * 60
        )

        print(
            "RESULT:",
            final_test_status
        )

        print(
            "=" * 60
        )

        print(
            "Final screenshot:",
            final_screenshot_path
        )

        # ====================================================
        # CREATE EXECUTION RESULT
        # ====================================================

        execution_result = {

            "test_name":
                test_plan.get(
                    "test_name",
                    "Autonomous UI Test"
                ),

            "execution_status":
                (
                    "failed"
                    if execution_failed
                    else "completed"
                ),

            "test_status":
                final_test_status,

            "self_healing_used":
                self_healing_used,

            "steps":
                execution_results,

            "validation":
                validation,

            "final_url":
                final_page_url,

            "final_screenshot":
                final_screenshot_path,

            "run_directory":
                run_directory
        }

        # ----------------------------------------------------
        # CLOSE CONTEXT TO COMPLETE VIDEO
        # ----------------------------------------------------

        context.close()

        browser.close()

    # ========================================================
    # FIND RECORDED VIDEO
    # ========================================================

    video_path = find_video(
        video_directory
    )

    execution_result[
        "video"
    ] = video_path

    # ========================================================
    # SAVE REPORT
    # ========================================================

    report_path = os.path.join(
        run_directory,
        "execution_report.json"
    )

    execution_result[
        "execution_report"
    ] = report_path

    save_execution_report(
        run_directory,
        execution_result
    )

    # ========================================================
    # GENERATE PDF BUG REPORT ONLY FOR FAILED TESTS
    # ========================================================

    bug_report_path = None

    if final_test_status in {
        "FAILED",
        "EXECUTION_FAILED",
        "VALIDATION_ERROR"
    }:

        failure_details = build_failure_report_details(
            final_test_status,
            validation,
            execution_results
        )

        if failure_details:

            try:

                bug_report_path = generate_bug_report(
                    run_directory=run_directory,
                    failure_type=failure_details["failure_type"],
                    failed_validation=failure_details["failed_validation"],
                    observed_behavior=failure_details["observed_behavior"],
                    root_cause=failure_details["root_cause"],
                    proposed_recovery=failure_details["proposed_recovery"],
                    automation_status=failure_details["automation_status"],
                    self_healing_status=failure_details["self_healing_status"],
                    final_status=final_test_status
                )

                if bug_report_path:

                    execution_result["bug_report"] = bug_report_path

                    save_execution_report(
                        run_directory,
                        execution_result
                    )

            except Exception as error:

                print(
                    "Warning: Bug report generation failed:",
                    str(error)
                )

    print(
        "Report:",
        report_path
    )

    if bug_report_path:

        print(
            "Bug report:",
            bug_report_path
        )


    if video_path:

        print(
            "Video:",
            video_path
        )

    return execution_result