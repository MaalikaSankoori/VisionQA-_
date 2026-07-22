import os
import json
import re

from dotenv import load_dotenv
from google import genai


# Load variables from .env
load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError(
        "GEMINI_API_KEY was not found. "
        "Check that the .env file exists in the VisionQA project root."
    )

client = genai.Client(
    api_key=API_KEY
)

# ============================================================
# Extract JSON safely from LLM response
# ============================================================

def extract_json(text):

    text = text.strip()

    # Remove markdown code fences if Gemini returns them
    text = re.sub(
        r"^```json\s*",
        "",
        text,
        flags=re.IGNORECASE
    )

    text = re.sub(
        r"```$",
        "",
        text
    )

    return json.loads(
        text.strip()
    )


# ============================================================
# Autonomous Test Planner
# ============================================================

def generate_autonomous_plan(
    url,
    testing_prompt
):

    planner_prompt = f"""
You are the planning component of an autonomous web UI testing
system called VisionQA.

The user provides:

1. A website URL
2. A natural-language testing instruction

Your responsibility is to convert the testing instruction into
a sequence of executable browser actions.

WEBSITE URL:
{url}

TESTING INSTRUCTION:
{testing_prompt}


SUPPORTED ACTIONS:

- click
- fill
- press
- select
- check
- uncheck


RULES:

1. Create only actions necessary to complete the test.

2. Do NOT generate CSS selectors, XPath selectors or DOM locators.

3. Describe every target using a short human-readable visual or
semantic description.

Good target examples:

"Username input field"
"Password input field"
"Login button"
"Search input"
"Country dropdown"
"Remember me checkbox"

4. For fill actions, provide the exact value to enter.

5. For press actions, provide the keyboard key.

6. For select actions, provide the option value visible to the user.

7. Determine the expected final result from the user's instruction.

8. Return ONLY valid JSON.

Use exactly this structure:

{{
    "url": "{url}",

    "test_name": "Short descriptive test name",

    "actions": [

        {{
            "step": 1,
            "action": "fill",
            "target": "Username input field",
            "value": "example"
        }},

        {{
            "step": 2,
            "action": "click",
            "target": "Login button"
        }}

    ],

    "expected_result":
        "Description of what should be true after completing the test"
}}

Do not include explanations outside the JSON.
"""


    response = client.models.generate_content(

        model="gemini-3.1-flash-lite",

        contents=planner_prompt
    )


    try:

        plan = extract_json(
            response.text
        )

    except Exception as error:

        raise Exception(
            "Planner returned invalid JSON.\n\n"
            f"Raw response:\n{response.text}\n\n"
            f"Parsing error: {error}"
        )


    # Basic validation

    if "actions" not in plan:

        raise Exception(
            "Generated plan does not contain actions."
        )


    if not plan["actions"]:

        raise Exception(
            "Generated plan contains no actions."
        )


    return plan