"""Trade Break Reconciliation Agent: a synthetic Streamlit portfolio demo.

Run with:
    streamlit run app.py

All trade data below is fictional. The OpenAI API key entered in the sidebar is
passed directly to the SDK client for this browser session and is never written
to disk by this app.
"""

from __future__ import annotations

import json
from typing import Any, cast

import pandas as pd
import streamlit as st
from openai import OpenAI
from openai.types.chat.completion_create_params import ResponseFormat


# ---------------------------------------------------------------------------
# Reproducible synthetic data
# ---------------------------------------------------------------------------

TRADES: list[dict[str, Any]] = [
    {
        "trade_id": "TBR-24001",
        "security": "UST 4.375% 05/15/34",
        "internal_qty": 5_000_000,
        "custodian_qty": 5_000_000,
        "internal_price": 101.1875,
        "custodian_price": 101.1875,
        "internal_settle_date": "2026-07-23",
        "custodian_settle_date": "2026-07-24",
        "counterparty": "BNP Paribas",
        "break_note": "Custodian market calendar posted settlement one day later.",
        "ground_truth_action": "auto_resolve",
    },
    {
        "trade_id": "TBR-24002",
        "security": "AAPL US",
        "internal_qty": 12_500,
        "custodian_qty": 12_500,
        "internal_price": 214.3450,
        "custodian_price": 214.3490,
        "internal_settle_date": "2026-07-24",
        "custodian_settle_date": "2026-07-24",
        "counterparty": "Goldman Sachs",
        "break_note": "Sub-cent average-price rounding across partial fills.",
        "ground_truth_action": "auto_resolve",
    },
    {
        "trade_id": "TBR-24003",
        "security": "EUR/USD SPOT",
        "internal_qty": 8_000_000,
        "custodian_qty": 8_000_000,
        "internal_price": 1.17342,
        "custodian_price": 1.17340,
        "internal_settle_date": "2026-07-25",
        "custodian_settle_date": "2026-07-25",
        "counterparty": "JPM London",
        "break_note": "Known five-decimal versus four-decimal FX feed convention.",
        "ground_truth_action": "auto_resolve",
    },
    {
        "trade_id": "TBR-24004",
        "security": "MSFT US",
        "internal_qty": 4_200,
        "custodian_qty": 4_200,
        "internal_price": 508.1200,
        "custodian_price": 508.1200,
        "internal_settle_date": "2026-07-24",
        "custodian_settle_date": "2026-07-25",
        "counterparty": "Citi",
        "break_note": "Late affirmation moved the custodian settlement date by one day.",
        "ground_truth_action": "auto_resolve",
    },
    {
        "trade_id": "TBR-24005",
        "security": "IBM 4.90% 02/05/34",
        "internal_qty": 2_000_000,
        "custodian_qty": 2_000_000,
        "internal_price": 99.8320,
        "custodian_price": 99.8370,
        "internal_settle_date": "2026-07-27",
        "custodian_settle_date": "2026-07-27",
        "counterparty": "Morgan Stanley",
        "break_note": "Half-cent bond price rounding within documented tolerance.",
        "ground_truth_action": "auto_resolve",
    },
    {
        "trade_id": "TBR-24006",
        "security": "SPY US",
        "internal_qty": 30_000,
        "custodian_qty": 30_000,
        "internal_price": 636.4400,
        "custodian_price": 636.4400,
        "internal_settle_date": "2026-07-24",
        "custodian_settle_date": "2026-07-23",
        "counterparty": "UBS AG",
        "break_note": "Known same-day ETF allocation timestamp crossed the cutoff.",
        "ground_truth_action": "auto_resolve",
    },
    {
        "trade_id": "TBR-24007",
        "security": "GBP/USD FWD 1M",
        "internal_qty": 3_500_000,
        "custodian_qty": 3_500_000,
        "internal_price": 1.35681,
        "custodian_price": 1.35680,
        "internal_settle_date": "2026-08-24",
        "custodian_settle_date": "2026-08-24",
        "counterparty": "Barclays PLC",
        "break_note": "Counterparty feed truncates the final displayed decimal.",
        "ground_truth_action": "auto_resolve",
    },
    {
        "trade_id": "TBR-24008",
        "security": "NVDA US",
        "internal_qty": 9_750,
        "custodian_qty": 9_750,
        "internal_price": 173.6210,
        "custodian_price": 173.6200,
        "internal_settle_date": "2026-07-24",
        "custodian_settle_date": "2026-07-24",
        "counterparty": "Deutsche Bank",
        "break_note": "One-tenth-cent blended execution price difference.",
        "ground_truth_action": "auto_resolve",
    },
    {
        "trade_id": "TBR-24009",
        "security": "AMZN US",
        "internal_qty": 7_500,
        "custodian_qty": 7_475,
        "internal_price": 229.1800,
        "custodian_price": 229.1800,
        "internal_settle_date": "2026-07-24",
        "custodian_settle_date": "2026-07-24",
        "counterparty": "Goldman Sachs",
        "break_note": "Small quantity difference; no partial-fill message received.",
        "ground_truth_action": "escalate",
    },
    {
        "trade_id": "TBR-24010",
        "security": "JPM 5.35% 06/01/34",
        "internal_qty": 1_250_000,
        "custodian_qty": 1_250_000,
        "internal_price": 102.1450,
        "custodian_price": 102.1800,
        "internal_settle_date": "2026-07-27",
        "custodian_settle_date": "2026-07-27",
        "counterparty": "NorthBridge Markets",
        "break_note": "Unfamiliar counterparty and a price difference above tolerance.",
        "ground_truth_action": "escalate",
    },
    {
        "trade_id": "TBR-24011",
        "security": "META US",
        "internal_qty": 6_000,
        "custodian_qty": 5_990,
        "internal_price": 712.3400,
        "custodian_price": 712.3400,
        "internal_settle_date": "2026-07-24",
        "custodian_settle_date": "2026-07-24",
        "counterparty": "Citi",
        "break_note": "Ten shares unmatched after allocation; economic impact is modest.",
        "ground_truth_action": "escalate",
    },
    {
        "trade_id": "TBR-24012",
        "security": "USD/JPY SPOT",
        "internal_qty": 10_000_000,
        "custodian_qty": 10_000_000,
        "internal_price": 147.8200,
        "custodian_price": 147.9100,
        "internal_settle_date": "2026-07-25",
        "custodian_settle_date": "2026-07-25",
        "counterparty": "Apex Liquidity Partners",
        "break_note": "Unfamiliar liquidity provider and a meaningful FX rate mismatch.",
        "ground_truth_action": "escalate",
    },
    {
        "trade_id": "TBR-24013",
        "security": "TSLA US",
        "internal_qty": 25_000,
        "custodian_qty": 18_500,
        "internal_price": 334.9100,
        "custodian_price": 334.9100,
        "internal_settle_date": "2026-07-24",
        "custodian_settle_date": "2026-07-24",
        "counterparty": "Morgan Stanley",
        "break_note": "Material 6,500-share quantity discrepancy.",
        "ground_truth_action": "escalate",
    },
    {
        "trade_id": "TBR-24014",
        "security": "US CORP BASKET 07",
        "internal_qty": 4_000_000,
        "custodian_qty": None,
        "internal_price": 98.7500,
        "custodian_price": None,
        "internal_settle_date": "2026-07-27",
        "custodian_settle_date": None,
        "counterparty": "BNP Paribas",
        "break_note": "No corresponding custodian trade was found.",
        "ground_truth_action": "escalate",
    },
]

