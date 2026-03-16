"""
app.py
------
Main Streamlit application for the AI-Powered Insurance Risk
& Policy Analyzer with Loophole Detection.

Run with:
    streamlit run app.py
"""

import streamlit as st
import pandas as pd

# ── Module imports ────────────────────────────
from modules.risk_engine import get_risk_profile
from modules.coverage_engine import get_coverage_recommendation
from modules.allocation_engine import calculate_allocation
from document_analysis.pdf_parser import extract_text, split_into_clauses
from document_analysis.clause_detector import detect_risky_clauses
from document_analysis.llm_analyzer import (
    analyze_clauses_with_llm,
    generate_explanation,
)
from utils.config import DISEASE_OPTIONS, LLM_MODEL

# ──────────────────────────────────────────────
# Page Configuration
# ──────────────────────────────────────────────
st.set_page_config(
    page_title="Insurance Risk & Policy Analyzer",
    page_icon="🛡️",
    layout="wide",
)

# ──────────────────────────────────────────────
# Custom CSS for a cleaner look
# ──────────────────────────────────────────────
st.markdown(
    """
    <style>
    .block-container {padding-top: 2rem;}
    .stMetric {background: #f8f9fb; border-radius: 12px; padding: 16px;}
    h1 {color: #1a3c6e;}
    h2, h3 {color: #2c5f8a;}
    .severity-high {color: #d32f2f; font-weight: bold;}
    .severity-medium {color: #f57c00; font-weight: bold;}
    .severity-low {color: #388e3c; font-weight: bold;}
    </style>
    """,
    unsafe_allow_html=True,
)

# ──────────────────────────────────────────────
# Header
# ──────────────────────────────────────────────
st.title("🛡️ AI-Powered Insurance Risk & Policy Analyzer")
st.markdown(
    "Get personalized insurance coverage recommendations and detect "
    "risky clauses in your policy documents using AI."
)
st.divider()

# ──────────────────────────────────────────────
# Sidebar – API Key & Model Info
# ──────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Settings")
    api_key = st.text_input(
        "Groq API Key",
        type="password",
        help=(
            "Required for LLM-powered analysis. "
            "Get your free key at https://console.groq.com/keys"
        ),
    )
    st.markdown("---")
    st.markdown(f"**Active Model:** `{LLM_MODEL}`")
    st.markdown("**Provider:** [Groq](https://groq.com) (ultra-fast inference)")
    st.markdown("---")
    st.caption(
        "Your API key is used only during this session and is never stored. "
        "Groq free tier: 30 req/min, 14,400 req/day."
    )

# ──────────────────────────────────────────────
# Section 1 – User Input Form
# ──────────────────────────────────────────────
st.header("📋 Step 1 — Your Profile")

col1, col2, col3 = st.columns(3)

with col1:
    age = st.number_input("Age", min_value=18, max_value=100, value=35, step=1)
    gender = st.selectbox("Gender", ["Male", "Female", "Other"])

with col2:
    annual_income = st.number_input(
        "Annual Income ($)",
        min_value=10_000,
        max_value=10_000_000,
        value=75_000,
        step=5_000,
        format="%d",
    )
    smoking = st.selectbox("Do you smoke?", ["No", "Yes"])

with col3:
    diseases = st.multiselect(
        "Pre-existing Diseases",
        options=DISEASE_OPTIONS,
        default=["None"],
    )
    dependents = st.number_input(
        "Number of Dependents", min_value=0, max_value=15, value=1, step=1
    )

# Clean up disease selection
if "None" in diseases and len(diseases) > 1:
    diseases = [d for d in diseases if d != "None"]
disease_str = ", ".join(diseases) if diseases else "None"
is_smoker = smoking == "Yes"

st.divider()

