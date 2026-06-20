from planner.langgraph_workflow import (
    visionqa_workflow
)

result = visionqa_workflow.invoke(
    {
        "task": "Test login functionality"
    }
)

print(result["report"])