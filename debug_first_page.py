import pdfplumber
import re

pdf_path = r"d:\Projects\BANKZIP\BankZip\Samples\HDFC_Stmt.pdf"
date_pattern = re.compile(r"\d{2}/\d{2}/\d{2}")

table_settings = {
    "vertical_strategy": "text", 
    "horizontal_strategy": "text",
    "text_tolerance": 2,
    "text_x_tolerance": 2 
}

with pdfplumber.open(pdf_path) as pdf:
    page = pdf.pages[0]
    # Crop as per logic
    page_height = page.height
    top = page_height - 610
    bottom = page_height - 50
    # Ensure crop box is within page bounds
    if top < 0: top = 0
    if bottom > page.height: bottom = page.height
    
    # Check width too
    width = page.width
    right = 750
    if right > width: right = width
    
    cropped_page = page.crop((30, top, right, bottom))
    tables = cropped_page.extract_tables(table_settings)
    
    print(f"Extracted {len(tables)} tables from page 1")
    for table in tables:
        for i, row in enumerate(table):
            if i > 5: break # Just show first 5 rows
            cleaned_row = [str(x).strip() if x is not None else "" for x in row]
            print(f"Row {i}: {cleaned_row}")
            
            # Simulate my logic
            val_date_index = -1
            for idx in range(3, len(cleaned_row) - 1):
                if date_pattern.match(str(cleaned_row[idx]).strip()):
                    val_date_index = idx
                    break
            print(f"  -> ValDate Index: {val_date_index}")
