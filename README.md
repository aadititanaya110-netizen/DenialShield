# DenialShield - Medical Claim Denial Analytics & Rework Prioritization Suite

## Overview
DenialShield consolidates hospital remittance and CARC denial records, classifies operational root causes and preventability, ranks claims by financial exposure and filing urgency, routes daily work queues to Coding, Billing, and Appeals teams, and visualizes KPIs in an interactive Streamlit dashboard.

## Project Structure
- `ingest_denials.py`: Consolidates `remitted_claims.csv` and `denial_reasons.csv` into a standardized taxonomy.
- `src/root_cause_classifier.py`: Maps CARC codes into operational root causes and preventability tags.
- `src/priority_queue.py`: Computes weighted priority scores (45% Financial, 35% Urgency, 20% Evidence) and splits team queues.
- `app.py`: Interactive Streamlit dashboard with Payer, Medical Specialty, and Team Queue filtering.
- `Denial_Prevention_Playbook.docx`: Systemic root-cause analysis, payer coding alerts, preventive controls, and audit governance.
- `docs/`: Data dictionary, Excel root-cause workbook, and five draft rework examples.

## Quick Start
```bash
pip install -r requirements.txt
python ingest_denials.py
python src/root_cause_classifier.py
python src/priority_queue.py
streamlit run app.py
```
