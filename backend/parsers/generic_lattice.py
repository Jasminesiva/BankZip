import re
import pdfplumber
import pandas as pd
import logging

class GenericLatticeParser:
    def __init__(self):
        # Date Patterns
        self.patterns = {
            "Federal": re.compile(r"^\d{2}-[A-Za-z]{3}-\d{2}$"),
            "Equitas": re.compile(r"^\d{2}-[A-Za-z]{3}-\d{2}$"),
            "PNB": re.compile(r"^\d{2}-\d{2}-\d{2}$"),
            "Fino": re.compile(r"^\d{2}/\d{2}/\d{4}$"),
            "Slice": re.compile(r"^\d{2}\s+[A-Za-z]{3}\s+'?\d{2}$"),
            "SBI": re.compile(r"^\d{2}-\d{2}-\d{4}$"),
            "Axis": re.compile(r"^\d{2}-\d{2}-\d{4}$"),
            "KVB": re.compile(r"^\d{2}-[A-Za-z]{3}-\d{4}$"),
            "Indian Bank": re.compile(r"^\d{2}/\d{2}/\d{2}$"),
            "Canara": re.compile(r"^\d{2}-[A-Za-z]{3}-\d{2}$"),
            "Bandhan": re.compile(r"^\d{2}-[A-Za-z]{3}-?\n\d{4}$"),
            "Kotak": re.compile(r"^\d{2}-\d{2}-\d{4}$"),
        }
        # Indian Post Payment Bank uses column detection logic mainly, but has no specific date regex given in user code?
        # Actually user code checks columns.

    def parse(self, pdf_path, bank_name):
        all_rows = []
        columns = None
        last_row = None
        
        # Determine strictness or regex based on bank_name
        # For now, we try to be generic.
        
        # Table settings for "lattice" (lines)
        table_settings = {
            "vertical_strategy": "lines", 
            "horizontal_strategy": "lines",
            "snap_tolerance": 3,
        }
        
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                # Extract tables using lattice logic
                tables = page.extract_tables(table_settings)
                
                # Fallback to stream if no tables found? 
                # User code does: if not tables: try stream.
                if not tables:
                     tables = page.extract_tables({
                         "vertical_strategy": "text", 
                         "horizontal_strategy": "text"
                     })
                
                if not tables:
                    continue
                    
                for table in tables:
                     for row in table:
                        # Clean row
                        row = [str(x).strip() if x is not None else "" for x in row]
                        
                        # Empty row check?
                        if not any(row): continue
                        
                        # Column Header Detection
                        first_cell = row[0]
                        if "Date" in first_cell or "Txn Date" in first_cell or "DATE" in first_cell or "Tran Date" in first_cell:
                             if not columns:
                                 # Logic from user code to normalize headers
                                 temp_cols = [c for c in row if c]
                                 
                                 # Specific column fixes from user code
                                 # TODO: Implement robust column mapping if needed
                                 columns = temp_cols
                             continue
                        
                        # Date Pattern Check
                        is_new_row = False
                        
                        # Check against known patterns
                        # If bank_name is specific, use that pattern? 
                        # Or check all? User code checks all ORs.
                        
                        for name, pat in self.patterns.items():
                             if pat.match(first_cell):
                                 is_new_row = True
                                 break
                        
                        # Special ignore cases
                        if first_cell in ["Opening Balance", "0.00", "Page Total", "Grand Total", "Grand", "OPENING BALANCE"]:
                            continue
                        if "Generated on" in first_cell or "Need help?" in first_cell:
                            continue
                        if "Transaction Codes" in first_cell:
                            continue
                            
                        # IPPB End check
                        if len(row) > 1 and ("END OF REPORT" in row[1]):
                            break

                        if is_new_row:
                            if last_row:
                                all_rows.append(last_row)
                            last_row = row
                        else:
                            # Append to last row
                            if last_row:
                                # Logic: last_row[i] += row[i] 
                                # Be careful with index out of bounds
                                for i, cell in enumerate(row):
                                    if i < len(last_row) and cell:
                                        last_row[i] = str(last_row[i]) + " " + cell
        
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

            output_path = pdf_path.replace(".pdf", ".xlsx")
            
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                if columns and len(columns) == len(all_rows[0]):
                     df = pd.DataFrame(all_rows, columns=columns)
                else:
                     df = pd.DataFrame(all_rows)
                
                df.to_excel(writer, sheet_name='Statement', index=False)
                
                # Metadata Sheet
                df_meta = pd.DataFrame([metadata])
                df_meta.to_excel(writer, sheet_name='Details', index=False)

            return output_path
        else:
            raise Exception("No data extracted")

def parse_with_pdfplumber(pdf_path, bank_name):
    parser = GenericLatticeParser()
    return parser.parse(pdf_path, bank_name)
