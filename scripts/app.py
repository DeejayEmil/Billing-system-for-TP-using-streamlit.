import streamlit as st
import pandas as pd
import io
import os
from validator import validate_billing, explain_discrepancies

# Helper function to generate styled dataframe
def highlight_flags(val):
    if val == "OK":
        return "background-color: lightgreen"
    else:
        return "background-color: lightcoral"

st.set_page_config(page_title="Billing Validation System", layout="wide")

st.title("Billing Validation System")

st.markdown("Upload the three required CSV files to validate billing records against timesheets and contracts.")

col1, col2, col3 = st.columns(3)

with col1:
    ts_file = st.file_uploader("Upload Timesheet CSV", type=["csv"])
with col2:
    con_file = st.file_uploader("Upload Contracts CSV", type=["csv"])
with col3:
    bill_file = st.file_uploader("Upload Billing CSV", type=["csv"])

if ts_file and con_file and bill_file:
    if st.button("Run Validation"):
        with st.spinner("Running validation..."):
            # Load data
            df_timesheet = pd.read_csv(ts_file, skipinitialspace=True)
            df_contracts = pd.read_csv(con_file, skipinitialspace=True)
            df_billing = pd.read_csv(bill_file, skipinitialspace=True)
            
            # Validate core logic
            df_validated = validate_billing(df_timesheet, df_contracts, df_billing)
            
            # Read prompt template
            prompt_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'prompts', 'explain_discrepancy.txt')
            try:
                with open(prompt_path, 'r') as f:
                    prompt_content = f.read()
            except Exception as e:
                st.error(f"Could not load prompt template: {e}")
                prompt_content = None
                
            # Explain Discrepancies
            with st.spinner("Generating AI explanations (this might take a moment if errors exist)..."):
                df_final = explain_discrepancies(df_validated, prompt_template_content=prompt_content)
            
            st.session_state['df_final'] = df_final

if 'df_final' in st.session_state:
    df_final = st.session_state['df_final']
    
    st.header("Validation Summary")
    total_rows = len(df_final)
    error_rows = len(df_final[df_final['FLAG'] != 'OK'])
    
    col_a, col_b = st.columns(2)
    col_a.metric("Total Rows", total_rows)
    col_b.metric("Total Errors", error_rows)
    
    if error_rows > 0:
        st.subheader("Error Breakdown")
        # Extract individual flags since they can be comma-separated
        all_flags = df_final[df_final['FLAG'] != 'OK']['FLAG'].str.split(', ').explode()
        flag_counts = all_flags.value_counts().reset_index()
        flag_counts.columns = ['Error Type', 'Count']
        st.dataframe(flag_counts, hide_index=True)
        
    st.header("Validation Report")
    
    # Styled dataframe: Apply style to the FLAG column
    styled_df = df_final.style.map(highlight_flags, subset=['FLAG'])
    st.dataframe(styled_df, use_container_width=True)
    
    # Download as Excel
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df_final.to_excel(writer, index=False, sheet_name='Validation Report')
    processed_data = output.getvalue()
    
    st.download_button(
        label="Download Report (Excel)",
        data=processed_data,
        file_name="billing_validation_report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
