# Billing Validation System

A complete Billing Validation System checking billing records against timesheets and contract rules, featuring a Streamlit UI and google/flan-t5-base TRANSFORMERS model.

## Project Structure

- `data/`: Contains sample CSV files (`timesheet.csv`, `contracts.csv`, `billing.csv`)
- `prompts/`: Contains the text prompt sent to Claude.
- `scripts/`: Contains the core logic `validator.py` and the Streamlit interface `app.py`.

## Getting Started

1. **Install dependencies:**
   Ensure you have Python 3.10+ installed.
   ```bash
   pip install -r requirements.txt
   ```
   It is possible that the venv environment will not be available in the repository given the large amount of data, so just execute the requirements.txt.
2. **Configure Environment:**
   Create a `.env` file in the root directory and add your Anthropic API key:
   ```env
   ANTHROPIC_API_KEY=your-api-key-here
   ```
   In the first version this was required, however it is more convenient to download a transformers model and install it the local pc.
3. **Run the Application:**
   Run the Streamlit application using:
   ```bash
   cd scripts
   streamlit run app.py
   ```
   
## Rules Checked
- **RATE_MISMATCH**: Billed rate != Contract rate.
- **OVERBILLING**: Billed hours > Worked hours.
- **CONTRACT_VIOLATION**: Billed hours > Contract max hours.
- **MISSING_CONTRACT**: Project not in contracts data.
- **MISSING_TIMESHEET**: Employee not in timesheet data for the particular project.
