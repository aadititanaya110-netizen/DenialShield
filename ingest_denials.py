import os
import pandas as pd

claims_df = pd.read_csv(os.path.join('data', 'remitted_claims.csv'))
denials_df = pd.read_csv(os.path.join('data', 'denial_reasons.csv'))

claims_df.columns = claims_df.columns.str.strip()
denials_df.columns = denials_df.columns.str.strip()
claims_df['claim_id'] = claims_df['claim_id'].str.strip()
denials_df['claim_id'] = denials_df['claim_id'].str.strip()
denials_df['denial_code'] = denials_df['denial_code'].str.strip()

merged_df = pd.merge(denials_df, claims_df, on='claim_id', how='inner')

DENIAL_TAXONOMY = {
    'CO-4': 'Coding Error',
    'CO-11': 'Coding Error',
    'CO-97': 'Coding Error',
    'CO-16': 'Documentation',
    'CO-50': 'Documentation',
    'CO-252': 'Documentation',
    'CO-27': 'Eligibility',
    'CO-29': 'Timely Filing',
    'CO-197': 'Authorization',
}

merged_df['denial_category'] = merged_df['denial_code'].map(DENIAL_TAXONOMY).fillna('Other / Unmapped')

output_cols = ['claim_id', 'encounter_id', 'original_cpt_code', 'charge_amount', 'denial_code', 'denial_category', 'denial_description']
merged_df = merged_df[output_cols]

output_path = os.path.join('data', 'consolidated_denials.csv')
merged_df.to_csv(output_path, index=False)

print('Denial consolidation complete!\n')
print(merged_df.to_string(index=False))
print(f'\nSaved unified dataset to: {output_path}')
