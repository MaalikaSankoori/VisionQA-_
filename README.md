# VisionQA: Autonomous Self-Healing UI Testing Framework

VisionQA is an intelligent UI testing framework that converts natural-language test instructions into executable browser workflows and automatically recovers from locator failures using visual grounding.

The framework combines **LLM-based test planning, Playwright automation, a fine-tuned UGround model, persistent locator repair, final-state validation, and automated failure reporting**.

## Key Features

- **Natural-Language Test Planning** — Converts user instructions into structured browser actions.
- **Autonomous Browser Execution** — Executes navigation, clicks, text input, keyboard actions, and multi-step workflows using Playwright.
- **Visual Self-Healing** — Uses a fine-tuned UGround model to visually locate UI elements when conventional locators fail.
- **Action-Effect Verification** — Verifies whether a recovered interaction actually produced the expected UI change.
- **Persistent Locator Repair** — Attempts to extract and save reusable DOM selectors after successful visual recovery.
- **Multi-Page Handling** — Detects and switches to newly opened browser tabs or pages.
- **Final-State Validation** — Separately verifies whether the overall test objective was achieved.
- **Automated Reporting** — Generates execution reports, screenshots, videos, and bug reports.

## Architecture

```text
Natural-Language Test Instruction
              ↓
      Autonomous Test Planner
              ↓
       Structured Test Plan
              ↓
      Playwright Execution
              ↓
       Locator Available?
         ↙         ↘
       Yes          No
        ↓            ↓
     Execute     Screenshot
                     ↓
              Fine-Tuned UGround
                     ↓
              Predicted Coordinate
                     ↓
              Execute & Verify
                     ↓
            Persistent Locator Repair
                     ↓
               Continue Test
                     ↓
              Final Validation
                     ↓
          Reports and Test Artifacts
```

## Self-Healing Workflow

When normal element localization fails, VisionQA:

1. Captures the current browser screenshot.
2. Sends the screenshot and target description to UGround.
3. Receives the predicted UI coordinates.
4. Performs the required browser action.
5. Verifies whether the action produced the expected effect.
6. Attempts to extract a reusable DOM locator.
7. Continues the remaining test workflow.

This enables recovery from UI changes involving modified IDs, attributes, placeholders, and DOM structures.

## Project Structure

```text
VisionQA/
├── planner/          # Natural-language test planning
├── automation/       # Browser execution
├── self_healing/     # UGround integration and recovery
├── reporting/        # Reports and failure analysis
├── evaluation/       # Evaluation scripts and results
├── test_scenarios/   # Saved experimental scenarios
├── notebooks/        # UGround training and evaluation
├── test_autonomous_planner.py
├── requirements.txt
└── README.md
```

## Evaluation

### VisionQA Framework

| Metric | Result |
|---|---:|
| Total execution steps | 41 |
| Successfully executed steps | 40 |
| Step execution success rate | **97.56%** |
| Self-healing attempts | 20 |
| Successful recoveries | 19 |
| Self-healing recovery rate | **95.00%** |

### UGround Model

The pretrained UGround model was fine-tuned using the **Multimodal Mind2Web** dataset for GUI element grounding.

Using the **Point-in-Bounding-Box** evaluation criterion, the model achieved:

**90% grounding accuracy on the evaluated 20-sample subset.**

## Test Outcomes

VisionQA distinguishes between:

- `PASSED` — Test completed normally.
- `PASSED_AFTER_SELF_HEALING` — Test succeeded after visual recovery.
- `FAILED` — Execution completed, but final validation failed.
- `EXECUTION_FAILED` — A required execution step could not be completed.

Controlled before-and-after UI-change experiments demonstrated that VisionQA could recover from broken conventional locators using visual grounding and successfully complete the intended workflow.

## Running the Project

Install dependencies:

```bash
pip install -r requirements.txt
playwright install
```

Create a `.env` file:

```env
UGROUND_API_URL=<your-active-uground-endpoint>
```

Run VisionQA:

```bash
python test_autonomous_planner.py
```

Run framework evaluation:

```bash
python evaluation/evaluate_test_scenarios.py
```

Generate evaluation graphs:

```bash
python evaluation/generate_evaluation_graphs.py
```

## Technology Stack

- Python
- Playwright
- UGround
- Multimodal Mind2Web
- PyTorch
- Hugging Face Transformers
- LoRA / PEFT
- Google Colab

### Dataset

The UGround model was fine-tuned using the **Multimodal Mind2Web** dataset for GUI element grounding.

- Dataset: Multimodal Mind2Web
- Source: Hugging Face
- Dataset Link: <https://huggingface.co/datasets/osunlp/Multimodal-Mind2Web/viewer/default>

The dataset is not included in this repository due to its size. Refer to the official dataset page for access and usage details.

## Limitations and Future Work

The current system can be affected by ambiguous target descriptions, dynamic overlays, authentication requirements, and significant viewport changes. Future work includes larger-scale evaluation, improved target disambiguation, confidence-aware grounding, persistent reuse of repaired locators, and broader cross-browser testing.

## Project Status

VisionQA currently supports autonomous test planning, browser execution, visual self-healing, persistent locator repair, final-state validation, multi-page handling, automated reporting, and framework-level evaluation.

