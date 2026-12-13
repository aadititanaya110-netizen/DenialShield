import os
from datetime import datetime
import pandas as pd
import numpy as np

# Fixed analysis date for deterministic deadline calculations
ANALYSIS_DATE = pd.Timestamp("2026-12-15")

# Route assignment by root cause category
TEAM_ROUTE_MAP = {
    "Coding": "Coding",
    "Duplicate": "Billing",
    "Eligibility": "Billing",
    "Filing Deadline": "Billing",
    "Documentation": "Appeals",
    "Authorization": "Appeals",
    "Unresolved": "Appeals",
}


def calculate_days_remaining(deadline_series: pd.Series, analysis_date: pd.Timestamp = ANALYSIS_DATE) -> pd.Series:
    """Subtract fixed analysis date from each claim's filing/appeal deadline date."""
    deadlines = pd.to_datetime(deadline_series, errors="coerce")
    return (deadlines - analysis_date).dt.days


def score_urgency(days_remaining: float) -> tuple[float, str]:
    """Assign urgency weight (0-100) and flag based on days remaining."""
    if pd.isna(days_remaining):
        return 50.0, "Missing Deadline - Manual Audit"
    if days_remaining < 0:
        return 100.0, "Past Due / Escalate"
    if days_remaining <= 15:
        return 95.0, "Critical (<15 Days)"
    if days_remaining <= 30:
        return 75.0, "High (16-30 Days)"
    if days_remaining <= 60:
        return 50.0, "Moderate (31-60 Days)"
    return 25.0, "Standard (>60 Days)"


def score_financial_value(amount: float) -> tuple[float, str]:
    """Assign financial value weight (0-100) while flagging unknown amounts separately."""
    if pd.isna(amount):
        return 55.0, "Unknown Amount - Flagged for Valuation"
    if amount >= 1000:
        return 100.0, "High Value (>=$1,000)"
    if amount >= 500:
        return 75.0, "Medium-High ($500-$999)"
    if amount >= 250:
        return 50.0, "Moderate ($250-$499)"
    return 25.0, "Low (<$250)"


def score_evidence_readiness(status: str) -> float:
    """Score evidence readiness (0-100) to prioritize verified, ready-to-submit claims."""
    clean_status = str(status).strip().lower() if pd.notna(status) else ""
    readiness_map = {
        "verified": 100.0,
        "ready": 100.0,
        "partial": 60.0,
        "pending": 30.0,
        "missing": 10.0,
    }
    return readiness_map.get(clean_status, 30.0)


def build_priority_queues(df: pd.DataFrame, analysis_date: pd.Timestamp = ANALYSIS_DATE) -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    """Compute priority scores, sort descending, and split into team work queues."""
    scored_df = df.copy()

    # 1. Calculate days remaining
    scored_df["days_remaining"] = calculate_days_remaining(scored_df["deadline_date"], analysis_date)

    # 2. Urgency score & flag
    urgency_results = scored_df["days_remaining"].apply(score_urgency)
    scored_df["urgency_score"] = [res[0] for res in urgency_results]
    scored_df["urgency_flag"] = [res[1] for res in urgency_results]

    # 3. Financial value basis & score (unknowns flagged separately)
    value_results = scored_df["charge_amount"].apply(score_financial_value)
    scored_df["financial_value_score"] = [res[0] for res in value_results]
    scored_df["financial_value_basis"] = [res[1] for res in value_results]

    # 4. Evidence readiness score
    scored_df["evidence_readiness_score"] = scored_df["evidence_status"].apply(score_evidence_readiness)

    # 5. Combined weighted priority score: 45% Financial Value + 35% Urgency + 20% Evidence Readiness
    scored_df["final_priority_score"] = (
        0.45 * scored_df["financial_value_score"]
        + 0.35 * scored_df["urgency_score"]
        + 0.20 * scored_df["evidence_readiness_score"]
    ).round(2)

    # 6. Assign team route
    scored_df["assigned_team"] = (
        scored_df["root_cause_category"]
        .map(TEAM_ROUTE_MAP)
        .fillna("Appeals")
    )

    # 7. Sort descending by final priority score (tie-break by fewest days remaining)
    scored_df = scored_df.sort_values(
        by=["final_priority_score", "days_remaining"],
        ascending=[False, True],
        na_position="last",
    ).reset_index(drop=True)

    # 8. Split into Coding, Billing, and Appeals work queues
    queues = {
        team: scored_df[scored_df["assigned_team"] == team].reset_index(drop=True)
        for team in ["Coding", "Billing", "Appeals"]
    }

    return scored_df, queues


