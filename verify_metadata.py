import pandas as pd
import os
import sys

# Add parent to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from backend import converter

def verify_metadata():
    print("Starting metadata verification...")
    
    path = r"d:\Projects\BANKZIP\BankZip\Samples\HDFC_Stmt.pdf"
    excel_path = r"d:\Projects\BANKZIP\BankZip\Samples\HDFC_Stmt.xlsx"
    
    # Mock callback
    def progress_callback(value, message):
        pass

    try:
        print(f"Converting {path}...")
        converter.convert(path, "HDFC", progress_callback)
        
        print("\nChecking output file...")
        xls = pd.ExcelFile(excel_path)
        print(f"Sheet names: {xls.sheet_names}")
        
        if "Details" not in xls.sheet_names:
            print("FAILED: 'Details' sheet missing.")
            return

        df = pd.read_excel(excel_path, sheet_name="Details")
        print("\nExtracted Details:")
        print(df.T) # Transpose for readability
        
        # Checks
        acc_no = str(df.iloc[0]['Account No'])
        if "50100450934008" in acc_no:
            print("\nSUCCESS: Account No verified.")
        else:
            print(f"\nFAILURE: Account No mismatch. Got {acc_no}")
            
        email = str(df.iloc[0]['Email'])
        if "NARESHSHINDE420@GMAIL.COM" in email:
            print("SUCCESS: Email verified.")
        else:
            print(f"FAILURE: Email mismatch. Got {email}")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    verify_metadata()
