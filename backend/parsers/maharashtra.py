import pdfplumber
import pandas as pd
import re
import os

def parse_maharashtra(pdf_path, progress_callback=None):
    all_rows = []
    columns = None
    page_last_row = None # Persist across pages if needed? User code persists it.
    
    # Account Info Extraction (Page 1)
    # User uses area 30,1350,750,50. 
    # 1350? That's huge. A4 is 842. Maybe legal? Or just "Start from 1350 (from bottom?)"
    # Pdfplumber crop logic: x1=30, x2=750. 
    # Try to extract text from top of page 1.
    
    with pdfplumber.open(pdf_path) as pdf:
        total_pages = len(pdf.pages)
        
        # Account Info (Page 1)
        try:
            p1 = pdf.pages[0]
            # Just extract text and look for pattern? Or usage user area.
            # User: iloc[1,2] for account number
            # Using stream with pdfplumber on crop
            # Area equivalent: Top section.
            cropped_header = p1.crop((30, 0, 750, 300)) # Guessing top 300
            tables = cropped_header.extract_tables({"vertical_strategy": "text", "horizontal_strategy": "text"})
            if tables:
                # Try to find Account info?
                pass 
        except:
            pass
            
        for i, page in enumerate(pdf.pages):
            if progress_callback:
                progress_callback(i / total_pages, f"Processing page {i+1}...")
            
            # Lattice first
            tables = page.extract_tables({"vertical_strategy": "lines", "horizontal_strategy": "lines"})
            if not tables:
                 tables = page.extract_tables({"vertical_strategy": "text", "horizontal_strategy": "text"})
            
            if not tables: continue
            
            for table in tables:
                for row_raw in table:
                    row = [str(x).strip() if x is not None else "" for x in row_raw]
                    
                    if i == 0 and not columns:
                        columns = row
                        continue
                        
                    # Row Merging Logic (from user code)
                    # if page_last_row:
                    #   if page_last_row[0] == '' and row[0].isnumeric(): merge...
                    # This seems specific to their transaction ID splitting?
                    
                    # specific Date pattern check?
                    # User code uses re.compile(r"\d{2}/\d{2}/\d{4}")
                    
                    # Logic implementation:
                    if page_last_row:
                        # Case 1: Prev row had empty first col (continuation?), current has numeric?
                        if page_last_row[0] == '' and str(row[0]).isdigit():
                             # Merge desc? User: row_list[2] = page_last_row[2]+row_list[2]
                             # Then append row
                             if len(row) > 2 and len(page_last_row) > 2:
                                 row[2] = str(page_last_row[2]) + str(row[2])
                             all_rows.append(row)
                             page_last_row = None
                        
                        # Case 2: Prev row had numeric, current empty?
                        elif str(page_last_row[0]).isdigit() and row[0] == '':
                             # Merge desc into prev
                             if len(row) > 2 and len(page_last_row) > 2:
                                 page_last_row[2] = str(page_last_row[2]) + str(row[2])
                             all_rows.append(page_last_row)
                             page_last_row = None
                        else:
                            # Append previous if not merged? User code appends based on conditions
                            if page_last_row[0] != '':
                                all_rows.append(page_last_row)
                                page_last_row = None
                    
                    # Update page_last_row
                    # If we just appended/merged it, it's None.
                    # If not, it becomes current row to wait for next.
                    if page_last_row is None:
                        page_last_row = row
        
        # End loop
        if page_last_row and page_last_row[0] != '':
            all_rows.append(page_last_row)
            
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
        if columns and len(columns) == len(all_rows[0]):
             df = pd.DataFrame(all_rows, columns=columns)
        else:
             df = pd.DataFrame(all_rows)
             
        output_file = os.path.splitext(pdf_path)[0] + ".xlsx"
        
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
             df.to_excel(writer, sheet_name='Statement', index=False)
             # Metadata Sheet
             df_meta = pd.DataFrame([metadata])
             df_meta.to_excel(writer, sheet_name='Details', index=False)

        return output_file
    else:
        raise Exception("No data extracted")
