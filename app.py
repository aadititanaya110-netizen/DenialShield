import os
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

# 1. Configure wide page layout and dashboard title
st.set_page_config(
    page_title="DenialShield | Denial Analytics & Rework Prioritization",
    page_icon="🛡️",
    layout="wide",
)

# Simulated payer & medical specialty mappings for existing claims
PAYER_MAP = {
    "CLM-1001": "BlueCross BlueShield",
    "CLM-1002": "Aetna",
    "CLM-1003": "UnitedHealthcare",
    "CLM-1004": "Medicare Part B",
    "CLM-1006": "Cigna",
    "CLM-1007": "Aetna",
    "CLM-1008": "UnitedHealthcare",
    "CLM-1009": "Humana",
    "TEST-01-TOP": "BlueCross BlueShield",
    "TEST-02-NO-DATE": "Medicare Part B",
    "TEST-03-NO-AMT": "Cigna",
    "TEST-04-LOW-URG": "Humana",
    "TEST-05-HIGH-DEF": "UnitedHealthcare",
}

SPECIALTY_MAP = {
    99214: "Internal Medicine",
    27447: "Orthopedics",
    93000: "Cardiology",
    45378: "Gastroenterology",
    99215: "Internal Medicine",
    71046: "Radiology",
    99284: "Emergency Medicine",
    90837: "Behavioral Health",
    99213: "Primary Care",
    33533: "Cardiothoracic Surgery",
}


def ensure_sample_files(queue_path: str, ledger_path: str) -> None:
    """Ensure prioritized queue and outcome ledger CSVs exist for dashboard loading."""
    os.makedirs("output", exist_ok=True)

    if not os.path.exists(queue_path):
        fallback_df = pd.DataFrame([
            {"claim_id": "TEST-01-TOP", "encounter_id": "ENC-901", "original_cpt_code": 27447, "charge_amount": 2400.00, "denial_code": "CO-50", "root_cause_category": "Documentation", "assigned_team": "Appeals", "days_remaining": 5.0, "evidence_status": "Verified", "final_priority_score": 98.25},
            {"claim_id": "CLM-1002", "encounter_id": "ENC-502", "original_cpt_code": 27447, "charge_amount": 1250.00, "denial_code": "CO-27", "root_cause_category": "Eligibility", "assigned_team": "Billing", "days_remaining": 7.0, "evidence_status": "Verified", "final_priority_score": 98.25},
            {"claim_id": "CLM-1004", "encounter_id": "ENC-504", "original_cpt_code": 45378, "charge_amount": 890.00, "denial_code": "CO-50", "root_cause_category": "Documentation", "assigned_team": "Appeals", "days_remaining": 13.0, "evidence_status": "Verified", "final_priority_score": 87.00},
            {"claim_id": "TEST-02-NO-DATE", "encounter_id": "ENC-902", "original_cpt_code": 99215, "charge_amount": 1100.00, "denial_code": "CO-11", "root_cause_category": "Coding", "assigned_team": "Coding", "days_remaining": np.nan, "evidence_status": "Verified", "final_priority_score": 82.50},
            {"claim_id": "CLM-1006", "encounter_id": "ENC-506", "original_cpt_code": 99215, "charge_amount": 520.00, "denial_code": "CO-197", "root_cause_category": "Authorization", "assigned_team": "Appeals", "days_remaining": 5.0, "evidence_status": "Pending", "final_priority_score": 73.00},
            {"claim_id": "TEST-03-NO-AMT", "encounter_id": "ENC-903", "original_cpt_code": 45378, "charge_amount": np.nan, "denial_code": "CO-197", "root_cause_category": "Authorization", "assigned_team": "Appeals", "days_remaining": 9.0, "evidence_status": "Partial", "final_priority_score": 70.00},
            {"claim_id": "CLM-1008", "encounter_id": "ENC-508", "original_cpt_code": 99284, "charge_amount": 950.00, "denial_code": "CO-29", "root_cause_category": "Filing Deadline", "assigned_team": "Billing", "days_remaining": 1.0, "evidence_status": "Missing", "final_priority_score": 69.00},
            {"claim_id": "CLM-1001", "encounter_id": "ENC-501", "original_cpt_code": 99214, "charge_amount": 450.00, "denial_code": "CO-16", "root_cause_category": "Documentation", "assigned_team": "Appeals", "days_remaining": 26.0, "evidence_status": "Verified", "final_priority_score": 68.75},
            {"claim_id": "TEST-05-HIGH-DEF", "encounter_id": "ENC-905", "original_cpt_code": 33533, "charge_amount": 3500.00, "denial_code": "CO-4", "root_cause_category": "Coding", "assigned_team": "Coding", "days_remaining": 90.0, "evidence_status": "Pending", "final_priority_score": 59.75},
            {"claim_id": "CLM-1003", "encounter_id": "ENC-503", "original_cpt_code": 93000, "charge_amount": 320.00, "denial_code": "CO-97", "root_cause_category": "Coding", "assigned_team": "Coding", "days_remaining": 41.0, "evidence_status": "Partial", "final_priority_score": 52.00},
        ])
        fallback_df.to_csv(queue_path, index=False)

    if not os.path.exists(ledger_path):
        ledger_df = pd.DataFrame([
            {"claim_id": "CLM-0981", "payer": "BlueCross BlueShield", "medical_specialty": "Orthopedics", "team_route": "Appeals", "denied_amount": 1850.00, "recovered_amount": 1850.00, "outcome_status": "Overturned - Paid", "resolution_days": 14},
            {"claim_id": "CLM-0982", "payer": "Aetna", "medical_specialty": "Cardiology", "team_route": "Coding", "denied_amount": 640.00, "recovered_amount": 640.00, "outcome_status": "Corrected & Paid", "resolution_days": 9},
            {"claim_id": "CLM-0983", "payer": "UnitedHealthcare", "medical_specialty": "Internal Medicine", "team_route": "Billing", "denied_amount": 420.00, "recovered_amount": 380.00, "outcome_status": "Partial Recovery", "resolution_days": 18},
            {"claim_id": "CLM-0984", "payer": "Medicare Part B", "medical_specialty": "Gastroenterology", "team_route": "Appeals", "denied_amount": 1120.00, "recovered_amount": 0.00, "outcome_status": "Upheld - Written Off", "resolution_days": 32},
            {"claim_id": "CLM-0985", "payer": "Cigna", "medical_specialty": "Emergency Medicine", "team_route": "Appeals", "denied_amount": 980.00, "recovered_amount": 980.00, "outcome_status": "Overturned - Paid", "resolution_days": 11},
            {"claim_id": "CLM-0986", "payer": "Humana", "medical_specialty": "Behavioral Health", "team_route": "Billing", "denied_amount": 310.00, "recovered_amount": 0.00, "outcome_status": "Upheld - Policy Exclusion", "resolution_days": 21},
            {"claim_id": "CLM-0987", "payer": "BlueCross BlueShield", "medical_specialty": "Cardiothoracic Surgery", "team_route": "Coding", "denied_amount": 4100.00, "recovered_amount": 3690.00, "outcome_status": "Corrected & Paid", "resolution_days": 15},
        ])
        ledger_df.to_csv(ledger_path, index=False)