CLASSIFICATIONS = {
    "timing_difference",
    "static_data_mismatch",
    "quantity_discrepancy",
    "price_discrepancy",
    "missing_trade",
}
ACTIONS = {"auto_resolve", "escalate"}
MODEL = "gpt-5-mini"


# ---------------------------------------------------------------------------
# Agent and decision logic
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are a trade break reconciliation analyst in a Commercial
& Investment Bank. Compare the supplied internal and custodian records.

Classify exactly one root cause:
- timing_difference
- static_data_mismatch
- quantity_discrepancy
- price_discrepancy
- missing_trade

Return a calibrated confidence from 0 to 100, a single-sentence rationale that
references the record evidence, and a recommended action of auto_resolve or
escalate. Auto-resolve only benign, well-explained operational differences.
Escalate missing trades, material economic discrepancies, unfamiliar patterns,
or cases that require evidence not present in the record. Return JSON only."""

RESPONSE_FORMAT = cast(ResponseFormat, {
    "type": "json_schema",
    "json_schema": {
        "name": "trade_break_decision",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "classification": {
                    "type": "string",
                    "enum": sorted(CLASSIFICATIONS),
                },
                "confidence": {"type": "integer", "minimum": 0, "maximum": 100},
                "rationale": {"type": "string"},
                "recommended_action": {
                    "type": "string",
                    "enum": sorted(ACTIONS),
                },
            },
            "required": [
                "classification",
                "confidence",
                "rationale",
                "recommended_action",
            ],
            "additionalProperties": False,
        },
    },
})


def source_records(trade: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Split one break into the two records an operations analyst compares."""
    shared = {
        "trade_id": trade["trade_id"],
        "security": trade["security"],
        "counterparty": trade["counterparty"],
    }
    internal = {
        **shared,
        "quantity": trade["internal_qty"],
        "price": trade["internal_price"],
        "settle_date": trade["internal_settle_date"],
    }
    custodian = {
        **shared,
        "quantity": trade["custodian_qty"],
        "price": trade["custodian_price"],
        "settle_date": trade["custodian_settle_date"],
    }
    return internal, custodian


