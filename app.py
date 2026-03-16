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
import plotly.graph_objects as go
import plotly.express as px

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
from utils.config import DISEASE_OPTIONS, LLM_MODEL, CURRENCY_SYMBOL


# ──────────────────────────────────────────────
# Helper: Format numbers in Indian style
# ──────────────────────────────────────────────
def format_inr(amount: float) -> str:
    """
    Format a number in Indian numbering style.
    Example: 1125000 → ₹11,25,000
    """
    if amount < 0:
        return f"-{format_inr(-amount)}"

    s = str(int(amount))
    if len(s) <= 3:
        return f"{CURRENCY_SYMBOL}{s}"

    # Last 3 digits
    last3 = s[-3:]
    remaining = s[:-3]

    # Group remaining digits in pairs from right
    groups = []
    while len(remaining) > 2:
        groups.insert(0, remaining[-2:])
        remaining = remaining[:-2]
    if remaining:
        groups.insert(0, remaining)

    formatted = ",".join(groups) + "," + last3
    return f"{CURRENCY_SYMBOL}{formatted}"


def format_inr_short(amount: float) -> str:
    """
    Format large amounts in short Indian notation.
    Example: 11250000 → ₹1.13 Cr | 1125000 → ₹11.25 L
    """
    if amount >= 1_00_00_000:
        return f"{CURRENCY_SYMBOL}{amount / 1_00_00_000:.2f} Cr"
    elif amount >= 1_00_000:
        return f"{CURRENCY_SYMBOL}{amount / 1_00_000:.2f} L"
    elif amount >= 1_000:
        return f"{CURRENCY_SYMBOL}{amount / 1_000:.1f} K"
    else:
        return f"{CURRENCY_SYMBOL}{amount:,.0f}"


