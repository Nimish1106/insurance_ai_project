"""
coverage_engine.py
------------------
Determines the optimal insurance coverage amount based on
the user's annual income and their calculated risk category.
"""

from utils.config import COVERAGE_MULTIPLIERS


def calculate_coverage(annual_income: float, risk_category: str) -> float:
    """
    Calculate the recommended insurance coverage amount.

    Formula
    -------
    coverage = multiplier × annual_income

    Where multiplier depends on risk category:
        Low    → 10×
        Medium → 12×
        High   → 15×

    Parameters
    ----------
    annual_income : float – user's annual income in dollars
    risk_category : str   – "Low", "Medium", or "High"

    Returns
    -------
    float – recommended coverage amount
    """
    multiplier = COVERAGE_MULTIPLIERS.get(risk_category, 10)
    coverage = multiplier * annual_income
    return coverage


def get_coverage_recommendation(annual_income: float, risk_category: str) -> dict:
    """
    Return a dictionary with coverage details.

    Returns
    -------
    dict – {
        "annual_income": float,
        "risk_category": str,
        "multiplier": int,
        "recommended_coverage": float
    }
    """
    multiplier = COVERAGE_MULTIPLIERS.get(risk_category, 10)
    coverage = calculate_coverage(annual_income, risk_category)
    return {
        "annual_income": annual_income,
        "risk_category": risk_category,
        "multiplier": multiplier,
        "recommended_coverage": coverage,
    }