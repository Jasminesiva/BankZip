import os
import sys
from backend import converter

def test_progress(value, message):
    pass # Silent progress

if __name__ == "__main__":
    sample_pdf = r"d:\Projects\BANKZIP\BankZip\Samples\HDFC_Stmt.pdf"
    if not os.path.exists(sample_pdf):
        print(f"File not found: {sample_pdf}")
        sys.exit(1)
        
    print(f"Testing conversion for: {sample_pdf}")
    try:
        results = converter.convert(sample_pdf, "HDFC", test_progress)
        print("Conversion done.")
    except Exception as e:
        print(f"Test failed with error: {e}")
