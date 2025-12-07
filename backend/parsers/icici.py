import pdfplumber
import pandas as pd
import re
import os

def parse_icici(pdf_path, progress_callback=None):
    all_rows = []
    columns = None
    last_row = None
    
    date_pattern = re.compile(r"\d{2}-\d{2}-\d{4}")

    def modify_row(row):
        # Handle merged "Date Description" in first column
        if row and row[0] and (len(row) > 1 and row[1] == ""):
            # If col 1 is empty, check if col 0 has Date + Desc
            text = str(row[0]).strip()
            parts = text.split(" ", 1)
            if len(parts) == 2 and date_pattern.match(parts[0]):
                 # Split happened
                 row[0] = parts[0]
                 row[1] = parts[1]
        return row

    with pdfplumber.open(pdf_path) as pdf:
        total_pages = len(pdf.pages)
        for i, page in enumerate(pdf.pages):
            if progress_callback:
                progress_callback(i / total_pages, f"Processing page {i+1}...")

            # Try Lattice first (user did this)
            tables = page.extract_tables({"vertical_strategy": "lines", "horizontal_strategy": "lines"})
            if not tables:
                # Fallback to text
                 tables = page.extract_tables({"vertical_strategy": "text", "horizontal_strategy": "text"})
            
            if not tables: continue
            
            for table in tables:
                # table is list of lists
                # User code drops columns [2,3,7] for KVB?? No this is ICICI.
                # ICICI user code drops Autosweep/Reverse Sweep at the end.
                
                for row_raw in table:
                    row = [str(x).strip() if x is not None else "" for x in row_raw]
                    
                    if "Date" in row[0] or "Txn Date" in row[0]:
                        if not columns:
                            columns = row
                        continue
                        
                    # Modify row
                    row = modify_row(row)
                    
                    date_string = str(row[0]).strip()
                    if date_pattern.match(date_string):
                        if last_row:
                            all_rows.append(last_row)
                        last_row = row
                    elif date_string in ["Opening Balance", "0.00", "Page Total:", "Legends for transactions..."]:
                        continue
                    else:
                        if last_row:
                            # Append to last row
                             for idx, cell in enumerate(row):
                                 if idx < len(last_row) and cell:
                                     last_row[idx] = str(last_row[idx]) + " " + cell
                                     
        if last_row:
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
        # Create DF
        if columns and len(columns) == len(all_rows[0]):
            df = pd.DataFrame(all_rows, columns=columns)
        else:
            df = pd.DataFrame(all_rows)
            
        # Cleanup
        to_drop = [c for c in df.columns if "Autosweep" in str(c) or "Reverse Sweep" in str(c)]
        if to_drop:
            df.drop(columns=to_drop, inplace=True)
            
        output_file = os.path.splitext(pdf_path)[0] + ".xlsx"
        
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
             df.to_excel(writer, sheet_name='Statement', index=False)
             # Metadata Sheet
             df_meta = pd.DataFrame([metadata])
             df_meta.to_excel(writer, sheet_name='Details', index=False)

        return output_file
    else:
        raise Exception("No data extracted")