# ──────────────────────────────────────────────
# Section 2 – Generate Recommendation
# ──────────────────────────────────────────────
if st.button(
    "🚀 Generate Insurance Recommendation",
    type="primary",
    use_container_width=True,
):

    # --- Risk Profiling ---
    risk = get_risk_profile(age, gender, is_smoker, disease_str, dependents)
    risk_score = risk["risk_score"]
    risk_category = risk["risk_category"]

    # --- Coverage ---
    cov = get_coverage_recommendation(annual_income, risk_category)

    # --- Allocation ---
    allocation = calculate_allocation(is_smoker, disease_str, age, dependents)

    # Store in session state so downstream sections can use the data
    st.session_state["risk_score"] = risk_score
    st.session_state["risk_category"] = risk_category
    st.session_state["coverage"] = cov
    st.session_state["allocation"] = allocation
    st.session_state["user_profile"] = {
        "age": age,
        "gender": gender,
        "income": annual_income,
        "smoking": is_smoker,
        "diseases": disease_str,
        "dependents": dependents,
    }

# ── Display results if available ──────────────
if "risk_score" in st.session_state:
    st.header("📊 Your Insurance Recommendation")

    risk_score = st.session_state["risk_score"]
    risk_category = st.session_state["risk_category"]
    cov = st.session_state["coverage"]
    allocation = st.session_state["allocation"]

    # Metrics row
    m1, m2, m3 = st.columns(3)
    m1.metric("Risk Score", f"{risk_score} / 10")

    category_colors = {"Low": "🟢", "Medium": "🟡", "High": "🔴"}
    m2.metric(
        "Risk Category",
        f"{category_colors.get(risk_category, '')} {risk_category}",
    )
    m3.metric(
        "Recommended Coverage",
        f"${cov['recommended_coverage']:,.0f}",
        f"{cov['multiplier']}× annual income",
    )

    st.markdown("---")

    # Allocation chart
    st.subheader("🧩 Insurance Portfolio Allocation")

    alloc_col1, alloc_col2 = st.columns([1, 1])

    with alloc_col1:
        alloc_df = pd.DataFrame(
            {
                "Category": list(allocation.keys()),
                "Allocation (%)": list(allocation.values()),
            }
        )
        st.dataframe(alloc_df, use_container_width=True, hide_index=True)

    with alloc_col2:
        chart_df = pd.DataFrame.from_dict(
            allocation, orient="index", columns=["Percentage"]
        )
        st.bar_chart(chart_df, horizontal=True)

    # Coverage breakdown
    st.subheader("💰 Coverage Breakdown by Category")
    total_cov = cov["recommended_coverage"]
    breakdown = {
        k: f"${total_cov * v / 100:,.0f}" for k, v in allocation.items()
    }
    b1, b2, b3 = st.columns(3)
    cats = list(breakdown.keys())
    vals = list(breakdown.values())
    b1.metric(cats[0], vals[0])
    b2.metric(cats[1], vals[1])
    b3.metric(cats[2], vals[2])

    st.divider()

# ──────────────────────────────────────────────
# Section 3 – Policy Document Analysis
# ──────────────────────────────────────────────
st.header("📄 Step 2 — Analyze Your Insurance Policy")
st.markdown(
    "Upload your insurance policy document (PDF or TXT) to detect "
    "risky clauses, loopholes, and hidden obligations."
)

uploaded_file = st.file_uploader(
    "Upload Policy Document",
    type=["pdf", "txt"],
    help="Supported formats: PDF, TXT",
)

