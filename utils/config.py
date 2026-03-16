"""
config.py
---------
Central configuration file for thresholds, constants, keywords,
and default values used across every module in the project.
"""

# ──────────────────────────────────────────────
# Risk Score Thresholds
# ──────────────────────────────────────────────
RISK_THRESHOLDS = {
    "low_max": 3,       # score 0-3  → Low risk
    "medium_max": 6,    # score 4-6  → Medium risk
                        # score 7+   → High risk
}

# ──────────────────────────────────────────────
# Risk Scoring Rules (additive point system)
# ──────────────────────────────────────────────
RISK_SCORE_RULES = {
    # Age brackets  → points
    "age_young":       {"range": (0, 29),   "points": 0},
    "age_mid":         {"range": (30, 45),  "points": 2},
    "age_senior":      {"range": (46, 60),  "points": 3},
    "age_elderly":     {"range": (61, 120), "points": 4},

    # Smoking
    "smoking_yes":     2,

    # Pre-existing diseases
    "pre_existing":    3,

    # Dependents
    "dependents_threshold": 1,   # if dependents > this value → add points
    "dependents_points":    1,

    # Gender-based actuarial adjustment (simplified)
    "gender_male":     1,
    "gender_female":   0,
}

# ──────────────────────────────────────────────
# Coverage Multipliers per Risk Category
# ──────────────────────────────────────────────
COVERAGE_MULTIPLIERS = {
    "Low":    10,
    "Medium": 12,
    "High":   15,
}

# ──────────────────────────────────────────────
# Insurance Portfolio Allocation Defaults (%)
# ──────────────────────────────────────────────
DEFAULT_ALLOCATION = {
    "Health Insurance":           40,
    "Term Life Insurance":        40,
    "Critical Illness Insurance": 20,
}

# ──────────────────────────────────────────────
# Keywords for Rule-Based Loophole Detection
# ──────────────────────────────────────────────
RISKY_KEYWORDS = [
    "waiting period",
    "pre-existing",
    "pre existing",
    "co-payment",
    "copayment",
    "co payment",
    "exclusions",
    "excluded",
    "claim rejection",
    "void",
    "hospitalization requirement",
    "not covered",
    "deductible",
    "sub-limit",
    "sublimit",
    "non-payable",
    "force majeure",
    "act of god",
    "suicide clause",
    "lapse",
    "forfeiture",
    "contestability",
    "material misrepresentation",
]

# ──────────────────────────────────────────────
# Severity Mapping for Keyword Hits
# ──────────────────────────────────────────────
KEYWORD_SEVERITY = {
    "waiting period":              "Medium",
    "pre-existing":                "High",
    "pre existing":                "High",
    "co-payment":                  "Medium",
    "copayment":                   "Medium",
    "co payment":                  "Medium",
    "exclusions":                  "High",
    "excluded":                    "High",
    "claim rejection":             "High",
    "void":                        "High",
    "hospitalization requirement": "Medium",
    "not covered":                 "High",
    "deductible":                  "Medium",
    "sub-limit":                   "Medium",
    "sublimit":                    "Medium",
    "non-payable":                 "High",
    "force majeure":               "Low",
    "act of god":                  "Low",
    "suicide clause":              "Medium",
    "lapse":                       "Medium",
    "forfeiture":                  "High",
    "contestability":              "Medium",
    "material misrepresentation":  "High",
}

# ──────────────────────────────────────────────
# LLM Configuration (Groq)
# ──────────────────────────────────────────────
# Available Groq models (pick one):
#   "llama-3.3-70b-versatile"     → best quality, 128k context
#   "llama-3.1-70b-versatile"     → great quality, 128k context
#   "llama-3.1-8b-instant"        → fastest, good for simple tasks
#   "mixtral-8x7b-32768"          → strong reasoning, 32k context
#   "gemma2-9b-it"                → Google's model, 8k context

LLM_MODEL = "llama-3.3-70b-versatile"
LLM_MAX_TOKENS = 4096
LLM_TEMPERATURE = 0.3          # low temp for analytical tasks

# Groq-specific settings
GROQ_API_BASE = "https://api.groq.com/openai/v1"  # for reference only
GROQ_REQUEST_TIMEOUT = 60      # seconds

# ──────────────────────────────────────────────
# Pre-existing Disease Options (for UI dropdown)
# ──────────────────────────────────────────────
DISEASE_OPTIONS = [
    "None",
    "Diabetes",
    "Hypertension",
    "Heart Disease",
    "Asthma / COPD",
    "Cancer (history)",
    "Kidney Disease",
    "Thyroid Disorder",
    "Other Chronic Condition",
]