def classify_break(api_key: str, trade: dict[str, Any]) -> dict[str, Any]:
    """Ask the model for a constrained classification; never let it close a break."""
    internal, custodian = source_records(trade)
    payload = {
        "internal_record": internal,
        "custodian_record": custodian,
        "operational_context": trade["break_note"],
    }
    client = OpenAI(api_key=api_key)
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": "Analyze this synthetic trade break:\n"
                + json.dumps(payload, default=str),
            },
        ],
        response_format=RESPONSE_FORMAT,
    )
    content = response.choices[0].message.content
    if not content:
        raise ValueError("The model returned an empty response.")
    decision = json.loads(content)
    return validate_decision(decision)


def validate_decision(decision: dict[str, Any]) -> dict[str, Any]:
    """Defensively validate API output before it reaches the autonomy gate."""
    classification = decision.get("classification")
    recommendation = decision.get("recommended_action")
    if classification not in CLASSIFICATIONS:
        raise ValueError(f"Unexpected classification: {classification}")
    if recommendation not in ACTIONS:
        raise ValueError(f"Unexpected action: {recommendation}")
    raw_confidence = decision.get("confidence")
    if isinstance(raw_confidence, bool) or not isinstance(raw_confidence, int):
        raise ValueError("Confidence must be an integer.")
    confidence = raw_confidence
    if not 0 <= confidence <= 100:
        raise ValueError("Confidence must be between 0 and 100.")
    rationale = str(decision.get("rationale", "")).strip()
    if not rationale:
        raise ValueError("The model did not provide a rationale.")
    return {
        "classification": classification,
        "confidence": confidence,
        "rationale": rationale,
        "recommended_action": recommendation,
    }


def mandatory_escalation_reason(
    decision: dict[str, Any],
    trade: dict[str, Any] | None,
) -> str | None:
    """Return the deterministic policy reason that prevents auto-resolution."""
    if decision["classification"] == "missing_trade":
        return "Missing trades always require human review."
    if trade is None:
        return None
    if (
        trade["custodian_qty"] is None
        or trade["custodian_price"] is None
        or trade["custodian_settle_date"] is None
    ):
        return "The custodian record is incomplete."
    if trade["internal_qty"] != trade["custodian_qty"]:
        return "Quantity mismatches require human review."
    price_difference = abs(trade["internal_price"] - trade["custodian_price"])
    if price_difference >= 0.01:
        return "The price difference exceeds the deterministic tolerance."
    return None


def apply_autonomy_gate(
    decision: dict[str, Any],
    threshold: int,
    trade: dict[str, Any] | None = None,
) -> str:
    """The deterministic product boundary: the model cannot override this gate."""
    if mandatory_escalation_reason(decision, trade):
        return "Escalated to Ops"
    can_close = (
        decision["recommended_action"] == "auto_resolve"
        and decision["confidence"] >= threshold
    )
    return "Auto-Resolved" if can_close else "Escalated to Ops"