if uploaded_file is not None:
    if st.button(
        "🔍 Analyze Insurance Policy",
        type="primary",
        use_container_width=True,
    ):
        with st.spinner("Extracting text from document..."):
            raw_text = extract_text(uploaded_file.read(), uploaded_file.name)
            clauses = split_into_clauses(raw_text)

        st.success(
            f"✅ Extracted **{len(clauses)}** clauses from the document."
        )

        # ── Rule-Based Detection ──────────────
        with st.spinner("Running rule-based clause detection..."):
            rule_findings = detect_risky_clauses(clauses)

        # ── LLM Analysis ─────────────────────
        llm_findings = []
        if api_key:
            with st.spinner(
                f"Running AI-powered deep analysis ({LLM_MODEL} via Groq)..."
            ):
                llm_findings = analyze_clauses_with_llm(clauses, api_key)
        else:
            st.warning(
                "⚠️ Add your Groq API key in the sidebar to enable "
                "AI-powered deep analysis."
            )

        # ── Combine findings ──────────────────
        all_findings = rule_findings + llm_findings
        st.session_state["policy_findings"] = all_findings

        # ── Display Results ───────────────────
        st.header("🔎 Policy Analysis Results")

        if not all_findings:
            st.info(
                "No risky clauses were detected. This policy appears "
                "relatively clean — but always read the fine print!"
            )
        else:
            st.warning(
                f"⚠️ **{len(all_findings)}** potentially risky "
                f"clause(s) detected."
            )

            for i, finding in enumerate(all_findings, 1):
                severity = finding.get("severity", "Medium")
                sev_class = f"severity-{severity.lower()}"
                risk_type = finding.get("risk_type", "Unknown")

                with st.expander(
                    f"Finding #{i}  —  [{severity}] {risk_type}",
                    expanded=(i <= 3),
                ):
                    st.markdown(
                        f"**Severity:** "
                        f"<span class='{sev_class}'>{severity}</span>",
                        unsafe_allow_html=True,
                    )
                    st.markdown(f"**Risk Type:** {risk_type}")

                    # Show matched keywords if rule-based
                    if "matched_keywords" in finding:
                        kws = ", ".join(finding["matched_keywords"])
                        st.markdown(f"**Matched Keywords:** `{kws}`")

                    st.markdown("**Clause Excerpt:**")
                    st.text(finding.get("clause_text", "N/A")[:600])

                    st.markdown("**Explanation:**")
                    st.info(
                        finding.get("explanation", "No explanation available.")
                    )

        st.divider()

        # ── AI Explanation Summary ────────────
        if api_key and "user_profile" in st.session_state:
            st.header("🤖 AI Explanation Summary")
            with st.spinner("Generating personalized AI explanation..."):
                explanation = generate_explanation(
                    user_profile=st.session_state["user_profile"],
                    risk_score=st.session_state.get("risk_score", 0),
                    risk_category=st.session_state.get(
                        "risk_category", "N/A"
                    ),
                    coverage=st.session_state.get("coverage", {}).get(
                        "recommended_coverage", 0
                    ),
                    allocation=st.session_state.get("allocation", {}),
                    policy_findings=all_findings,
                    api_key=api_key,
                )
            st.markdown(explanation)

        elif api_key and "user_profile" not in st.session_state:
            st.info(
                "💡 Generate your insurance recommendation first (Step 1) "
                "to get a complete AI explanation."
            )

# ──────────────────────────────────────────────
# Standalone AI Explanation (no document)
# ──────────────────────────────────────────────
if (
    "user_profile" in st.session_state
    and "policy_findings" not in st.session_state
    and api_key
):
    st.divider()
    st.header("🤖 AI Explanation Summary")
    if st.button("Generate AI Explanation (without policy analysis)"):
        with st.spinner("Generating personalized AI explanation..."):
            explanation = generate_explanation(
                user_profile=st.session_state["user_profile"],
                risk_score=st.session_state["risk_score"],
                risk_category=st.session_state["risk_category"],
                coverage=st.session_state["coverage"][
                    "recommended_coverage"
                ],
                allocation=st.session_state["allocation"],
                policy_findings=[],
                api_key=api_key,
            )
        st.markdown(explanation)

# ──────────────────────────────────────────────
# Footer
# ──────────────────────────────────────────────
st.divider()
st.caption(
    f"Built with Streamlit & {LLM_MODEL} via Groq  •  "
    "This tool provides general guidance only and does not constitute "
    "professional insurance advice."
)