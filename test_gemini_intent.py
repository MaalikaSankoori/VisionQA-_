from planner.gemini_intent_classifier import (
    classify_intent_with_gemini
)

result = classify_intent_with_gemini(
    "Test login functionality"
)

print(result)