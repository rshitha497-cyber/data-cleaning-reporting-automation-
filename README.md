# Data Cleaning & Reporting Automation

## Run in Visual Studio Code
1. Extract this ZIP file.
2. Open the extracted folder in VS Code.
3. Open Terminal > New Terminal.
4. Create and activate a virtual environment (Windows PowerShell):

   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

5. Install dependencies:

   ```bash
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

6. Run the application:

   ```bash
   streamlit run app.py
   ```

7. Open the local URL printed in the terminal (normally http://localhost:8501).
8. Upload `sample_data.csv` or your own CSV/Excel file and click **Run data cleaning**.

## Features
- CSV and Excel input
- Column-name and whitespace cleanup
- Missing-value handling (median/mode, 0/Unknown, drop rows, or keep)
- Duplicate detection and removal
- Automated text report and Excel workbook
- Missing-value chart and numeric distribution chart

## Project files
- `app.py`: complete Streamlit application
- `requirements.txt`: required Python libraries
- `sample_data.csv`: sample dataset for testing
- `README.md`: setup instructions
