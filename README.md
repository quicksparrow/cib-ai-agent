# Trade Break Reconciliation Agent

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.41%2B-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![OpenAI](https://img.shields.io/badge/OpenAI-Structured_Output-412991?logo=openai&logoColor=white)](https://platform.openai.com/docs/)
[![License: MIT](https://img.shields.io/badge/License-MIT-C9A227.svg)](LICENSE)

A single-file Streamlit portfolio demo that shows how an AI-assisted operations workflow can classify synthetic trade breaks, automatically resolve safe exceptions, and route ambiguous or material discrepancies to human review.

All trades, counterparties, operational notes, and evaluation labels are synthetic. This project is not a production reconciliation or banking control system.

## What the project demonstrates

The application makes the agent workflow visible from end to end:

1. **Trigger:** A synthetic trade break enters the queue.
2. **Gather:** Internal and custodian records are shown side by side.
3. **Reason:** OpenAI returns a structured root-cause classification, confidence score, rationale, and recommended action.
4. **Act:** Deterministic Python policy applies the autonomy boundary.
5. **Checkpoint:** Ambiguous or material breaks are marked for human review.
6. **Evaluate:** Predictions are compared with synthetic expert labels.

The model provides judgment, but it does not control the final action. Python enforces:

- The selected confidence threshold
- The model recommendation
- Mandatory escalation for missing custodian records
- Mandatory escalation for quantity mismatches
- Mandatory escalation when the price difference exceeds the deterministic tolerance

## Features

- 14 reproducible synthetic trade-break records
- Password-style API key input with an explicit Apply action
- Strict JSON Schema output from the OpenAI API
- Live Trigger, Gather, Reason, Act workflow
- Adjustable auto-resolve confidence threshold
- Deterministic human-in-the-loop controls
- Color-coded reconciliation queue
- Expandable evidence and agent-output panels for every trade
- Evaluation accuracy and false-auto-resolve metrics
- Confusion matrix and threshold tradeoff chart
- No database or persistent application state

## Why an OpenAI API key is required

The application uses the OpenAI API to classify each synthetic trade break and return structured reasoning fields. You supply your own API key in the Streamlit sidebar and select **Apply API Key** before running the batch.

The key is held in Streamlit session memory and passed directly to the OpenAI SDK. The application does not write it to a file, print it, or include it in the repository. API requests may incur charges on your OpenAI account.

Create or manage keys from the [OpenAI API key page](https://platform.openai.com/api-keys).

## Quick start

### 1. Clone the repository

```bash
git clone https://github.com/quicksparrow/cib-ai-agent.git
cd trade-break-reconciliation-agent
```

### 2. Create a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Start the application

```bash
python -m streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501), enter your API key, select **Apply API Key**, and run **Run Reconciliation and Evaluation**.

## Evaluation metrics

The application reports:

- **Accuracy:** Percentage of predictions matching the synthetic ground truth
- **False Auto-Resolve Rate:** Percentage of breaks that should escalate but were automatically resolved
- **Auto-Resolve Rate:** Percentage of processed breaks closed automatically
- **Confusion Matrix:** Ground-truth action compared with the final gated action
- **Threshold Tradeoff:** Accuracy, false-auto-resolve rate, and automation rate across confidence thresholds

Moving the sidebar threshold re-scores cached model judgments without making another API request.

## Project structure

```text
.
|-- app.py               # Complete Streamlit application and synthetic dataset
|-- requirements.txt     # Minimal runtime dependencies
|-- README.md            # Project documentation
|-- SECURITY.md          # Security and responsible disclosure guidance
|-- LICENSE              # MIT license
|-- .gitignore           # Secret, environment, cache, and build exclusions
`-- .vscode/
    `-- settings.json    # Shared Pylance type-checking preference
```

## Security and privacy

- No API keys, credentials, or real client data are included.
- The bundled dataset and ground-truth labels are synthetic.
- The API key is session-scoped and is not written to disk by the application.
- Model output is schema-validated before use.
- Python applies deterministic policy after the model responds.
- Model rationale is not rendered as unsafe HTML.
- Secret-bearing files such as `.env` and `.streamlit/secrets.toml` are excluded by `.gitignore`.

See [SECURITY.md](SECURITY.md) for the public-repository security policy.

## Limitations

- This is a portfolio demonstration, not a production operations platform.
- There is no authentication, database, durable audit log, maker-checker workflow, or real trade-system integration.
- Synthetic ground truth is illustrative and is not a regulatory validation set.
- Model behavior is probabilistic and can vary between runs.
- A production implementation would require access controls, durable auditability, model monitoring, cost and rate controls, privacy review, resilience controls, and formal operational governance.

## License

Released under the [MIT License](LICENSE).
