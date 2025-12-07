import pdfplumber
import pandas as pd
import re
import os

def parse_idfc(pdf_path, progress_callback=None):
    all_rows = []
    columns = None
    last_row = None
    
    # Regex patterns
    date_pattern = re.compile(r"\d{2}-[A-Za-z]{3}-\d{4}")
    second_date_pattern = re.compile(r"\d{2}/\d{2}/\d{2} \d{2}:\d{2}")
    sbi_date_pattern = re.compile(r"\d{1,2}\s[A-Za-z]{3}\s\d{4}")

    with pdfplumber.open(pdf_path) as pdf:
        total_pages = len(pdf.pages)
        
        for i, page in enumerate(pdf.pages):
            page_num = i + 1
            if progress_callback:
                progress_callback(i / total_pages, f"Processing page {page_num}...")
            
            # Define crop area based on page number (mimicking Camelot areas)
            # Camelot P1: 30,400,750,50 (Top-left 30,842 -> Bottom-left 750,50?? No Camelot is Bottom-Left origin)
            # y1=400 (from bottom) -> top = H - 400
            # y2=50 (from bottom) -> bottom = H - 50
            
            height = page.height
            width = page.width
            
            x1 = 30
            x2 = 750
            if x2 > width: x2 = width
            
            if page_num == 1:
                # Top: H - 400
                top = height - 400
            else:
                # Top: H - 670 (Higher up the page)
                top = height - 670
            
            if top < 0: top = 0
            
            bottom = height - 50
            if bottom > height: bottom = height
            
            # Crop
            try:
                cropped = page.crop((x1, top, x2, bottom))
            except:
                cropped = page # Fallback
            
            # Extract tables (Stream flavor)
            settings = {
                "vertical_strategy": "text", 
                "horizontal_strategy": "text",
                "text_tolerance": 2,
                "text_x_tolerance": 2
            }
            
            tables = cropped.extract_tables(settings)
            
            for table in tables:
                for row_raw in table:
                    # Clean row
                    row = [str(x).strip() if x is not None else "" for x in row_raw]
                    
                    # Columns detection
                    if "Date" in row or "Transaction Details" in row or "Particulars" in row:
                        if not columns:
                            columns = row
                        continue
                        
                    # Data Row Detection
                    first_col = row[0]
                    
                    is_new_row = False
                    if date_pattern.match(first_col) or second_date_pattern.match(first_col) or sbi_date_pattern.match(first_col):
                         is_new_row = True
                    
                    if is_new_row:
                        if last_row:
                            # Clean up last row description
                            desc = last_row[2] if len(last_row) > 2 else ""
                            # Remove newlines in description if mostly text
                            # User code: re.sub(r'(?<=\D)\n(?=\D)', ' ', ...)
                            # We'll just replace all newlines with spaces for safety
                            if len(last_row) > 2:
                                last_row[2] = str(last_row[2]).replace('\n', ' ')
                            all_rows.append(last_row)
                        last_row = row
                    else:
                        # Append to last row
                        if last_row and len(row) >= 3 and len(last_row) >= 3:
                            # Append description (index 2 usually)
                            # User code appends to index 2
                            last_row[2] = str(last_row[2]) + " " + str(row[2])

        if last_row:
             if len(last_row) > 2:
                last_row[2] = str(last_row[2]).replace('\n', ' ')
             all_rows.append(last_row)

    # Extract metadata from first page
    metadata = {}
    if all_rows:
         with pdfplumber.open(pdf_path) as pdf:
             if len(pdf.pages) > 0:
                 first_text = pdf.pages[0].extract_text()
                 from backend.parsers.metadata import MetadataExtractor
                 extractor = MetadataExtractor()
                 metadata = extractor.extract(first_text)
             
    if all_rows:
        output_file = os.path.splitext(pdf_path)[0] + ".xlsx"
        
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            if columns and len(columns) == len(all_rows[0]):
                df = pd.DataFrame(all_rows, columns=columns)
            else:
                df = pd.DataFrame(all_rows)
            
            df.to_excel(writer, sheet_name='Statement', index=False)
            
            # Metadata Sheet
            df_meta = pd.DataFrame([metadata])
            df_meta.to_excel(writer, sheet_name='Details', index=False)

        return output_file
    else:
        raise Exception("No data extracted")