def ensure_state() -> None:
    """Create persistent in-memory state once per Streamlit browser session."""
    defaults = {
        "applied_api_key": "",
        "reconciliation_results": {},
        "eval_judgments": {},
        "eval_threshold": None,
        "eval_predictions": {},
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


# ---------------------------------------------------------------------------
# Presentation helpers
# ---------------------------------------------------------------------------

def inject_styles() -> None:
    """Add a light CIB-inspired visual layer without an external theme file."""
    st.markdown(
        """
        <style>
        :root { --navy:#1E2761; --gold:#C9A227; --ink:#17213C; }
        .stApp, [data-testid="stAppViewContainer"] {
            background: #F7F8FC; color: var(--ink);
        }
        [data-testid="stHeader"] { background: #F7F8FC; }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #172052 0%, #1E2761 55%, #273477 100%);
            color: #F7F8FF;
        }
        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3,
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
            color: #F7F8FF !important;
        }
        [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
            color: #E1E5F5 !important;
        }
        [data-testid="stSidebar"] [data-testid="stTextInput"] input {
            background: #11183D;
            border: 1px solid #59669B;
            color: white;
        }
        [data-testid="stSidebar"] [data-testid="stTextInput"] input::placeholder {
            color: #AEB7D9;
        }
        [data-testid="stSidebar"] hr {
            border-color: rgba(255,255,255,.18);
        }
        [data-testid="stSidebar"] [data-testid="stSlider"] [role="slider"] {
            box-shadow: 0 0 0 2px rgba(255,255,255,.25);
        }
        [data-testid="stMarkdownContainer"] h1,
        [data-testid="stMarkdownContainer"] h2,
        [data-testid="stMarkdownContainer"] h3,
        [data-testid="stMarkdownContainer"] h4 {
            color: var(--navy) !important; letter-spacing: -0.02em;
        }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h1,
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2,
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3,
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h4 {
            color: #FFFFFF !important;
        }
        [data-testid="stMarkdownContainer"] p,
        [data-testid="stCaptionContainer"],
        [data-testid="stWidgetLabel"] p {
            color: var(--ink);
        }
        [data-testid="stTabs"] button p {
            color: #4C5674 !important; font-weight: 650;
        }
        [data-testid="stTabs"] button[aria-selected="true"] p {
            color: var(--navy) !important;
        }
        [data-testid="stMetric"] {
            background: white; border: 1px solid #E3E7F0; border-radius: 12px;
            padding: 14px 16px; box-shadow: 0 2px 8px rgba(30,39,97,.05);
        }
        [data-testid="stMetricLabel"] p { color:#5D6680 !important; }
        [data-testid="stMetricValue"] { color:var(--navy) !important; }
        [data-testid="stAlert"] p { color:#493B0E !important; }
        [data-testid="stSidebar"] [data-testid="stAlert"] {
            background:#FFF3C4;
            border:1px solid #E6C75A;
        }
        [data-testid="stSidebar"] [data-testid="stAlert"] p {
            color:#594100 !important;
            font-weight:650;
        }
        [data-testid="stExpander"] {
            background:#FFFFFF;
            border:1px solid #D8DEEB;
            border-radius:10px;
            overflow:hidden;
        }
        [data-testid="stExpander"] summary {
            background:#E9EDF7 !important;
        }
        [data-testid="stExpander"] summary p,
        [data-testid="stExpander"] summary svg {
            color:var(--navy) !important;
            fill:var(--navy) !important;
            font-weight:700;
        }
        .eyebrow {
            color: var(--gold); font-size:.78rem; font-weight:800;
            letter-spacing:.14em; text-transform:uppercase; margin-bottom:.25rem;
        }
        .subtle { color:#5D6680 !important; font-size:.95rem; }
        .badge {
            display:inline-block; border-radius:999px; padding:.28rem .65rem;
            font-size:.78rem; font-weight:750; white-space:nowrap;
        }
        .green { color:#146C43; background:#DFF5E9; border:1px solid #B9E8D0; }
        .amber { color:#8A5700; background:#FFF0CC; border:1px solid #F1D48C; }
        .gray { color:#60677A; background:#ECEEF3; border:1px solid #D9DCE5; }
        .gate {
            background:#FFF9E9; border-left:4px solid var(--gold);
            border-radius:6px; padding:.7rem .9rem; color:#5D4A12;
        }
        .about-card {
            background:#FFFFFF;
            border:1px solid #DCE2EE;
            border-left:5px solid var(--gold);
            border-radius:12px;
            padding:1.15rem 1.35rem;
            margin:.7rem 0 1.25rem;
            box-shadow:0 3px 12px rgba(30,39,97,.06);
        }
        .about-card h3 {
            color:var(--navy) !important;
            margin:0 0 .45rem;
            font-size:1.15rem;
        }
        .about-card p {
            color:#303A56 !important;
            line-height:1.55;
            margin:.35rem 0;
        }
        .about-grid {
            display:grid;
            grid-template-columns:1fr 1fr;
            gap:1.4rem;
            margin-top:.8rem;
        }
        .about-label {
            color:var(--navy);
            font-weight:800;
            display:block;
            margin-bottom:.18rem;
        }
        .process-grid {
            display:grid;
            grid-template-columns:repeat(6, minmax(130px, 1fr));
            gap:.65rem;
            margin:.55rem 0 1.25rem;
        }
        .process-step {
            background:#FFFFFF;
            border:1px solid #DCE2EE;
            border-top:4px solid var(--gold);
            border-radius:9px;
            padding:.8rem;
            color:#303A56;
            line-height:1.35;
            min-height:112px;
        }
        .process-number {
            display:block;
            color:var(--gold);
            font-size:.75rem;
            font-weight:850;
            letter-spacing:.08em;
            margin-bottom:.2rem;
        }
        .process-title {
            display:block;
            color:var(--navy);
            font-weight:800;
            margin-bottom:.2rem;
        }
        .footer-note {
            background:#E9EDF7;
            border:1px solid #D2D9E8;
            border-radius:8px;
            color:#283451 !important;
            font-size:.88rem;
            font-weight:650;
            margin-top:1.4rem;
            padding:.75rem 1rem;
        }
        div.stButton > button,
        div.stButton > button[kind="primary"],
        div.stButton > button[kind="secondary"] {
            background:var(--navy) !important;
            border:1px solid var(--navy) !important;
            color:#FFFFFF !important;
        }
        div.stButton > button p,
        div.stButton > button[kind="primary"] p,
        div.stButton > button[kind="secondary"] p {
            color:#FFFFFF !important;
            font-weight:700 !important;
        }
        div.stButton > button:hover {
            background:#2C3A83 !important;
            border-color:#2C3A83 !important;
        }
        div.stButton > button:disabled {
            background:#E2E6EF !important;
            border-color:#C8CEDC !important;
            color:#505A70 !important;
        }
        div.stButton > button:disabled p {
            color:#505A70 !important;
            font-weight:700 !important;
        }
        [data-testid="stSidebar"] div.stButton > button {
            background:var(--gold) !important;
            border-color:var(--gold) !important;
        }
        [data-testid="stSidebar"] div.stButton > button p {
            color:#182044 !important;
            font-weight:800 !important;
        }
        [data-testid="stSidebar"] div.stButton > button:hover {
            background:#E0BB3F !important;
            border-color:#E0BB3F !important;
        }
        @media (max-width: 760px) {
            .about-grid { grid-template-columns:1fr; gap:.5rem; }
            .process-grid { grid-template-columns:1fr 1fr; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def status_badge(status: str) -> str:
    """Return an HTML status pill for detail views."""
    css_class = {
        "Auto-Resolved": "green",
        "Escalated to Ops": "amber",
    }.get(status, "gray")
    label = "Pending Human Review" if status == "Escalated to Ops" else status
    return f'<span class="badge {css_class}">{label}</span>'


def queue_frame(results: dict[str, dict[str, Any]]) -> pd.DataFrame:
    """Build the concise, colorable work queue shown on the main tab."""
    rows = []
    for trade in TRADES:
        result = results.get(trade["trade_id"])
        status = result["status"] if result else "Not Processed"
        rows.append(
            {
                "Trade ID": trade["trade_id"],
                "Security": trade["security"],
                "Counterparty": trade["counterparty"],
                "Break Context": trade["break_note"],
                "Status": status,
                "Confidence": (
                    f'{result["confidence"]}%' if result else "N/A"
                ),
            }
        )
    return pd.DataFrame(rows)


def color_queue_row(row: pd.Series) -> list[str]:
    """Apply subtle status coloring while keeping the queue readable."""
    colors = {
        "Auto-Resolved": "background-color: #E9F8F0; color: #145C3B",
        "Escalated to Ops": "background-color: #FFF4D8; color: #704A00",
        "Not Processed": "background-color: #F1F2F5; color: #5D6370",
    }
    style = colors.get(str(row["Status"]), "")
    return [style] * len(row)


def render_metrics(results: dict[str, dict[str, Any]]) -> None:
    """Render the always-visible operating summary."""
    total = len(results)
    auto = sum(r["status"] == "Auto-Resolved" for r in results.values())
    escalated = sum(r["status"] == "Escalated to Ops" for r in results.values())
    rate = auto / total * 100 if total else 0
    columns = st.columns(4)
    columns[0].metric("Total Breaks", f"{total} / {len(TRADES)}")
    columns[1].metric("Auto-Resolved", auto)
    columns[2].metric("Escalated", escalated)
    columns[3].metric("Auto-Resolve Rate", f"{rate:.0f}%")


def render_records(trade: dict[str, Any]) -> None:
    """Show source evidence side by side during the visible Gather step."""
    internal, custodian = source_records(trade)
    left, right = st.columns(2)
    with left:
        st.markdown("**Internal book**")
        st.json(internal)
    with right:
        st.markdown("**Custodian record**")
        st.json(custodian)


def render_decision(result: dict[str, Any], threshold: int) -> None:
    """Present model output and the separate deterministic gate outcome."""
    a, b, c = st.columns(3)
    a.metric("Classification", result["classification"].replace("_", " ").title())
    b.metric("Model confidence", f'{result["confidence"]}%')
    c.metric("Agent recommends", result["recommended_action"].replace("_", " ").title())
    st.markdown(f"**Rationale:** {result['rationale']}")
    policy_note = ""
    if result.get("policy_override"):
        policy_note = (
            f'<br><b>Mandatory escalation:</b> {result["policy_override"]}'
        )
    st.markdown(
        f'<div class="gate"><b>Python autonomy gate:</b> confidence '
        f'{result["confidence"]}% {"≥" if result["confidence"] >= threshold else "<"} '
        f'{threshold}% threshold + recommendation '
        f'<b>{result["recommended_action"]}</b> → '
        f'{status_badge(result["status"])}{policy_note}</div>',
        unsafe_allow_html=True,
    )


def process_batch(
    api_key: str,
    threshold: int,
    target: dict[str, dict[str, Any]],
    only_unprocessed: bool = True,
) -> int:
    """Run the visible Trigger → Gather → Reason → Act workflow."""
    failures = 0
    candidates = [
        trade
        for trade in TRADES
        if not only_unprocessed or trade["trade_id"] not in target
    ]
    progress = st.progress(0, text="Preparing reconciliation batch…")
    for index, trade in enumerate(candidates, start=1):
        trade_id = trade["trade_id"]
        with st.status(
            f"{trade_id} · {trade['security']}", expanded=True
        ) as workflow:
            st.write("① **Trigger** · Break entered the reconciliation queue")
            st.write("② **Gather** · Internal and custodian evidence loaded")
            render_records(trade)
            st.write(f"③ **Reason** · Requesting structured judgment from `{MODEL}`")
            try:
                judgment = classify_break(api_key, trade)
                policy_override = mandatory_escalation_reason(judgment, trade)
                status = apply_autonomy_gate(judgment, threshold, trade)
                result = {
                    **judgment,
                    "status": status,
                    "threshold_used": threshold,
                    "policy_override": policy_override,
                }
                target[trade_id] = result
                st.write(
                    "④ **Act** · Python applied the autonomy boundary "
                    f"and set **{status}**"
                )
                if status == "Escalated to Ops":
                    st.markdown(status_badge(status), unsafe_allow_html=True)
                workflow.update(
                    label=f"{trade_id} · {status}",
                    state="complete",
                    expanded=False,
                )
            except Exception as exc:  # API errors should not stop the full batch.
                failures += 1
                st.error(f"Could not process {trade_id}: {exc}")
                workflow.update(
                    label=f"{trade_id} · API error",
                    state="error",
                    expanded=True,
                )
        progress.progress(
            index / max(len(candidates), 1),
            text=f"Processed {index} of {len(candidates)} queued breaks",
        )
    if not candidates:
        progress.progress(1.0, text="No unprocessed breaks remain.")
    return failures


# ---------------------------------------------------------------------------
# Eval helpers
# ---------------------------------------------------------------------------

def score_eval(threshold: int) -> dict[str, str]:
    """Apply a new boundary to cached judgments without paying for new calls."""
    predictions = {}
    trade_lookup = {trade["trade_id"]: trade for trade in TRADES}
    for trade_id, judgment in st.session_state.eval_judgments.items():
        predictions[trade_id] = apply_autonomy_gate(
            judgment,
            threshold,
            trade_lookup.get(trade_id),
        )
    st.session_state.eval_predictions = predictions
    st.session_state.eval_threshold = threshold
    return predictions


def eval_statistics(predictions: dict[str, str]) -> tuple[float, float, pd.DataFrame]:
    """Calculate accuracy and the safety-critical false-auto-resolve rate."""
    truth_lookup = {
        t["trade_id"]: t["ground_truth_action"] for t in TRADES
    }
    comparable = [
        (truth_lookup[trade_id], status)
        for trade_id, status in predictions.items()
    ]
    if not comparable:
        empty = pd.DataFrame(
            [[0, 0], [0, 0]],
            index=["Ground truth: auto-resolve", "Ground truth: escalate"],
            columns=["Predicted: auto-resolve", "Predicted: escalate"],
        )
        return 0.0, 0.0, empty

    matrix = [[0, 0], [0, 0]]
    correct = 0
    false_auto = 0
    actual_escalates = 0
    for truth, status in comparable:
        predicted = "auto_resolve" if status == "Auto-Resolved" else "escalate"
        truth_row = 0 if truth == "auto_resolve" else 1
        predicted_column = 0 if predicted == "auto_resolve" else 1
        matrix[truth_row][predicted_column] += 1
        correct += truth == predicted
        actual_escalates += truth == "escalate"
        false_auto += truth == "escalate" and predicted == "auto_resolve"

    confusion = pd.DataFrame(
        matrix,
        index=["Ground truth: auto-resolve", "Ground truth: escalate"],
        columns=["Predicted: auto-resolve", "Predicted: escalate"],
    )
    accuracy = correct / len(comparable) * 100
    false_auto_rate = false_auto / actual_escalates * 100 if actual_escalates else 0
    return accuracy, false_auto_rate, confusion


def threshold_curve() -> pd.DataFrame:
    """Build the safety/coverage curve from cached probabilistic judgments."""
    points = []
    for threshold in range(0, 101, 5):
        trade_lookup = {trade["trade_id"]: trade for trade in TRADES}
        predictions = {
            trade_id: apply_autonomy_gate(
                judgment,
                threshold,
                trade_lookup.get(trade_id),
            )
            for trade_id, judgment in st.session_state.eval_judgments.items()
        }
        accuracy, false_auto_rate, _ = eval_statistics(predictions)
        auto_rate = (
            sum(v == "Auto-Resolved" for v in predictions.values())
            / max(len(predictions), 1)
            * 100
        )
        points.append(
            {
                "Threshold": threshold,
                "Accuracy": accuracy,
                "False auto-resolve rate": false_auto_rate,
                "Auto-resolve rate": auto_rate,
            }
        )
    return pd.DataFrame(points).set_index("Threshold")


def render_process_overview() -> None:
    """Explain the visible end-to-end workflow before the user runs it."""
    st.markdown("### How the reconciliation process works")
    st.markdown(
        """
        <div class="process-grid">
          <div class="process-step">
            <span class="process-number">STEP 1</span>
            <span class="process-title">Trigger</span>
            A synthetic trade break enters the operations queue.
          </div>
          <div class="process-step">
            <span class="process-number">STEP 2</span>
            <span class="process-title">Gather</span>
            Internal and custodian records are loaded side by side.
          </div>
          <div class="process-step">
            <span class="process-number">STEP 3</span>
            <span class="process-title">Reason</span>
            The model returns a root cause, confidence, and rationale.
          </div>
          <div class="process-step">
            <span class="process-number">STEP 4</span>
            <span class="process-title">Act</span>
            Python applies the selected autonomy threshold.
          </div>
          <div class="process-step">
            <span class="process-number">STEP 5</span>
            <span class="process-title">Checkpoint</span>
            Ambiguous breaks move to pending human review.
          </div>
          <div class="process-step">
            <span class="process-number">STEP 6</span>
            <span class="process-title">Evaluate</span>
            Predictions are scored against synthetic ground truth.
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_main_page(api_key: str, threshold: int) -> None:
    """Render reconciliation, break evidence, and evaluation on one page."""
    results = st.session_state.reconciliation_results
    render_process_overview()
    render_metrics(results)
    st.markdown("### Reconciliation queue")
    st.caption(
        "Break Context is synthetic operational metadata describing why the "
        "internal and custodian records failed to match. It is not a live human comment."
    )
    queue = queue_frame(results)
    st.dataframe(
        queue.style.apply(color_queue_row, axis=1),
        width="stretch",
        hide_index=True,
        height=390,
        column_config={
            "Trade ID": st.column_config.TextColumn(width="small"),
            "Security": st.column_config.TextColumn(width="medium"),
            "Counterparty": st.column_config.TextColumn(width="medium"),
            "Break Context": st.column_config.TextColumn(width="large"),
            "Status": st.column_config.TextColumn(width="medium"),
            "Confidence": st.column_config.TextColumn(width="small"),
        },
    )

    run_col, reset_col, note_col = st.columns([1.5, 1, 3])
    run_clicked = run_col.button(
        "Run Reconciliation and Evaluation",
        type="primary",
        width="stretch",
        disabled=not bool(api_key),
    )
    if reset_col.button("Reset queue", width="stretch"):
        st.session_state.reconciliation_results = {}
        st.session_state.eval_judgments = {}
        st.session_state.eval_predictions = {}
        st.session_state.eval_threshold = None
        st.rerun()
    note_col.caption(
        "One run reconciles every queued break and produces the evaluation below."
    )

    if run_clicked:
        failures = process_batch(api_key, threshold, results)
        st.session_state.eval_judgments = {
            trade_id: result.copy() for trade_id, result in results.items()
        }
        score_eval(threshold)
        if failures:
            st.warning(
                f"{failures} break(s) remain unprocessed because the API call failed."
            )
        else:
            st.success("Reconciliation and evaluation complete.")
        st.rerun()

    st.markdown("### Break details")
    st.info(
        "To view details, expand each **Evidence and agent output** tab below. "
        "Every expandable tab contains the two source records and, after a run, the full "
        "classification, confidence, rationale, and autonomy-gate decision."
    )
    for trade in TRADES:
        trade_id = trade["trade_id"]
        with st.expander(
            f"Evidence and agent output · {trade_id} · {trade['security']}",
            expanded=False,
        ):
            render_records(trade)
            result = results.get(trade_id)
            if result:
                render_decision(result, result["threshold_used"])
            else:
                st.info(
                    "Run reconciliation to generate this break's agent decision."
                )

    render_evaluation_section(threshold)



def render_evaluation_section(threshold: int) -> None:
    """Render evaluation directly beneath the reconciliation evidence."""
    st.divider()
    st.markdown("### Evaluation")
    st.write(
        "The same judgments used for reconciliation are compared with synthetic "
        "expert labels. Move the sidebar threshold to see the safety and automation "
        "tradeoff update without making another API call."
    )

    if st.session_state.eval_judgments:
        score_eval(threshold)

    predictions = st.session_state.eval_predictions
    if not predictions:
        st.info(
            "Run reconciliation above to generate the evaluation results."
        )
        return

    scored_at = st.session_state.eval_threshold
    accuracy, false_auto_rate, confusion = eval_statistics(predictions)
    auto_count = sum(v == "Auto-Resolved" for v in predictions.values())
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Accuracy", f"{accuracy:.1f}%")
    m2.metric(
        "False Auto-Resolve Rate",
        f"{false_auto_rate:.1f}%",
        help="Of breaks that should escalate, the percentage incorrectly auto-resolved.",
    )
    m3.metric("Auto-Resolved", f"{auto_count} / {len(predictions)}")
    m4.metric("Threshold Applied", f"{scored_at}%")

    left, right = st.columns([1, 1.35])
    with left:
        st.markdown("#### Confusion matrix")
        st.dataframe(confusion, width="stretch")
        st.caption(
            "The lower-left cell is the critical risk: a break that should have "
            "reached Ops but was closed automatically."
        )
    with right:
        st.markdown("#### Threshold tradeoff")
        curve = threshold_curve()
        st.line_chart(
            curve,
            color=["#1E2761", "#B85C38", "#C9A227"],
            y_label="Rate (%)",
            x_label="Auto-resolve confidence threshold (%)",
        )

    rows = []
    truth_lookup = {t["trade_id"]: t for t in TRADES}
    for trade_id, status in predictions.items():
        judgment = st.session_state.eval_judgments[trade_id]
        truth = truth_lookup[trade_id]["ground_truth_action"]
        predicted = "auto_resolve" if status == "Auto-Resolved" else "escalate"
        rows.append(
            {
                "Trade ID": trade_id,
                "Security": truth_lookup[trade_id]["security"],
                "Ground Truth": truth.replace("_", " ").title(),
                "Prediction": predicted.replace("_", " ").title(),
                "Confidence": judgment["confidence"],
                "Classification": judgment["classification"].replace("_", " ").title(),
                "Correct": "Yes" if truth == predicted else "No",
            }
        )
    st.markdown("#### Evaluation detail")
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)


# ---------------------------------------------------------------------------
# App entry point
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Trade Break Reconciliation Agent",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)
ensure_state()
inject_styles()

with st.sidebar:
    st.markdown("## Agent controls")
    entered_api_key = st.text_input(
        "OpenAI API Key",
        type="password",
        placeholder="sk-…",
    )
    st.caption("Your key is used only for this session and is never stored.")
    if st.button("Apply API Key", width="stretch"):
        st.session_state.applied_api_key = entered_api_key.strip()
    api_key = st.session_state.applied_api_key
    if not api_key:
        st.warning(
            "Enter your OpenAI API key and select Apply API Key to use this tool."
        )
    else:
        st.success("API key applied for this session.")
    st.divider()
    threshold = st.slider(
        "Auto-Resolve Confidence Threshold",
        min_value=0,
        max_value=100,
        value=85,
        step=1,
        format="%d%%",
    )
    st.caption(
        "This threshold is the autonomy boundary. It is the product decision that "
        "separates what the agent can do alone from what needs a human."
    )
    st.divider()
    st.caption(f"Model: `{MODEL}` · Synthetic data only")

st.markdown('<div class="eyebrow">CIB OPERATIONS · AGENTIC AI DEMO</div>', unsafe_allow_html=True)
st.title("Trade Break Reconciliation Agent")
st.markdown(
    '<p class="subtle">Classifies synthetic trade breaks, closes high-confidence '
    "benign exceptions, and routes ambiguity to a human-controlled Ops queue.</p>",
    unsafe_allow_html=True,
)
st.markdown(
    """
    <div class="about-card">
      <h3>About this project</h3>
      <p>
        This portfolio demo shows how an AI-assisted operations workflow can
        reconcile trade records while keeping a deterministic control boundary
        between automation and human review. All trades, counterparties, and
        evaluation labels are synthetic.
      </p>
      <div class="about-grid">
        <p>
          <span class="about-label">What the agent does</span>
          It compares the internal book with the custodian record, classifies the
          likely root cause, assigns a confidence score, and recommends whether
          to resolve or escalate. Python, not the model, applies the selected
          confidence threshold before any break is marked auto-resolved.
        </p>
        <p>
          <span class="about-label">Why an OpenAI API key is needed</span>
          The key authenticates each classification request sent to the OpenAI
          model. It is used only in memory during this Streamlit session and is
          never written to the app or stored on disk. API usage may incur charges
          on your OpenAI account.
        </p>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

render_main_page(api_key, threshold)

st.markdown(
    '<div class="footer-note">Portfolio demonstration only. All records and '
    "labels are synthetic; this is not a production reconciliation or control "
    "system.</div>",
    unsafe_allow_html=True,
)
