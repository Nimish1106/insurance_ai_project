"""
risk_engine.py
--------------
Calculates a numerical risk score from user profile inputs and
maps it to a human-readable risk category (Low / Medium / High).
"""

from utils.config import RISK_SCORE_RULES, RISK_THRESHOLDS


def _age_points(age: int) -> int:
    """Return risk points based on age bracket."""
    for key in ("age_young", "age_mid", "age_senior", "age_elderly"):
        low, high = RISK_SCORE_RULES[key]["range"]
        if low <= age <= high:
            return RISK_SCORE_RULES[key]["points"]
    # Fallback for ages outside defined ranges
    return 0


def _smoking_points(is_smoker: bool) -> int:
    """Return risk points if user smokes."""
    return RISK_SCORE_RULES["smoking_yes"] if is_smoker else 0


def _disease_points(diseases: str) -> int:
    """
    Return risk points if user has pre-existing conditions.
    `diseases` is a comma-separated string or 'None'.
    """
    if not diseases or diseases.strip().lower() == "none":
        return 0
    return RISK_SCORE_RULES["pre_existing"]


def _dependents_points(dependents: int) -> int:
    """Return risk points based on number of dependents."""
    if dependents > RISK_SCORE_RULES["dependents_threshold"]:
        return RISK_SCORE_RULES["dependents_points"]
    return 0


def _gender_points(gender: str) -> int:
    """Simple actuarial adjustment based on gender."""
    if gender.lower() == "male":
        return RISK_SCORE_RULES["gender_male"]
    return RISK_SCORE_RULES["gender_female"]


def calculate_risk_score(
    age: int,
    gender: str,
    is_smoker: bool,
    diseases: str,
    dependents: int,
) -> int:
    """
    Aggregate all risk factors into a single numerical score.

    Parameters
    ----------
    age : int
    gender : str – "Male" or "Female"
    is_smoker : bool
    diseases : str – comma-separated disease names or "None"
    dependents : int – number of dependents

    Returns
    -------
    int – total risk score
    """
    score = 0
    score += _age_points(age)
    score += _gender_points(gender)
    score += _smoking_points(is_smoker)
    score += _disease_points(diseases)
    score += _dependents_points(dependents)
    return score


def classify_risk(score: int) -> str:
    """
    Map a numeric risk score to a category string.

    Returns
    -------
    str – "Low", "Medium", or "High"
    """
    if score <= RISK_THRESHOLDS["low_max"]:
        return "Low"
    elif score <= RISK_THRESHOLDS["medium_max"]:
        return "Medium"
    else:
        return "High"


def get_risk_profile(
    age: int,
    gender: str,
    is_smoker: bool,
    diseases: str,
    dependents: int,
) -> dict:
    """
    Convenience wrapper returning both score and category.

    Returns
    -------
    dict – {"risk_score": int, "risk_category": str}
    """
    score = calculate_risk_score(age, gender, is_smoker, diseases, dependents)
    category = classify_risk(score)
    return {"risk_score": score, "risk_category": category}