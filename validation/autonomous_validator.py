import os
import json
import re

from dotenv import load_dotenv
from google import genai


load_dotenv()


client = genai.Client(
    api_key=os.getenv(
        "GEMINI_API_KEY"
    )
)


def extract_json(text):

    text = text.strip()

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


def validate_expected_result(
    page,
    expected_result
):

    try:

        page_url = page.url

        page_title = page.title()

        page_text = (
            page.locator(
                "body"
            ).inner_text()
        )


        validation_prompt = f"""
You are the final validation component of an autonomous
web UI testing system called VisionQA.

Determine whether the expected test result was actually achieved.

EXPECTED RESULT:
{expected_result}

FINAL PAGE URL:
{page_url}

FINAL PAGE TITLE:
{page_title}

VISIBLE PAGE CONTENT:
{page_text[:8000]}


IMPORTANT RULES:

1. Judge only from the actual final page evidence.

2. Do not assume that the test passed just because browser actions
were executed successfully.

3. Look for positive evidence that the expected result occurred.

4. Also look for error messages or evidence that contradicts the
expected result.

5. If the evidence clearly contradicts the expected result,
the test must fail.

6. Return ONLY valid JSON using this exact structure:

{{
    "passed": true,
    "confidence": 0.95,
    "reason": "Short explanation",
    "evidence": [
        "Evidence found on the final page"
    ]
}}
"""


        response = (
            client.models.generate_content(
                model="gemini-2.5-flash",
                contents=validation_prompt
            )
        )


        result = extract_json(
            response.text
        )


        return {

            "status":
                (
                    "passed"
                    if result["passed"]
                    else "failed"
                ),

            "passed":
                result["passed"],

            "confidence":
                result.get(
                    "confidence"
                ),

            "reason":
                result.get(
                    "reason"
                ),

            "evidence":
                result.get(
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

        return {

            "status":
                "validation_error",

            "passed":
                False,

            "error":
                str(error)
        }