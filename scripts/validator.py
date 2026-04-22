import pandas as pd
import os
from dotenv import load_dotenv
from transformers import pipeline

# Load environment variables
load_dotenv()

def load_data(timesheet_path, contracts_path, billing_path):
    df_timesheet = pd.read_csv(timesheet_path, skipinitialspace=True)
    df_contracts = pd.read_csv(contracts_path, skipinitialspace=True)
    df_billing = pd.read_csv(billing_path, skipinitialspace=True)
    return df_timesheet, df_contracts, df_billing

def validate_billing(df_timesheet, df_contracts, df_billing):
    # Left join billing with timesheet and contracts to identify any mismatched/missing data
    df_merged = pd.merge(df_billing, df_timesheet, on=['Employee_ID', 'Project'], how='left')
    df_merged = pd.merge(df_merged, df_contracts, on=['Project'], how='left')
    
    flags = []
    error_details = []
    
    for idx, row in df_merged.iterrows():
        row_flags = []
        details = []
        
        # 4. MISSING_CONTRACT
        if pd.isna(row.get('Rate_per_Hour')):
            row_flags.append("MISSING_CONTRACT")
            details.append("Project not found in contracts.csv")
        
        # 5. MISSING_TIMESHEET
        if pd.isna(row.get('Hours_Worked')):
            row_flags.append("MISSING_TIMESHEET")
            details.append("Employee_ID+Project not found in timesheet.csv")
            
        # 1. RATE_MISMATCH
        if not pd.isna(row.get('Rate_per_Hour')) and row['Rate_Charged'] != row['Rate_per_Hour']:
            row_flags.append("RATE_MISMATCH")
            details.append(f"Contract says {row['Rate_per_Hour']}, Billed {row['Rate_Charged']}")
            
        # 2. OVERBILLING
        if not pd.isna(row.get('Hours_Worked')) and row['Hours_Billed'] > row['Hours_Worked']:
            row_flags.append("OVERBILLING")
            details.append(f"Worked {row['Hours_Worked']}, Billed {row['Hours_Billed']}")
            
        # 3. CONTRACT_VIOLATION
        if not pd.isna(row.get('Max_Hours_Per_Week')) and row['Hours_Billed'] > row['Max_Hours_Per_Week']:
            row_flags.append("CONTRACT_VIOLATION")
            details.append(f"Max {row['Max_Hours_Per_Week']}, Billed {row['Hours_Billed']}")
            
        if len(row_flags) == 0:
            flags.append("OK")
            error_details.append("")
        else:
            flags.append(", ".join(row_flags))
            error_details.append(" | ".join(details))
            
    df_merged['FLAG'] = flags
    df_merged['ERROR_DETAIL'] = error_details
    
    # Ensure expected columns are present
    expected_cols = [
        'Employee_ID', 'Employee_Name', 'Project', 'Hours_Worked', 'Hours_Billed',
        'Rate_per_Hour', 'Rate_Charged', 'Max_Hours_Per_Week', 'FLAG', 'ERROR_DETAIL'
    ]
    
    for col in expected_cols:
        if col not in df_merged.columns:
            df_merged[col] = None
            
    return df_merged[expected_cols]

def explain_discrepancies(df_validated, prompt_template_content=None):
    if prompt_template_content is None:
        # Default fallback if a template isn't dynamically read
        prompt_template_content = """The following billing entry has discrepancies:
Employee: {Employee_Name}, Project: {Project}
Hours worked: {Hours_Worked}, Hours billed: {Hours_Billed}
Contract rate: {Rate_per_Hour}, Rate charged: {Rate_Charged}
Max allowed hours: {Max_Hours_Per_Week}
Flags: {FLAG}
Explain what is wrong and suggest the corrective action in 2-3 sentences."""
        
    ai_explanations = []
    
    # Initialize the local HuggingFace pipeline
    # We use FLAN-T5-base as it's lightweight and instruction-tuned
    try:
        generator = pipeline("text2text-generation", model="google/flan-t5-base")
    except Exception as e:
        generator = None
        print(f"Error loading local model: {e}")
    
    for idx, row in df_validated.iterrows():
        if row['FLAG'] != 'OK':
            if generator is None:
                ai_explanations.append("Local AI model could not be loaded.")
                continue
                
            prompt = prompt_template_content.format(
                Employee_Name=row['Employee_Name'],
                Project=row['Project'],
                Hours_Worked=row['Hours_Worked'],
                Hours_Billed=row['Hours_Billed'],
                Rate_per_Hour=row['Rate_per_Hour'],
                Rate_Charged=row['Rate_Charged'],
                Max_Hours_Per_Week=row['Max_Hours_Per_Week'],
                FLAG=row['FLAG']
            )
            
            try:
                # Generate explanation locally
                response = generator(prompt, max_length=150, do_sample=False)
                ai_explanations.append(response[0]['generated_text'].strip())
            except Exception as e:
                ai_explanations.append(f"AI Model Error: {str(e)}")
        else:
            ai_explanations.append("")
            
    df_validated['AI_EXPLANATION'] = ai_explanations
    return df_validated

if __name__ == "__main__":
    # Test script locally
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ts_path = os.path.join(base_dir, 'data', 'timesheet.csv')
    con_path = os.path.join(base_dir, 'data', 'contracts.csv')
    bill_path = os.path.join(base_dir, 'data', 'billing.csv')
    prompt_path = os.path.join(base_dir, 'prompts', 'explain_discrepancy.txt')
    
    df_timesheet, df_contracts, df_billing = load_data(ts_path, con_path, bill_path)
    df_validated = validate_billing(df_timesheet, df_contracts, df_billing)
    
    with open(prompt_path, 'r') as f:
        prompt_content = f.read()
        
    df_explained = explain_discrepancies(df_validated, prompt_template_content=prompt_content)
    print(df_explained)