# 2. Cached data loading function
@st.cache_data
def load_dashboard_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load prioritized denial queue and recovery outcome ledger CSVs."""
    queue_path = os.path.join("output", "master_priority_queue.csv")
    ledger_path = os.path.join("output", "outcome_ledger.csv")
    ensure_sample_files(queue_path, ledger_path)

    queue_df = pd.read_csv(queue_path)
    ledger_df = pd.read_csv(ledger_path)

    # Enrich queue with simulated payer & medical specialty if not already present
    if "payer" not in queue_df.columns:
        queue_df["payer"] = queue_df["claim_id"].map(PAYER_MAP).fillna("BlueCross BlueShield")
    if "medical_specialty" not in queue_df.columns:
        queue_df["medical_specialty"] = queue_df["original_cpt_code"].map(SPECIALTY_MAP).fillna("General Medicine")

    # Estimate recoverable value based on preventability/evidence readiness (78% baseline yield)
    recovery_factor = queue_df.get("evidence_status", pd.Series("Pending", index=queue_df.index)).map({
        "Verified": 0.90,
        "Partial": 0.75,
        "Pending": 0.65,
        "Missing": 0.40,
    }).fillna(0.65)
    queue_df["estimated_recoverable"] = (queue_df["charge_amount"].fillna(0.0) * recovery_factor).round(2)

    # Bucket days remaining into denial aging tiers for chart visualization
    def bucket_aging(days: float) -> str:
        if pd.isna(days):
            return "Unknown Deadline"
        if days <= 15:
            return "0-15 Days (Critical)"
        if days <= 30:
            return "16-30 Days (High)"
        if days <= 60:
            return "31-60 Days (Moderate)"
        return "60+ Days (Standard)"

    queue_df["aging_bucket"] = queue_df["days_remaining"].apply(bucket_aging)
    return queue_df, ledger_df


queue_df, ledger_df = load_dashboard_data()

# 3. Sidebar filters (st.sidebar.selectbox & st.sidebar.multiselect)
st.sidebar.header("Filter Denial Queues")

payer_options = ["All Payers"] + sorted(queue_df["payer"].dropna().unique().tolist())
selected_payer = st.sidebar.selectbox("Simulated Payer", options=payer_options, index=0)

specialty_options = sorted(queue_df["medical_specialty"].dropna().unique().tolist())
selected_specialties = st.sidebar.multiselect(
    "Medical Specialty",
    options=specialty_options,
    default=specialty_options,
)

team_options = sorted(queue_df["assigned_team"].dropna().unique().tolist())
selected_teams = st.sidebar.multiselect(
    "Assigned Work Queue",
    options=team_options,
    default=team_options,
)

# Apply sidebar filters to active queue and outcome ledger
filtered_queue = queue_df.copy()
filtered_ledger = ledger_df.copy()

if selected_payer != "All Payers":
    filtered_queue = filtered_queue[filtered_queue["payer"] == selected_payer]
    filtered_ledger = filtered_ledger[filtered_ledger["payer"] == selected_payer]

if selected_specialties:
    filtered_queue = filtered_queue[filtered_queue["medical_specialty"].isin(selected_specialties)]
    filtered_ledger = filtered_ledger[filtered_ledger["medical_specialty"].isin(selected_specialties)]
else:
    filtered_queue = filtered_queue.iloc[0:0]
    filtered_ledger = filtered_ledger.iloc[0:0]

if selected_teams:
    filtered_queue = filtered_queue[filtered_queue["assigned_team"].isin(selected_teams)]
else:
    filtered_queue = filtered_queue.iloc[0:0]

# 4. Dashboard Header & KPI Metric Summary Cards
st.title("🛡️ DenialShield — Rework Prioritization & Denial Analytics")
st.caption("Prioritized claim rework queues ranked by recoverable financial value, filing deadline urgency, and evidence readiness.")

total_denied = filtered_queue["charge_amount"].sum(skipna=True)
est_recoverable = filtered_queue["estimated_recoverable"].sum(skipna=True)
avg_days_left = filtered_queue["days_remaining"].mean(skipna=True)
unknown_amt_count = int(filtered_queue["charge_amount"].isna().sum())

col1, col2, col3, col4 = st.columns(4)
col1.metric(
    label="Total Denied Amount",
    value=f"${total_denied:,.2f}",
    delta=f"{len(filtered_queue)} Active Claims",
)
col2.metric(
    label="Est. Recoverable Value",
    value=f"${est_recoverable:,.2f}",
    delta=f"{(est_recoverable / total_denied * 100):.1f}% Yield" if total_denied > 0 else "0.0% Yield",
)
col3.metric(
    label="Avg. Days Remaining",
    value=f"{avg_days_left:.1f} days" if pd.notna(avg_days_left) else "N/A",
    delta="Filing Window",
    delta_color="off",
)
col4.metric(
    label="Historical Recovered",
    value=f"${filtered_ledger['recovered_amount'].sum():,.2f}",
    delta=f"{unknown_amt_count} Unvalued Flagged" if unknown_amt_count else "All Claims Valued",
    delta_color="inverse" if unknown_amt_count else "normal",
)

st.divider()

# 5. Visualizations: Denial Aging Distribution & Team Queue Breakdown
chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    st.subheader("Denial Aging Distribution (By Filing Window)")
    if not filtered_queue.empty:
        aging_order = [
            "0-15 Days (Critical)",
            "16-30 Days (High)",
            "31-60 Days (Moderate)",
            "60+ Days (Standard)",
            "Unknown Deadline",
        ]
        aging_summary = (
            filtered_queue.groupby("aging_bucket", as_index=False)
            .agg(claim_count=("claim_id", "count"), denied_dollars=("charge_amount", "sum"))
        )
        aging_chart = (
            alt.Chart(aging_summary)
            .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
            .encode(
                x=alt.X("aging_bucket:N", sort=aging_order, title="Deadline Urgency Tier"),
                y=alt.Y("claim_count:Q", title="Number of Claims"),
                color=alt.Color(
                    "aging_bucket:N",
                    scale=alt.Scale(
                        domain=aging_order,
                        range=["#d9534f", "#f0ad4e", "#5bc0de", "#5cb85c", "#777777"],
                    ),
                    legend=None,
                ),
                tooltip=[
                    alt.Tooltip("aging_bucket:N", title="Urgency Tier"),
                    alt.Tooltip("claim_count:Q", title="Claims"),
                    alt.Tooltip("denied_dollars:Q", title="Denied Amount ($)", format="$,.2f"),
                ],
            )
            .properties(height=300)
        )
        st.altair_chart(aging_chart, use_container_width=True)
    else:
        st.info("No claims match the active sidebar filters.")

with chart_col2:
    st.subheader("Recoverable Value by Team Work Queue")
    if not filtered_queue.empty:
        team_summary = (
            filtered_queue.groupby("assigned_team", as_index=False)
            .agg(
                claims=("claim_id", "count"),
                est_recoverable=("estimated_recoverable", "sum"),
            )
        )
        team_chart = (
            alt.Chart(team_summary)
            .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
            .encode(
                x=alt.X("assigned_team:N", title="Assigned Team"),
                y=alt.Y("est_recoverable:Q", title="Estimated Recoverable ($)"),
                color=alt.Color("assigned_team:N", legend=None),
                tooltip=[
                    alt.Tooltip("assigned_team:N", title="Team"),
                    alt.Tooltip("claims:Q", title="Assigned Claims"),
                    alt.Tooltip("est_recoverable:Q", title="Est. Recoverable ($)", format="$,.2f"),
                ],
            )
            .properties(height=300)
        )
        st.altair_chart(team_chart, use_container_width=True)
    else:
        st.info("No team queue data available for current filters.")

st.divider()

# 6. Tabbed Active Work Queues & Recovery Outcome Ledger
tab_master, tab_teams, tab_outcomes = st.tabs([
    "📋 Prioritized Master Queue",
    "👥 Team Work Queues (Coding / Billing / Appeals)",
    "💰 Recovery Outcome Ledger",
])

display_queue_cols = [
    "claim_id",
    "assigned_team",
    "payer",
    "medical_specialty",
    "denial_code",
    "root_cause_category",
    "charge_amount",
    "estimated_recoverable",
    "days_remaining",
    "evidence_status",
    "final_priority_score",
]
available_cols = [c for c in display_queue_cols if c in filtered_queue.columns]

with tab_master:
    st.subheader(f"Active Prioritized Queue ({len(filtered_queue)} Claims)")
    st.dataframe(
        filtered_queue[available_cols],
        use_container_width=True,
        hide_index=True,
        column_config={
            "charge_amount": st.column_config.NumberColumn("Denied Amount", format="$%.2f"),
            "estimated_recoverable": st.column_config.NumberColumn("Est. Recoverable", format="$%.2f"),
            "days_remaining": st.column_config.NumberColumn("Days Left", format="%.0f"),
            "final_priority_score": st.column_config.ProgressColumn(
                "Priority Score",
                min_value=0,
                max_value=100,
                format="%.2f",
            ),
        },
    )

with tab_teams:
    q_col1, q_col2, q_col3 = st.columns(3)
    for idx, team_name in enumerate(["Coding", "Billing", "Appeals"]):
        target_col = [q_col1, q_col2, q_col3][idx]
        team_df = filtered_queue[filtered_queue["assigned_team"] == team_name]
        with target_col:
            st.markdown(f"### {team_name} Queue ({len(team_df)})")
            st.dataframe(
                team_df[["claim_id", "denial_code", "charge_amount", "days_remaining", "final_priority_score"]],
                use_container_width=True,
                hide_index=True,
            )

with tab_outcomes:
    st.subheader("Resolved Claim Recovery Ledger")
    st.dataframe(
        filtered_ledger,
        use_container_width=True,
        hide_index=True,
        column_config={
            "denied_amount": st.column_config.NumberColumn("Denied Amount", format="$%.2f"),
            "recovered_amount": st.column_config.NumberColumn("Recovered Amount", format="$%.2f"),
        },
    )