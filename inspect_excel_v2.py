import pandas as pd

file_path = r"d:\Projects\BANKZIP\BankZip\Samples\HDFC_Stmt.xlsx"

try:
    df = pd.read_excel(file_path)
    # Filter for dates in the screenshot
    mask = df['Date'].astype(str).str.contains(r'0[1-9]/10/21|10/10/21')
    subset = df[mask]
    print(subset.to_string())
except Exception as e:
    print(f"Error reading Excel: {e}")
