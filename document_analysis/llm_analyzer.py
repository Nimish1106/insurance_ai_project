"""
llm_analyzer.py
---------------
Uses the Groq API (with Llama/Mixtral models) to perform deep
semantic analysis of insurance policy clauses and to generate
human-readable explanations of insurance recommendations.

Groq provides ultra-fast inference for open-source LLMs.
"""

import json
from groq import Groq, APIError, APIConnectionError, RateLimitError

from utils.config import (
    LLM_MODEL,
    LLM_MAX_TOKENS,
    LLM_TEMPERATURE,
    GROQ_REQUEST_TIMEOUT,
)
from utils.prompts import CLAUSE_ANALYSIS_PROMPT, EXPLANATION_PROMPT


def _get_client(api_key: str) -> Groq:
    """Instantiate a Groq client with the provided API key."""
    return Groq(
        api_key=api_key,
        timeout=GROQ_REQUEST_TIMEOUT,
    )


# ──────────────────────────────────────────────
# Clause / Loophole Analysis via LLM
# ──────────────────────────────────────────────

def analyze_clauses_with_llm(
    clauses: list[str],
    api_key: str,
) -> list[dict]:
    """
    Send extracted clauses to Groq-hosted LLM for deep loophole analysis.

    Parameters
    ----------
    clauses : list[str] – policy clauses / paragraphs
    api_key : str       – Groq API key

    Returns
    -------
    list[dict] – each dict has keys:
        clause_text, risk_type, severity, explanation
    """
    if not clauses:
        return []

    # Combine clauses into a single numbered text block
    numbered = "\n\n".join(
        f"[Clause {i+1}]\n{c}" for i, c in enumerate(clauses)
    )

    prompt = CLAUSE_ANALYSIS_PROMPT.format(clauses_text=numbered)

    try:
        client = _get_client(api_key)

        # ── Groq chat completion call ──
        chat_completion = client.chat.completions.create(
            model=LLM_MODEL,
            max_tokens=LLM_MAX_TOKENS,
            temperature=LLM_TEMPERATURE,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an expert insurance policy analyst. "
                        "Always respond with valid JSON only."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
        )

        # ── Extract text response ──
        raw_text = chat_completion.choices[0].message.content.strip()

        # Parse JSON array from response
        findings = _parse_llm_json(raw_text)
        return findings

    except RateLimitError as e:
        return [
            {
                "clause_text": "Rate Limit Error",
                "risk_type": "Error",
                "severity": "N/A",
                "explanation": (
                    f"Groq API rate limit reached. Please wait a moment "
                    f"and try again. Details: {str(e)}"
                ),
            }
        ]
    except APIConnectionError as e:
        return [
            {
                "clause_text": "Connection Error",
                "risk_type": "Error",
                "severity": "N/A",
                "explanation": (
                    f"Could not connect to Groq API. Check your internet "
                    f"connection. Details: {str(e)}"
                ),
            }
        ]
    except APIError as e:
        return [
            {
                "clause_text": "Groq API Error",
                "risk_type": "Error",
                "severity": "N/A",
                "explanation": (
                    f"Groq API returned an error: {str(e)}. "
                    f"Verify your API key and try again."
                ),
            }
        ]
    except Exception as e:
        return [
            {
                "clause_text": "Processing Error",
                "risk_type": "Error",
                "severity": "N/A",
                "explanation": (
                    f"Unexpected error during LLM analysis: {str(e)}"
                ),
            }
        ]


def _parse_llm_json(raw: str) -> list[dict]:
    """
    Robustly parse a JSON array from the LLM's response.

    Handles cases where the model wraps JSON in:
    - Markdown code fences (```json ... ```)
    - Extra text before/after the array
    - Slight formatting inconsistencies
    """
    # Strip markdown code fences if present
    if "```" in raw:
        parts = raw.split("```")
        for part in parts:
            part = part.strip()
            if part.startswith("json"):
                part = part[4:].strip()
            if part.startswith("["):
                raw = part
                break

    # Attempt 1: Direct parse
    try:
        result = json.loads(raw)
        if isinstance(result, list):
            return result
        return []
    except json.JSONDecodeError:
        pass

    # Attempt 2: Find JSON array boundaries in text
    start = raw.find("[")
    end = raw.rfind("]")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(raw[start : end + 1])
        except json.JSONDecodeError:
            pass

    # Attempt 3: Try to find individual JSON objects
    # (some models return objects line by line)
    results = []
    for line in raw.split("\n"):
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            try:
                obj = json.loads(line)
                results.append(obj)
            except json.JSONDecodeError:
                continue
    if results:
        return results

    # All parsing attempts failed
    return []


# ──────────────────────────────────────────────
# AI Explanation Engine
# ──────────────────────────────────────────────

def generate_explanation(
    user_profile: dict,
    risk_score: int,
    risk_category: str,
    coverage: float,
    allocation: dict,
    policy_findings: list[dict],
    api_key: str,
) -> str:
    """
    Ask the Groq-hosted LLM to produce a friendly, human-readable
    explanation of the insurance recommendation and any policy findings.

    Parameters
    ----------
    user_profile    : dict with keys age, gender, income, smoking, diseases, dependents
    risk_score      : int
    risk_category   : str
    coverage        : float
    allocation      : dict  – percentage allocations
    policy_findings : list[dict] – risky clause findings (may be empty)
    api_key         : str

    Returns
    -------
    str – multi-paragraph explanation text
    """
    # Format policy findings for the prompt
    if policy_findings:
        findings_text = "\n".join(
            f"- [{f.get('severity', 'N/A')}] {f.get('risk_type', 'Unknown')}: "
            f"{f.get('explanation', 'No details.')}"
            for f in policy_findings
        )
    else:
        findings_text = "No policy document was analyzed."

    prompt = EXPLANATION_PROMPT.format(
        age=user_profile["age"],
        gender=user_profile["gender"],
        income=user_profile["income"],
        smoking="Yes" if user_profile["smoking"] else "No",
        diseases=user_profile["diseases"],
        dependents=user_profile["dependents"],
        risk_score=risk_score,
        risk_category=risk_category,
        coverage=coverage,
        alloc_health=allocation.get("Health Insurance", 0),
        alloc_term=allocation.get("Term Life Insurance", 0),
        alloc_critical=allocation.get("Critical Illness Insurance", 0),
        policy_findings=findings_text,
    )

    try:
        client = _get_client(api_key)

        chat_completion = client.chat.completions.create(
            model=LLM_MODEL,
            max_tokens=LLM_MAX_TOKENS,
            temperature=0.5,  # slightly higher for natural-sounding text
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a friendly and knowledgeable insurance "
                        "advisor. Write clear, helpful explanations in "
                        "plain English."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
        )

        return chat_completion.choices[0].message.content.strip()

    except RateLimitError:
        return (
            "⚠️ Groq API rate limit reached. Please wait a moment and "
            "try again. Groq's free tier allows 30 requests/minute."
        )
    except Exception as e:
        return (
            f"⚠️ Could not generate AI explanation: {str(e)}\n\n"
            "Please verify your Groq API key and try again."
        )