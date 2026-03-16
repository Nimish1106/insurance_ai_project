"""
clause_detector.py
------------------
Rule-based detection of risky clauses inside insurance policy text.
Scans each clause for predefined keywords and flags matches with
severity levels.
"""

from utils.config import RISKY_KEYWORDS, KEYWORD_SEVERITY


def detect_risky_clauses(clauses: list[str]) -> list[dict]:
    """
    Scan a list of clause strings for risky keywords.

    For every clause that contains one or more keywords the function
    records:
        - clause_text   : the full clause
        - matched_keywords : list of keywords found
        - risk_type     : "Keyword Match"
        - severity      : highest severity among matched keywords
        - explanation   : auto-generated warning message

    Parameters
    ----------
    clauses : list[str]

    Returns
    -------
    list[dict] – one dict per flagged clause
    """
    severity_order = {"Low": 0, "Medium": 1, "High": 2}
    results = []

    for clause in clauses:
        clause_lower = clause.lower()
        matched = []

        for keyword in RISKY_KEYWORDS:
            if keyword in clause_lower:
                matched.append(keyword)

        if matched:
            # Determine highest severity among all matched keywords
            max_severity = max(
                matched,
                key=lambda kw: severity_order.get(
                    KEYWORD_SEVERITY.get(kw, "Low"), 0
                ),
            )
            severity = KEYWORD_SEVERITY.get(max_severity, "Medium")

            explanation = _build_explanation(matched)

            results.append(
                {
                    "clause_text": clause[:500],  # truncate very long clauses
                    "matched_keywords": matched,
                    "risk_type": "Keyword Match",
                    "severity": severity,
                    "explanation": explanation,
                }
            )

    return results


def _build_explanation(keywords: list[str]) -> str:
    """
    Build a human-readable explanation string for matched keywords.
    """
    kw_str = ", ".join(f'"{kw}"' for kw in keywords)
    return (
        f"This clause contains the following potentially risky terms: "
        f"{kw_str}. Review carefully to understand limitations, "
        f"exclusions, or hidden obligations that may affect your claim."
    )