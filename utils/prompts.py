"""
prompts.py
----------
All LLM prompt templates used across the application.
Keeping prompts in one place makes them easy to tune and version.
"""

# ──────────────────────────────────────────────
# Prompt: Analyze insurance clauses for loopholes
# ──────────────────────────────────────────────
CLAUSE_ANALYSIS_PROMPT = """
You are an expert insurance policy analyst and consumer rights advisor.

Analyze the following insurance policy clauses extracted from a real document.
For EACH clause that contains a potential risk, loophole, or disadvantage for
the policyholder, return a structured analysis.

Focus on detecting:
1. **Exclusion clauses** – situations or conditions the policy will NOT cover.
2. **Long waiting periods** – delays before coverage becomes active.
3. **Hidden financial obligations** – co-payments, sub-limits, deductibles the
   customer might overlook.
4. **Ambiguous wording** – vague language that could be interpreted against the
   policyholder.
5. **Risky conditions** – clauses that could lead to claim denial.

For each risky clause found, return a JSON object with these fields:
- "clause_text": the exact text (or a short excerpt) of the risky clause
- "risk_type": one of ["Exclusion", "Waiting Period", "Financial Obligation",
  "Ambiguous Wording", "Risky Condition", "Other"]
- "severity": one of ["Low", "Medium", "High"]
- "explanation": a plain-English explanation of why this is risky for the
  policyholder and what they should watch out for.

Return your answer as a JSON array of objects.  If NO risky clauses are found,
return an empty array: []

Do NOT include any text outside the JSON array.

--- POLICY CLAUSES START ---
{clauses_text}
--- POLICY CLAUSES END ---
"""

# ──────────────────────────────────────────────
# Prompt: Generate human-readable AI explanation
# ──────────────────────────────────────────────
EXPLANATION_PROMPT = """
You are a friendly and knowledgeable insurance advisor specializing in the
Indian insurance market.

Given the following information about a user and their insurance analysis
results, write a clear, human-readable summary (3-5 paragraphs) that explains:

1. Why this coverage amount was recommended based on their financial profile.
2. What their risk score means in practical terms.
3. Why the suggested allocation across Health, Term Life, and Critical Illness
   insurance makes sense for them.
4. If policy analysis results are provided, explain which clauses are most
   concerning and what the user should negotiate or clarify with their insurer.

Keep the tone professional but approachable. Avoid jargon where possible.
Use Indian Rupees (₹) for all monetary values. Format large numbers in
Indian style (e.g., ₹10,00,000 for ten lakh).

--- USER PROFILE ---
Age: {age}
Gender: {gender}
Annual Income: ₹{income:,.0f}
Smoking: {smoking}
Pre-existing Diseases: {diseases}
Number of Dependents: {dependents}

Risk Score: {risk_score}
Risk Category: {risk_category}
Recommended Coverage: ₹{coverage:,.0f}

Allocation:
  Health Insurance: {alloc_health}%
  Term Life Insurance: {alloc_term}%
  Critical Illness Insurance: {alloc_critical}%

--- POLICY ANALYSIS RESULTS (may be empty) ---
{policy_findings}
"""