# ──────────────────────────────────────────────
# Page Configuration
# ──────────────────────────────────────────────
st.set_page_config(
    page_title="InsureAI — Smart Insurance Analyzer",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ──────────────────────────────────────────────
# Full Custom CSS
# ──────────────────────────────────────────────
st.markdown(
    """
    <style>
    /* ─── Global ─── */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
        max-width: 1200px;
    }

    :root {
        --surface-dark: rgba(15, 23, 42, 0.62);
        --surface-dark-soft: rgba(15, 23, 42, 0.45);
        --border-dark: #2b3f59;
        --text-main: #e5eefb;
        --text-muted: #a9bdd7;
    }

    /* ─── Hero Banner ─── */
    .hero-banner {
        background: linear-gradient(135deg, #0f2027 0%, #203a43 50%, #2c5364 100%);
        border-radius: 16px;
        padding: 2.5rem 2rem;
        margin-bottom: 2rem;
        text-align: center;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.15);
    }
    .hero-banner h1 {
        color: #ffffff !important;
        font-size: 2.2rem;
        font-weight: 700;
        margin-bottom: 0.5rem;
        letter-spacing: -0.5px;
    }
    .hero-banner p {
        color: #b0c4de;
        font-size: 1.05rem;
        margin: 0;
        font-weight: 300;
    }

    /* ─── Section Headers ─── */
    .section-header {
        background: linear-gradient(135deg, rgba(12, 28, 44, 0.86) 0%, rgba(22, 44, 67, 0.74) 100%);
        border: 1px solid var(--border-dark);
        border-left: 4px solid #38bdf8;
        border-radius: 0 12px 12px 0;
        padding: 1rem 1.5rem;
        margin: 1.5rem 0 1rem 0;
    }
    .section-header h2 {
        color: var(--text-main) !important;
        font-size: 1.35rem;
        font-weight: 600;
        margin: 0;
    }
    .section-header p {
        color: var(--text-muted);
        font-size: 0.9rem;
        margin: 0.3rem 0 0 0;
    }

    /* ─── Metric Cards ─── */
    .metric-card {
        background: var(--surface-dark);
        border-radius: 14px;
        padding: 1.5rem;
        text-align: center;
        box-shadow: 0 2px 12px rgba(0, 0, 0, 0.12);
        border: 1px solid var(--border-dark);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .metric-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.1);
    }
    .metric-card .label {
        color: var(--text-muted);
        font-size: 0.8rem;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        margin-bottom: 0.5rem;
    }
    .metric-card .value {
        font-size: 1.8rem;
        font-weight: 700;
        margin-bottom: 0.25rem;
        line-height: 1.2;
    }
    .metric-card .sub {
        color: #9fb3cd;
        font-size: 0.8rem;
        font-weight: 400;
    }

    .value-blue { color: #1e40af; }
    .value-green { color: #059669; }
    .value-amber { color: #d97706; }
    .value-red { color: #dc2626; }
    .value-purple { color: #7c3aed; }

    /* ─── Risk Badge ─── */
    .risk-badge {
        display: inline-block;
        padding: 0.35rem 1rem;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        letter-spacing: 0.5px;
    }
    .risk-low {
        background: #d1fae5;
        color: #065f46;
    }
    .risk-medium {
        background: #fef3c7;
        color: #92400e;
    }
    .risk-high {
        background: #fee2e2;
        color: #991b1b;
    }

    /* ─── Severity Tags ─── */
    .severity-tag {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 6px;
        font-size: 0.78rem;
        font-weight: 600;
    }
    .sev-high {
        background: #fecaca;
        color: #991b1b;
    }
    .sev-medium {
        background: #fed7aa;
        color: #9a3412;
    }
    .sev-low {
        background: #d9f99d;
        color: #3f6212;
    }

    /* ─── Finding Card ─── */
    .finding-card {
        background: var(--surface-dark);
        border-radius: 12px;
        padding: 1.25rem 1.5rem;
        margin-bottom: 1rem;
        border: 1px solid var(--border-dark);
        box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04);
    }
    .finding-card-high {
        border-left: 4px solid #ef4444;
    }
    .finding-card-medium {
        border-left: 4px solid #f59e0b;
    }
    .finding-card-low {
        border-left: 4px solid #84cc16;
    }
    .finding-title {
        font-weight: 600;
        font-size: 0.95rem;
        color: var(--text-main);
        margin-bottom: 0.5rem;
    }
    .finding-clause {
        background: rgba(15, 23, 42, 0.55);
        border-radius: 8px;
        padding: 0.75rem 1rem;
        font-size: 0.85rem;
        color: #c7d7eb;
        border: 1px solid #334a66;
        margin: 0.5rem 0;
        max-height: 120px;
        overflow-y: auto;
    }
    .finding-explanation {
        background: rgba(14, 116, 144, 0.18);
        border-radius: 8px;
        padding: 0.75rem 1rem;
        font-size: 0.85rem;
        color: #d2eaff;
        border: 1px solid #2f5f8b;
        margin-top: 0.5rem;
    }
    .keyword-tag {
        display: inline-block;
        background: rgba(15, 23, 42, 0.65);
        color: #c2d4ea;
        padding: 0.15rem 0.5rem;
        border-radius: 4px;
        font-size: 0.75rem;
        margin: 0.1rem;
        font-family: monospace;
    }

    /* ─── Allocation Breakdown Card ─── */
    .alloc-card {
        background: var(--surface-dark);
        border-radius: 14px;
        padding: 1.25rem;
        text-align: center;
        border: 1px solid var(--border-dark);
        box-shadow: 0 2px 8px rgba(0,0,0,0.04);
    }
    .alloc-icon { font-size: 2rem; margin-bottom: 0.5rem; }
    .alloc-name {
        font-size: 0.82rem;
        color: var(--text-muted);
        font-weight: 500;
        margin-bottom: 0.4rem;
    }
    .alloc-pct {
        font-size: 1.5rem;
        font-weight: 700;
        color: var(--text-main);
    }
    .alloc-amount {
        font-size: 0.9rem;
        color: #059669;
        font-weight: 600;
        margin-top: 0.25rem;
    }

    /* ─── AI Summary Box ─── */
    .ai-summary {
        background: linear-gradient(135deg, rgba(2, 44, 66, 0.68) 0%, rgba(8, 58, 86, 0.58) 100%);
        border: 1px solid #3f6e97;
        border-radius: 14px;
        padding: 1.5rem;
        line-height: 1.7;
        color: #e1f2ff;
    }

    /* ─── Upload Area ─── */
    .upload-area {
        background: var(--surface-dark-soft);
        border: 2px dashed #48698f;
        border-radius: 14px;
        padding: 2rem;
        text-align: center;
        margin: 1rem 0;
    }

    /* ─── Stats Counter ─── */
    .stats-row {
        display: flex;
        justify-content: center;
        gap: 2rem;
        margin: 1rem 0;
    }
    .stat-item {
        text-align: center;
    }
    .stat-number {
        font-size: 1.4rem;
        font-weight: 700;
        color: #8fd3ff;
    }
    .stat-label {
        font-size: 0.75rem;
        color: #94a3b8;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }

    /* ─── Footer ─── */
    .footer {
        text-align: center;
        padding: 1.5rem;
        color: #94a3b8;
        font-size: 0.8rem;
        border-top: 1px solid #e2e8f0;
        margin-top: 2rem;
    }
    .footer a { color: #2c5364; text-decoration: none; }

    .model-info-card {
        background: var(--surface-dark-soft);
        border: 1px solid var(--border-dark);
        border-radius: 10px;
        padding: 0.8rem;
        font-size: 0.82rem;
        color: #d7e6fa;
    }

    /* ─── Streamlit Overrides ─── */
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #2c5364 0%, #203a43 100%);
        border: none;
        border-radius: 10px;
        padding: 0.7rem 2rem;
        font-weight: 600;
        font-size: 1rem;
        letter-spacing: 0.3px;
        transition: all 0.3s ease;
    }
    .stButton > button[kind="primary"]:hover {
        box-shadow: 0 4px 15px rgba(44, 83, 100, 0.4);
        transform: translateY(-1px);
    }

    div[data-testid="stExpander"] {
        border: 1px solid var(--border-dark);
        border-radius: 12px;
        margin-bottom: 0.75rem;
        background: rgba(15, 23, 42, 0.45);
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 0.5rem;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 0.5rem 1.2rem;
        font-weight: 500;
    }

    /* Hide default streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    </style>
    """,
    unsafe_allow_html=True,
)


# ──────────────────────────────────────────────
# Hero Banner
# ──────────────────────────────────────────────
st.markdown(
    """
    <div class="hero-banner">
        <h1>🛡️ InsureAI — Smart Insurance Analyzer</h1>
        <p>Get personalized coverage recommendations & detect risky clauses
        in your policy documents using AI</p>
    </div>
    """,
    unsafe_allow_html=True,
)


# ──────────────────────────────────────────────
# Sidebar
# ──────────────────────────────────────────────
with st.sidebar:
    st.markdown(
        """
        <div style="text-align:center; padding: 1rem 0;">
            <span style="font-size: 2.5rem;">🛡️</span>
            <h2 style="color: #2c5364; margin: 0.5rem 0 0 0;">InsureAI</h2>
            <p style="color: #94a3b8; font-size: 0.85rem;">v1.0 · Powered by Groq</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("---")

    st.markdown("##### 🔑 API Configuration")
    api_key = st.text_input(
        "Groq API Key",
        type="password",
        placeholder="gsk_...",
        help="Get your free key at https://console.groq.com/keys",
    )

    if api_key:
        st.success("✅ API key provided", icon="🔐")
    else:
        st.warning("⚠️ Add key for AI analysis", icon="🔑")

    st.markdown("---")

    st.markdown("##### 📊 Model Info")
    st.markdown(
        f"""
        <div class="model-info-card">
            <strong>Model:</strong> {LLM_MODEL}<br>
            <strong>Provider:</strong> Groq (LPU)<br>
            <strong>Speed:</strong> ~500 tokens/sec<br>
            <strong>Free Tier:</strong> 30 req/min
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("---")
    st.caption(
        "🔒 Your API key is used only during this session and is never stored."
    )


# ──────────────────────────────────────────────
# Section 1 — User Profile Input
# ──────────────────────────────────────────────
st.markdown(
    """
    <div class="section-header">
        <h2>📋 Step 1 — Your Profile</h2>
        <p>Tell us about yourself so we can calculate your risk and recommend
        the right coverage</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── Input form in a clean container ──
with st.container():
    col1, col2, col3 = st.columns(3, gap="large")

    with col1:
        st.markdown("##### 👤 Personal Details")
        age = st.number_input(
            "Age",
            min_value=18,
            max_value=100,
            value=35,
            step=1,
            help="Your current age in years",
        )
        gender = st.selectbox(
            "Gender",
            ["Male", "Female", "Other"],
            help="Used for actuarial risk calculation",
        )

    with col2:
        st.markdown("##### 💰 Financial Details")
        annual_income = st.number_input(
            "Annual Income (₹)",
            min_value=1_00_000,
            max_value=10_00_00_000,
            value=10_00_000,
            step=50_000,
            format="%d",
            help="Your total annual income before taxes",
        )
        dependents = st.number_input(
            "Number of Dependents",
            min_value=0,
            max_value=15,
            value=1,
            step=1,
            help="People financially dependent on you",
        )

    with col3:
        st.markdown("##### 🏥 Health Details")
        smoking = st.selectbox(
            "Do you smoke?",
            ["No", "Yes"],
            help="Smoking significantly impacts insurance risk",
        )
        diseases = st.multiselect(
            "Pre-existing Diseases",
            options=DISEASE_OPTIONS,
            default=["None"],
            help="Select all that apply",
        )

# Clean up disease selection
if "None" in diseases and len(diseases) > 1:
    diseases = [d for d in diseases if d != "None"]
disease_str = ", ".join(diseases) if diseases else "None"
is_smoker = smoking == "Yes"

st.markdown("<br>", unsafe_allow_html=True)

# ── Generate button ──
if st.button(
    "🚀  Generate Insurance Recommendation",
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

    # Store in session state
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
    # Clear old policy findings when re-generating profile
    if "policy_findings" in st.session_state:
        del st.session_state["policy_findings"]


# ──────────────────────────────────────────────
# Display Results
# ──────────────────────────────────────────────
if "risk_score" in st.session_state:

    risk_score = st.session_state["risk_score"]
    risk_category = st.session_state["risk_category"]
    cov = st.session_state["coverage"]
    allocation = st.session_state["allocation"]
    total_coverage = cov["recommended_coverage"]

    # ── Section Header ──
    st.markdown(
        """
        <div class="section-header">
            <h2>📊 Your Insurance Recommendation</h2>
            <p>Based on your profile, here's what we recommend</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── Top Metrics Row ──
    risk_color_class = {
        "Low": "value-green",
        "Medium": "value-amber",
        "High": "value-red",
    }
    risk_badge_class = {
        "Low": "risk-low",
        "Medium": "risk-medium",
        "High": "risk-high",
    }

    m1, m2, m3 = st.columns(3, gap="large")

    with m1:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="label">Risk Score</div>
                <div class="value value-blue">{risk_score} <span style="font-size:1rem;color:#94a3b8;">/ 10</span></div>
                <div class="sub">Based on {5 if is_smoker or disease_str != 'None' else 3} risk factors analyzed</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with m2:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="label">Risk Category</div>
                <div class="value">
                    <span class="risk-badge {risk_badge_class.get(risk_category, 'risk-medium')}">
                        {risk_category} Risk
                    </span>
                </div>
                <div class="sub">{cov['multiplier']}× income multiplier applied</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with m3:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="label">Recommended Coverage</div>
                <div class="value value-green">{format_inr_short(total_coverage)}</div>
                <div class="sub">{format_inr(total_coverage)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Allocation Section ──
    st.markdown(
        """
        <div class="section-header">
            <h2>🧩 Insurance Portfolio Allocation</h2>
            <p>How your coverage should be distributed across insurance types</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── Tabs for different views ──
    tab_chart, tab_breakdown = st.tabs(["📊 Visual Breakdown", "💰 Detailed Amounts"])

    with tab_chart:
        chart_col1, chart_col2 = st.columns([1, 1], gap="large")

        with chart_col1:
            # ── Donut Chart using Plotly ──
            colors = ["#0ea5e9", "#8b5cf6", "#f59e0b"]
            fig = go.Figure(
                data=[
                    go.Pie(
                        labels=list(allocation.keys()),
                        values=list(allocation.values()),
                        hole=0.55,
                        marker=dict(colors=colors, line=dict(color="#fff", width=3)),
                        textinfo="label+percent",
                        textfont=dict(size=13, family="Inter"),
                        hovertemplate=(
                            "<b>%{label}</b><br>"
                            "Allocation: %{percent}<br>"
                            f"Amount: {CURRENCY_SYMBOL}%{{value}}<br>"
                            "<extra></extra>"
                        ),
                    )
                ]
            )
            fig.update_layout(
                showlegend=False,
                margin=dict(t=20, b=20, l=20, r=20),
                height=350,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                annotations=[
                    dict(
                        text=f"<b>{format_inr_short(total_coverage)}</b><br><span style='font-size:11px;color:#94a3b8'>Total</span>",
                        x=0.5, y=0.5, font_size=18,
                        font_family="Inter",
                        font_color="#1e293b",
                        showarrow=False,
                    )
                ],
            )
            st.plotly_chart(fig, use_container_width=True)

        with chart_col2:
            # ── Horizontal Bar Chart ──
            alloc_items = list(allocation.items())
            bar_fig = go.Figure()
            bar_colors = ["#0ea5e9", "#8b5cf6", "#f59e0b"]
            for idx, (name, pct) in enumerate(alloc_items):
                amount = total_coverage * pct / 100
                bar_fig.add_trace(
                    go.Bar(
                        y=[name],
                        x=[pct],
                        orientation="h",
                        marker_color=bar_colors[idx],
                        text=f"  {pct}% · {format_inr_short(amount)}",
                        textposition="outside",
                        textfont=dict(size=13, family="Inter", color="#1e293b"),
                        hovertemplate=f"<b>{name}</b><br>{pct}% · {format_inr(amount)}<extra></extra>",
                    )
                )
            bar_fig.update_layout(
                showlegend=False,
                margin=dict(t=20, b=20, l=10, r=80),
                height=350,
                xaxis=dict(
                    range=[0, max(allocation.values()) + 20],
                    showgrid=False,
                    showticklabels=False,
                ),
                yaxis=dict(
                    autorange="reversed",
                    tickfont=dict(size=13, family="Inter"),
                ),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(bar_fig, use_container_width=True)

    with tab_breakdown:
        # ── Allocation Cards ──
        icons = {"Health Insurance": "🏥", "Term Life Insurance": "🛡️", "Critical Illness Insurance": "🫀"}
        alloc_colors = {"Health Insurance": "#0ea5e9", "Term Life Insurance": "#8b5cf6", "Critical Illness Insurance": "#f59e0b"}

        bc1, bc2, bc3 = st.columns(3, gap="large")
        for col, (name, pct) in zip([bc1, bc2, bc3], allocation.items()):
            amount = total_coverage * pct / 100
            icon = icons.get(name, "📋")
            with col:
                st.markdown(
                    f"""
                    <div class="alloc-card">
                        <div class="alloc-icon">{icon}</div>
                        <div class="alloc-name">{name}</div>
                        <div class="alloc-pct">{pct}%</div>
                        <div class="alloc-amount">{format_inr(amount)}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        st.markdown("<br>", unsafe_allow_html=True)

        # ── Summary Table ──
        table_data = []
        for name, pct in allocation.items():
            amount = total_coverage * pct / 100
            table_data.append(
                {
                    "Insurance Type": name,
                    "Allocation": f"{pct}%",
                    "Coverage Amount": format_inr(amount),
                }
            )
        st.dataframe(
            pd.DataFrame(table_data),
            use_container_width=True,
            hide_index=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Risk Score Gauge ──
    st.markdown(
        """
        <div class="section-header">
            <h2>📈 Risk Score Breakdown</h2>
            <p>Understanding how your risk score was calculated</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    gauge_col1, gauge_col2 = st.columns([1, 1], gap="large")

    with gauge_col1:
        # ── Gauge Chart ──
        gauge_fig = go.Figure(
            go.Indicator(
                mode="gauge+number",
                value=risk_score,
                number=dict(suffix="/10", font=dict(size=36, family="Inter")),
                gauge=dict(
                    axis=dict(range=[0, 10], tickwidth=2, tickcolor="#e2e8f0"),
                    bar=dict(color="#2c5364", thickness=0.3),
                    bgcolor="white",
                    borderwidth=0,
                    steps=[
                        dict(range=[0, 3], color="#d1fae5"),
                        dict(range=[3, 6], color="#fef3c7"),
                        dict(range=[6, 10], color="#fee2e2"),
                    ],
                    threshold=dict(
                        line=dict(color="#1e293b", width=3),
                        thickness=0.8,
                        value=risk_score,
                    ),
                ),
            )
        )
        gauge_fig.update_layout(
            height=280,
            margin=dict(t=40, b=20, l=40, r=40),
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter"),
        )
        st.plotly_chart(gauge_fig, use_container_width=True)

    with gauge_col2:
        # ── Risk Factors Summary ──
        st.markdown("##### Risk Factors Applied")

        factors = []
        if 30 <= age <= 45:
            factors.append(("🎂 Age 30–45", "+2", "Your age bracket carries moderate risk"))
        elif 46 <= age <= 60:
            factors.append(("🎂 Age 46–60", "+3", "Senior age bracket — higher health risk"))
        elif age > 60:
            factors.append(("🎂 Age 60+", "+4", "Elderly bracket — highest age-related risk"))

        if gender == "Male":
            factors.append(("👤 Male", "+1", "Actuarial data shows slightly higher risk"))

        if is_smoker:
            factors.append(("🚬 Smoker", "+2", "Smoking significantly increases health risks"))

        if disease_str.lower() != "none":
            factors.append(("🏥 Pre-existing conditions", "+3", f"Conditions: {disease_str}"))

        if dependents > 1:
            factors.append(("👨‍👩‍👧‍👦 Multiple dependents", "+1", f"{dependents} dependents need financial protection"))

        if not factors:
            factors.append(("✅ Clean profile", "+0", "No significant risk factors detected"))

        for emoji_label, pts, desc in factors:
            st.markdown(
                f"""
                <div style="display:flex; align-items:center; padding: 0.5rem 0; border-bottom: 1px solid #2b3f59;">
                    <div style="flex:1; font-weight:500; color:#dbeafe;">{emoji_label}</div>
                    <div style="background:rgba(30, 64, 175, 0.2); color:#bfdbfe; padding:0.2rem 0.6rem;
                         border:1px solid #2f5f8b; border-radius:6px; font-weight:700; font-size:0.85rem; margin-right:0.75rem;">{pts}</div>
                    <div style="flex:1.5; color:#9fb3cd; font-size:0.85rem;">{desc}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


# ──────────────────────────────────────────────
# Section 2 — Policy Document Analysis
# ──────────────────────────────────────────────
st.markdown("<br>", unsafe_allow_html=True)
st.markdown(
    """
    <div class="section-header">
        <h2>📄 Step 2 — Analyze Your Insurance Policy</h2>
        <p>Upload your policy document to detect risky clauses, loopholes,
        and hidden obligations using AI</p>
    </div>
    """,
    unsafe_allow_html=True,
)

uploaded_file = st.file_uploader(
    "Upload Policy Document",
    type=["pdf", "txt"],
    help="Supported formats: PDF, plain text (.txt)",
    label_visibility="collapsed",
)

if uploaded_file is not None:
    # Show file info
    file_size_kb = len(uploaded_file.getvalue()) / 1024
    st.markdown(
        f"""
        <div style="background:#f0fdf4; border:1px solid #bbf7d0; border-radius:10px;
             padding:0.8rem 1.2rem; display:flex; align-items:center; gap:1rem; margin: 0.5rem 0 1rem 0;">
            <span style="font-size:1.5rem;">📎</span>
            <div>
                <strong style="color:#166534;">{uploaded_file.name}</strong>
                <span style="color:#4ade80; margin-left:0.5rem; font-size:0.85rem;">
                    ({file_size_kb:.1f} KB)
                </span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button(
        "🔍  Analyze Insurance Policy",
        type="primary",
        use_container_width=True,
    ):
        # ── Extract & Parse ──
        with st.spinner("📖 Extracting text from document..."):
            raw_text = extract_text(uploaded_file.read(), uploaded_file.name)
            clauses = split_into_clauses(raw_text)

        # ── Show extraction stats ──
        st.markdown(
            f"""
            <div class="stats-row">
                <div class="stat-item">
                    <div class="stat-number">{len(clauses)}</div>
                    <div class="stat-label">Clauses Extracted</div>
                </div>
                <div class="stat-item">
                    <div class="stat-number">{len(raw_text):,}</div>
                    <div class="stat-label">Characters Parsed</div>
                </div>
                <div class="stat-item">
                    <div class="stat-number">{len(raw_text.split()):,}</div>
                    <div class="stat-label">Words Analyzed</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # ── Rule-Based Detection ──
        with st.spinner("⚙️ Running rule-based clause detection..."):
            rule_findings = detect_risky_clauses(clauses)

        # ── LLM Analysis ──
        llm_findings = []
        if api_key:
            with st.spinner(
                f"🤖 Running AI-powered deep analysis ({LLM_MODEL})..."
            ):
                llm_findings = analyze_clauses_with_llm(clauses, api_key)
        else:
            st.warning(
                "⚠️ Add your Groq API key in the sidebar to enable "
                "AI-powered deep analysis.",
                icon="🔑",
            )

        # ── Combine ──
        all_findings = rule_findings + llm_findings
        st.session_state["policy_findings"] = all_findings

        # ── Results Header ──
        st.markdown(
            """
            <div class="section-header">
                <h2>🔎 Policy Analysis Results</h2>
                <p>Risky clauses and loopholes detected in your policy document</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if not all_findings:
            st.markdown(
                """
                <div style="background:#f0fdf4; border:1px solid #bbf7d0;
                     border-radius:14px; padding:2rem; text-align:center; margin:1rem 0;">
                    <span style="font-size:3rem;">✅</span>
                    <h3 style="color:#166534; margin:0.5rem 0;">No Risky Clauses Detected</h3>
                    <p style="color:#4ade80;">This policy appears relatively clean — but always
                    read the fine print!</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            # ── Summary Counters ──
            high_count = sum(1 for f in all_findings if f.get("severity") == "High")
            med_count = sum(1 for f in all_findings if f.get("severity") == "Medium")
            low_count = sum(1 for f in all_findings if f.get("severity") == "Low")

            sc1, sc2, sc3, sc4 = st.columns(4, gap="medium")
            sc1.markdown(
                f"""<div class="metric-card">
                    <div class="label">Total Issues</div>
                    <div class="value value-blue">{len(all_findings)}</div>
                </div>""",
                unsafe_allow_html=True,
            )
            sc2.markdown(
                f"""<div class="metric-card">
                    <div class="label">🔴 High Severity</div>
                    <div class="value value-red">{high_count}</div>
                </div>""",
                unsafe_allow_html=True,
            )
            sc3.markdown(
                f"""<div class="metric-card">
                    <div class="label">🟡 Medium Severity</div>
                    <div class="value value-amber">{med_count}</div>
                </div>""",
                unsafe_allow_html=True,
            )
            sc4.markdown(
                f"""<div class="metric-card">
                    <div class="label">🟢 Low Severity</div>
                    <div class="value value-green">{low_count}</div>
                </div>""",
                unsafe_allow_html=True,
            )

            st.markdown("<br>", unsafe_allow_html=True)

            # ── Finding Cards ──
            for i, finding in enumerate(all_findings, 1):
                severity = finding.get("severity", "Medium")
                risk_type = finding.get("risk_type", "Unknown")
                clause_text = finding.get("clause_text", "N/A")[:500]
                explanation = finding.get("explanation", "No explanation available.")

                sev_class = severity.lower()
                sev_icon = {"High": "🔴", "Medium": "🟡", "Low": "🟢"}.get(severity, "⚪")

                # Build keywords HTML
                kw_html = ""
                if "matched_keywords" in finding:
                    kw_tags = "".join(
                        f'<span class="keyword-tag">{kw}</span>'
                        for kw in finding["matched_keywords"]
                    )
                    kw_html = f'<div style="margin-top:0.5rem;">🏷️ <strong>Keywords:</strong> {kw_tags}</div>'

                st.markdown(
                    f"""
                    <div class="finding-card finding-card-{sev_class}">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <div class="finding-title">
                                {sev_icon} Finding #{i} — {risk_type}
                            </div>
                            <span class="severity-tag sev-{sev_class}">{severity}</span>
                        </div>
                        <div class="finding-clause">{clause_text}</div>
                        {kw_html}
                        <div class="finding-explanation">
                            💡 <strong>Why this matters:</strong> {explanation}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        st.markdown("<br>", unsafe_allow_html=True)

        # ── AI Explanation Summary ──
        if api_key and "user_profile" in st.session_state:
            st.markdown(
                """
                <div class="section-header">
                    <h2>🤖 AI Explanation Summary</h2>
                    <p>A personalized, plain-English summary of your insurance analysis</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

            with st.spinner("🧠 Generating personalized AI explanation..."):
                explanation = generate_explanation(
                    user_profile=st.session_state["user_profile"],
                    risk_score=st.session_state.get("risk_score", 0),
                    risk_category=st.session_state.get("risk_category", "N/A"),
                    coverage=st.session_state.get("coverage", {}).get(
                        "recommended_coverage", 0
                    ),
                    allocation=st.session_state.get("allocation", {}),
                    policy_findings=all_findings,
                    api_key=api_key,
                )

            st.markdown(
                f'<div class="ai-summary">{explanation}</div>',
                unsafe_allow_html=True,
            )

        elif api_key and "user_profile" not in st.session_state:
            st.info(
                "💡 Complete Step 1 first to get a fully personalized AI explanation.",
                icon="ℹ️",
            )

# ──────────────────────────────────────────────
# Standalone AI Explanation (no document uploaded)
# ──────────────────────────────────────────────
if (
    "user_profile" in st.session_state
    and "policy_findings" not in st.session_state
    and api_key
):
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        """
        <div class="section-header">
            <h2>🤖 AI Explanation Summary</h2>
            <p>Get a plain-English explanation of your insurance recommendation</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button(
        "✨  Generate AI Explanation",
        type="primary",
        use_container_width=True,
    ):
        with st.spinner("🧠 Generating personalized AI explanation..."):
            explanation = generate_explanation(
                user_profile=st.session_state["user_profile"],
                risk_score=st.session_state["risk_score"],
                risk_category=st.session_state["risk_category"],
                coverage=st.session_state["coverage"]["recommended_coverage"],
                allocation=st.session_state["allocation"],
                policy_findings=[],
                api_key=api_key,
            )
        st.markdown(
            f'<div class="ai-summary">{explanation}</div>',
            unsafe_allow_html=True,
        )


# ──────────────────────────────────────────────
# Footer
# ──────────────────────────────────────────────
st.markdown(
    f"""
    <div class="footer">
        <strong>InsureAI</strong> · Built with
        <a href="https://streamlit.io" target="_blank">Streamlit</a> &
        <a href="https://groq.com" target="_blank">Groq</a>
        ({LLM_MODEL})<br>
        ⚠️ This tool provides general guidance only and does not constitute
        professional insurance, financial, or legal advice.
    </div>
    """,
    unsafe_allow_html=True,
)