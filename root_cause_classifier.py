import os
import pandas as pd

# 1. Standardized CARC -> Root Cause Category Mapping
REASON_CODE_MAP = {
    # Coding errors
    "CO-4": "Coding",
    "CO-11": "Coding",
    "CO-97": "Coding",
    # Documentation & medical necessity
    "CO-16": "Documentation",
    "CO-50": "Documentation",
    "CO-252": "Documentation",
    # Eligibility & coverage
    "CO-27": "Eligibility",
    "CO-31": "Eligibility",
    # Prior authorization
    "CO-197": "Authorization",
    "CO-15": "Authorization",
    # Duplicate claims
    "CO-18": "Duplicate",
    # Timely filing deadlines
    "CO-29": "Filing Deadline",
}

# Keyword fallback rules when a code is unmapped or generic
EXPLANATION_KEYWORDS = {
    "Coding": ["modifier", "cpt", "icd", "diagnosis", "bundled", "procedure code"],
    "Documentation": ["medical necessity", "documentation", "lacks information", "attachment", "records"],
    "Eligibility": ["coverage terminated", "eligibility", "not covered under plan", "subscriber"],
    "Authorization": ["authorization", "precertification", "referral"],
    "Duplicate": ["duplicate", "exact duplicate", "previously paid"],
    "Filing Deadline": ["time limit", "timely filing", "filing deadline", "expired"],
}

# Operational preventability mapping by root cause category
PREVENTABILITY_RULES = {
    "Coding": "Preventable",
    "Documentation": "Preventable",
    "Eligibility": "Preventable",
    "Authorization": "Preventable",
    "Duplicate": "Preventable",
    "Filing Deadline": "Preventable",
    "Unresolved": "Non-Preventable",
}


def classify_denial(reason_code: str, explanation: str = "") -> str:
    """Classify a denial into a standardized root cause category."""
    clean_code = str(reason_code).strip().upper() if pd.notna(reason_code) else ""
    if clean_code in REASON_CODE_MAP:
        return REASON_CODE_MAP[clean_code]

    # Secondary check against explanation text before defaulting to Unresolved
    clean_desc = str(explanation).strip().lower() if pd.notna(explanation) else ""
    for category, keywords in EXPLANATION_KEYWORDS.items():
        if any(kw in clean_desc for kw in keywords):
            return category

    return "Unresolved"


def tag_preventability(category: str, explanation: str = "") -> str:
    """Evaluate whether a categorized denial is Preventable or Non-Preventable."""
    clean_cat = str(category).strip()
    clean_desc = str(explanation).strip().lower() if pd.notna(explanation) else ""

    # Policy exclusions / non-covered benefit caps are typically payer-driven
    if "policy exclusion" in clean_desc or "benefit maximum" in clean_desc:
        return "Non-Preventable"

    return PREVENTABILITY_RULES.get(clean_cat, "Non-Preventable")


def classify_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Apply root cause classification and preventability tagging to a DataFrame."""
    result_df = df.copy()
    result_df["root_cause_category"] = result_df.apply(
        lambda row: classify_denial(
            row.get("denial_code", ""),
            row.get("denial_description", "")
        ),
        axis=1,
    )
    result_df["preventability_status"] = result_df.apply(
        lambda row: tag_preventability(
            row["root_cause_category"],
            row.get("denial_description", "")
        ),
        axis=1,
    )
    return result_df


if __name__ == "__main__":
    # Load existing consolidated denials from Step 2 and append extra test edge cases
    consolidated_path = os.path.join("data", "consolidated_denials.csv")
    if os.path.exists(consolidated_path):
        base_df = pd.read_csv(consolidated_path)
    else:
        base_df = pd.DataFrame(columns=["claim_id", "denial_code", "denial_description"])

    edge_cases_df = pd.DataFrame([
        {
            "claim_id": "CLM-1006",
            "encounter_id": "ENC-506",
            "original_cpt_code": 99215,
            "charge_amount": 520.00,
            "denial_code": "CO-197",
            "denial_description": "Precertification/authorization absent",
        },
        {
            "claim_id": "CLM-1007",
            "encounter_id": "ENC-507",
            "original_cpt_code": 71046,
            "charge_amount": 210.00,
            "denial_code": "CO-18",
            "denial_description": "Exact duplicate claim/service",
        },
        {
            "claim_id": "CLM-1008",
            "encounter_id": "ENC-508",
            "original_cpt_code": 99284,
            "charge_amount": 950.00,
            "denial_code": "CO-29",
            "denial_description": "The time limit for filing has expired",
        },
        {
            "claim_id": "CLM-1009",
            "encounter_id": "ENC-509",
            "original_cpt_code": 90837,
            "charge_amount": 300.00,
            "denial_code": "PR-96",
            "denial_description": "Non-covered charge due to patient policy exclusion",
        },
    ])

    test_df = pd.concat([base_df, edge_cases_df], ignore_index=True)
    classified_df = classify_dataframe(test_df)

    # Save enriched dataset for downstream scoring & dashboard steps
    enriched_path = os.path.join("data", "classified_denials.csv")
    classified_df.to_csv(enriched_path, index=False)

    display_cols = [
        "claim_id",
        "denial_code",
        "root_cause_category",
        "preventability_status",
        "denial_description",
    ]
    print("Root Cause Classification & Preventability Tagging Complete:\n")
    print(classified_df[display_cols].to_string(index=False))
    print(f"\nSaved classified dataset to: {enriched_path}")