if __name__ == "__main__":
    # Load classified dataset from Step 3 or build base records
    classified_path = os.path.join("data", "classified_denials.csv")
    if os.path.exists(classified_path):
        base_df = pd.read_csv(classified_path)
    else:
        base_df = pd.DataFrame([
            {"claim_id": "CLM-1001", "encounter_id": "ENC-501", "original_cpt_code": 99214, "charge_amount": 450.00, "denial_code": "CO-16", "root_cause_category": "Documentation"},
            {"claim_id": "CLM-1002", "encounter_id": "ENC-502", "original_cpt_code": 27447, "charge_amount": 1250.00, "denial_code": "CO-27", "root_cause_category": "Eligibility"},
            {"claim_id": "CLM-1003", "encounter_id": "ENC-503", "original_cpt_code": 93000, "charge_amount": 320.00, "denial_code": "CO-97", "root_cause_category": "Coding"},
            {"claim_id": "CLM-1004", "encounter_id": "ENC-504", "original_cpt_code": 45378, "charge_amount": 890.00, "denial_code": "CO-50", "root_cause_category": "Documentation"},
        ])

    # Attach deadline dates and evidence readiness to existing Step 3 records
    enrichment_lookup = {
        "CLM-1001": ("2027-01-10", "Verified"),
        "CLM-1002": ("2026-12-22", "Verified"),
        "CLM-1003": ("2027-01-25", "Partial"),
        "CLM-1004": ("2026-12-28", "Verified"),
        "CLM-1006": ("2026-12-20", "Pending"),
        "CLM-1007": ("2027-02-05", "Verified"),
        "CLM-1008": ("2026-12-16", "Missing"),
        "CLM-1009": ("2027-03-01", "Missing"),
    }

    base_df["deadline_date"] = base_df["claim_id"].map(lambda c: enrichment_lookup.get(c, ("2027-01-15", "Pending"))[0])
    base_df["evidence_status"] = base_df["claim_id"].map(lambda c: enrichment_lookup.get(c, ("2027-01-15", "Pending"))[1])

    # Five contrasting edge-case test claims (Requirement 11)
    five_test_cases = pd.DataFrame([
        {
            "claim_id": "TEST-01-TOP",
            "encounter_id": "ENC-901",
            "original_cpt_code": 27447,
            "charge_amount": 2400.00,
            "denial_code": "CO-50",
            "root_cause_category": "Documentation",
            "deadline_date": "2026-12-20",  # 5 days remaining (Urgent + High Value + Verified)
            "evidence_status": "Verified",
        },
        {
            "claim_id": "TEST-02-NO-DATE",
            "encounter_id": "ENC-902",
            "original_cpt_code": 99215,
            "charge_amount": 1100.00,
            "denial_code": "CO-11",
            "root_cause_category": "Coding",
            "deadline_date": None,          # Edge case: Missing deadline
            "evidence_status": "Verified",
        },
        {
            "claim_id": "TEST-03-NO-AMT",
            "encounter_id": "ENC-903",
            "original_cpt_code": 45378,
            "charge_amount": np.nan,        # Edge case: Unknown financial amount
            "denial_code": "CO-197",
            "root_cause_category": "Authorization",
            "deadline_date": "2026-12-24",  # 9 days remaining
            "evidence_status": "Partial",
        },
        {
            "claim_id": "TEST-04-LOW-URG",
            "encounter_id": "ENC-904",
            "original_cpt_code": 99213,
            "charge_amount": 150.00,
            "denial_code": "CO-16",
            "root_cause_category": "Documentation",
            "deadline_date": "2026-12-18",  # 3 days remaining, but low dollar & missing evidence
            "evidence_status": "Missing",
        },
        {
            "claim_id": "TEST-05-HIGH-DEF",
            "encounter_id": "ENC-905",
            "original_cpt_code": 33533,
            "charge_amount": 3500.00,
            "denial_code": "CO-4",
            "root_cause_category": "Coding",
            "deadline_date": "2027-03-15",  # 90 days remaining (High dollar, low urgency)
            "evidence_status": "Pending",
        },
    ])

    combined_df = pd.concat([base_df, five_test_cases], ignore_index=True)
    master_queue, team_queues = build_priority_queues(combined_df)

    # Export master queue and individual team work queues
    os.makedirs("output", exist_ok=True)
    master_path = os.path.join("output", "master_priority_queue.csv")
    master_queue.to_csv(master_path, index=False)

    display_cols = [
        "claim_id",
        "assigned_team",
        "charge_amount",
        "days_remaining",
        "financial_value_basis",
        "evidence_readiness_score",
        "final_priority_score",
    ]

    print(f"=== MASTER PRIORITY QUEUE (Analysis Date: {ANALYSIS_DATE.date()}) ===\n")
    print(master_queue[display_cols].to_string(index=False))

    for team_name, q_df in team_queues.items():
        team_path = os.path.join("output", f"{team_name.lower()}_work_queue.csv")
        q_df.to_csv(team_path, index=False)
        print(f"\n--- {team_name.upper()} TEAM WORK QUEUE ({len(q_df)} claims) -> {team_path} ---")
        if not q_df.empty:
            print(q_df[["claim_id", "denial_code", "days_remaining", "charge_amount", "final_priority_score"]].to_string(index=False))