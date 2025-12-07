import pdfplumber
import pandas as pd
import re
import os

class HDFCParser:
    def __init__(self):
        self.date_pattern = re.compile(r"\d{2}/\d{2}/\d{2}")

    def normalize_balance(self, row, prev_balance):
        # Ported from user's code
        # row: list of strings
        # prev_balance: float
        
        # Clean row elements
        row = [str(x).strip() if x is not None else "" for x in row]
        t = len(row)
        
        # Helper to parse float
        def parse_float(val):
            try:
                return float(str(val).replace(",", "").strip())
            except:
                return 0.0

        if t == 7:
            try:
                prev_balance = parse_float(row[-1])
            except:
                prev_balance = 0.0
            return row, prev_balance

        current_closing = parse_float(row[-1])
        
        if t == 6:
            amount = parse_float(row[4])
            # Logic: check if it matches deposit or withdrawal math
            if round(prev_balance + amount, 2) == round(current_closing, 2):
                withdrawn = "0"
                deposit = str(amount)
            else:
                deposit = "0"
                withdrawn = str(amount)
                
            # Reconstruct row: Date, Narration, Chq, ValDt, Withdrawn, Deposit, Closing
            # Original row[4] was the amount, row[5] was closing
            # We need to insert the split amount
            row = row[:4] + [withdrawn, deposit, str(current_closing)]
            prev_balance = current_closing
            return row, prev_balance

        prev_balance = current_closing
        return row, prev_balance

    def normalize_last_page(self, last_row, prev_balance):
        # Ported from user's code
        # print("Normalizing last page row:", last_row)
        
        def parse_float(val):
            try:
                return float(str(val).replace(",", "").strip())
            except:
                return 0.0

        try:
            t = parse_float(last_row[-1])
        except:
            return last_row, prev_balance # Should probably return something valid

        prev_bal_float = parse_float(prev_balance)

        # Check the last 4 elements for a matching transaction amount
        # The user code iterates last_row[-4:]
        found = False
        for i in range(1, 5): # Check last 4 items
            if len(last_row) < i: break
            val_str = last_row[-i]
            if not val_str.strip(): continue
            
            num = parse_float(val_str)
            if num == 0: continue

            if round(prev_bal_float + num, 2) == round(t, 2):
                # It's a deposit
                # We need to structure it as 7 columns
                # This part is a bit heuristic because we don't know which column 'num' came from exactly in the raw extraction
                # But user code sets last_row[4]="0", last_row[5]=num
                
                # We'll construct a standard 7-col row
                # Assuming first 4 cols are correct (Date, Narration, Chq, ValDt)
                base_row = last_row[:4] 
                # Pad if needed
                while len(base_row) < 4: base_row.append("")
                
                last_row = base_row + ["0", str(num), str(t)]
                found = True
                break

            elif round(prev_bal_float - num, 2) == round(t, 2):
                # It's a withdrawal
                base_row = last_row[:4]
                while len(base_row) < 4: base_row.append("")
                
                last_row = base_row + [str(num), "0", str(t)]
                found = True
                break
        
        if not found:
            # Fallback if logic fails, just return as is or try standard normalize
            pass
            
        return last_row, t

    def parse_last_page_text(self, page, prev_balance):
        """
        Parses the last page using text extraction instead of table extraction.
        This is fallback logic for when the footer/summary interferes with column detection.
        """
        rows = []
        
        # Crop summary first
        summary = page.search("SUMMARY") # Broad search
        bottom = page.height - 50
        if summary:
             # Use the last occurrence which is usually the footer
             s_top = summary[-1]['top']
             bottom = s_top - 5
             
        # Extract text from the content area
        top = page.height - 610
        if top < 0: top = 0
        
        # Ensure crop box is valid
        if bottom <= top:
             bottom = page.height # Fallback
             
        try:
             # Crop to just the transaction area
             cropped = page.crop((0, top, page.width, bottom))
             text = cropped.extract_text()
        except:
             text = page.extract_text() # Fallback
             
        if not text:
             return rows, prev_balance
             
        lines = text.split('\n')
        
        # Regex for standard HDFC row in text format
        # Date Narration Chq ValDt Amt1 Amt2
        # Example: 01/03/22 UPI-RILESH... 000020... 01/03/22 800.00 875.45
        # Note: Chq might be merged or missing in some patterns but let's try a robust one
        
        # Pattern: Date ... ValDt ... (at end)
        line_pattern = re.compile(r"^(\d{2}/\d{2}/\d{2})\s+(.+?)\s+(\d{2}/\d{2}/\d{2})\s+([\d,.]+)\s+([\d,.]+)$")
        
        # Alternative pattern with Chq No explicitly captured if possible
        # (\d{2}/\d{2}/\d{2})\s+(.+?)\s+(\d{5,})\s+(\d{2}/\d{2}/\d{2})\s+([\d,.]+)\s+([\d,.]+)$
        
        for line in lines:
            line = line.strip()
            if not line: continue
            
            # Match 1: With Chq Number (10+ digits usually)
            # We look for the ValDate as anchor
            # Date is at start.
            
            # Simple heuristic: Split by spaces and look for dates
            parts = line.split()
            if len(parts) < 4: continue
            
            if not self.date_pattern.match(parts[0]):
                # Maybe carryover narration? Ignored for now as we focus on transaction rows
                continue
                
            # Scan for ValDate (dd/mm/yy)
            val_date_idx = -1
            for i in range(len(parts)-1, 0, -1):
                if self.date_pattern.match(parts[i]):
                     val_date_idx = i
                     break
            
            if val_date_idx != -1:
                # We found ValDate.
                # Content before is [Date] [Narration...Chq]
                # Content after is [Amt1] [Amt2] (or [Amt1] [Amt2] [Amt3]?)
                
                dt = parts[0]
                val_dt = parts[val_date_idx]
                
                # Amounts
                amounts = parts[val_date_idx+1:]
                
                # Chq/Narration
                # Everything between 0 and val_date_idx
                mid_parts = parts[1:val_date_idx]
                
                # Try to extract Chq from end of mid_parts
                chq = ""
                if mid_parts:
                    last = mid_parts[-1]
                    if len(last) > 5 and sum(c.isdigit() for c in last) > len(last)/2:
                        chq = last
                        mid_parts.pop()
                    elif re.match(r'0000\d+', last):
                         chq = last
                         mid_parts.pop()
                
                narration = " ".join(mid_parts)
                
                # Resolve Amounts
                withdrawal = "0"
                deposit = "0"
                closing = "0"
                
                # Helper
                def p_float(x):
                    try: return float(x.replace(",", ""))
                    except: return 0.0
                
                if len(amounts) >= 2:
                    # Assume last is closing balance
                    closing_str = amounts[-1]
                    amt_str = amounts[-2]
                    
                    closing_val = p_float(closing_str)
                    amt_val = p_float(amt_str)
                    
                    # Determine math
                    # If prev - amt == closing -> Withdrawal
                    # If prev + amt == closing -> Deposit
                    
                    if round(prev_balance - amt_val, 2) == round(closing_val, 2):
                        withdrawal = str(amt_val)
                        deposit = "0"
                    elif round(prev_balance + amt_val, 2) == round(closing_val, 2):
                        withdrawal = "0"
                        deposit = str(amt_val)
                    else:
                        # Fallback logic if math doesn't match perfectly (maybe float issues)
                        # or if layout is Withdrawal Deposit Balance (3 cols)
                        if len(amounts) == 3:
                             withdrawal = amounts[0]
                             deposit = amounts[1]
                             closing_str = amounts[2]
                             closing_val = p_float(closing_str)
                        else:
                             # Guess -> Default to withdrawal if unclear? 
                             # Or use the text position if we had it but we split by space.
                             # Let's assume withdrawal if math fails? 
                             # Actually HDFC usually puts withdrawal first. 
                             # But let's just stick to math.
                             # If math passes neither, check if it matches a typical diff?
                             diff = round(closing_val - prev_balance, 2)
                             if abs(diff - amt_val) < 0.1:
                                  deposit = str(amt_val)
                             elif abs(diff + amt_val) < 0.1:
                                  withdrawal = str(amt_val)
                             
                    prev_balance = closing_val
                    
                    # Construct Row
                    # ['Date', 'Narration', 'Chq/Ref.no', 'ValueDate', 'WithdrawalAmount', 'DepositeAmount', 'ClosingBalance']
                    row = [dt, narration, chq, val_dt, withdrawal, deposit, closing_str]
                    rows.append(row)

        return rows, prev_balance

    def extract_metadata(self, text):
        lines = text.split('\n')
        metadata = {}
        
        # Helper for regex scraping
        def extract(pattern, default=""):
            match = re.search(pattern, text, re.IGNORECASE)
            return match.group(1).strip() if match else default

        metadata['Account No'] = extract(r"Account\s*No\s*[:\s]+(\d+)")
        metadata['Cust ID'] = extract(r"Cust\s*ID\s*[:\s]+(\d+)")
        metadata['IFSC'] = extract(r"IFSC\s*[:\s]+([A-Z0-9]+)")
        metadata['MICR'] = extract(r"MICR\s*[:\s]+(\d+)")
        metadata['Branch Name'] = extract(r"Account\s*Branch\s*[:\s]+([A-Za-z\s]+)")
        metadata['Branch Code'] = extract(r"Branch\s*Code\s*[:\s]+(\d+)")
        metadata['Product Code'] = extract(r"Product\s*Code\s*[:\s]+(\d+)")
        metadata['Currency'] = extract(r"Currency\s*[:\s]+([A-Z]+)")
        metadata['Address'] = ""
        metadata['Email'] = extract(r"Email\s*[:\s]+([\w\.-]+@[\w\.-]+)")
        metadata['Statement From'] = extract(r"From\s*:\s*(\d{2}/\d{2}/\d{4})")
        metadata['Statement To'] = extract(r"To\s*:\s*(\d{2}/\d{2}/\d{4})")
        
        # Address - Heuristic: Search Address keyword and take lines until City
        try:
             addr_start = text.find("Address :")
             if addr_start != -1:
                 addr_text = text[addr_start:].split("\n")
                 addr_lines = []
                 for line in addr_text:
                      if "Address :" in line:
                           line = line.replace("Address :", "").strip()
                      
                      # Stop if we hit typical next fields
                      if "City" in line or "State" in line or "Phone" in line:
                           # Extract city if present in same line
                           if "City :" in line:
                                city_part = line.split("City :")[1].strip()
                                if city_part: metadata['City'] = city_part
                           break
                      
                      if line.strip():
                          addr_lines.append(line.strip())
                 metadata['Address'] = ", ".join(addr_lines)
        except:
             pass

        return metadata

    def parse(self, pdf_path, output_path=None, progress_callback=None):
        all_rows = []
        prev_balance = 0.0
        columns = ['Date', 'Narration', 'Chq/Ref.no', 'ValueDate', 'WithdrawalAmount', 'DepositeAmount', 'ClosingBalance']
        
        last_row = None
        
        with pdfplumber.open(pdf_path) as pdf:
            total_pages = len(pdf.pages)
            if progress_callback:
                progress_callback(0.01, f"Extracted {total_pages} pages. Starting processing...")
            
            for i, page in enumerate(pdf.pages):
                if progress_callback:
                     # Calculate progress (0.1 to 1.0 to leave room for init)
                     p = 0.1 + (0.9 * (i + 1) / total_pages)
                     progress_callback(p, f"Processing page {i+1} of {total_pages}...")
                # Mimic Camelot area: 30,610,750,50 (PDF coords, bottom-left origin)
                # Page height usually 842.
                # Top = 842 - 610 = 232
                # Bottom = 842 - 50 = 792
                # Crop box: (30, 232, 750, 792)
                # We should check page height dynamically
                page_height = page.height
                top = page_height - 610
                bottom = page_height - 50
                
                # Ensure valid crop
                if top < 0: top = 0
                if bottom > page_height: bottom = page_height
                
                right = 750
                if right > page.width: right = page.width
                
                # Camelot 'stream' flavor equivalent in pdfplumber
                # Reduced tolerance to prevent merging of close columns and preserve spaces
                table_settings = {
                    "vertical_strategy": "text", 
                    "horizontal_strategy": "text",
                    "text_tolerance": 1,
                    "text_x_tolerance": 1
                }
                
                # Special header handling can be same for all pages
                
                use_text_parsing = False
                if i == total_pages - 1:
                     # Check if we should use text parsing for the last page
                     # (Force it for now as it's the known issue area and robust)
                     use_text_parsing = True
                     
                if use_text_parsing:
                     # 1. Flush last_row from previous page if exists
                     if last_row:
                         # Normalize and append standardly
                         # Note: spillover narration from Page 80 header might be lost, 
                         # but at least transaction and math will be correct.
                         if len(last_row) > 7:
                              # unlikely for pending row but consistency
                              last_row, prev_balance = self.normalize_last_page(last_row, prev_balance)
                         else:
                              last_row, prev_balance = self.normalize_balance(last_row, prev_balance)
                         all_rows.append(last_row)
                         last_row = None

                     last_page_rows, prev_balance = self.parse_last_page_text(page, prev_balance)
                     if last_page_rows:
                         all_rows.extend(last_page_rows)
                         # Skip standard table extraction for this page
                         continue
                
                try:
                    cropped_page = page.crop((30, top, right, bottom))
                    tables = cropped_page.extract_tables(table_settings)
                except Exception as e:
                    # Fallback to full page
                    tables = page.extract_tables(table_settings)
                
                for table in tables:
                    for row in table:
                        # Clean None values
                        row = [x if x is not None else "" for x in row]
                        
                        # Dynamic Column Alignment Logic
                        # ... (rest of the logic)
                        
                        # Regex Repair for Merged Narration/Chq
                        # Sometimes Narration absorbs the Chq No (e.g. "UPI-XYZ... 0000123456")
                        # We check if row[1] (Narration) ends with a long number and row[2] (Chq) is empty or short
                        if len(row) > 2:
                            narration = str(row[1]).strip()
                            chq = str(row[2]).strip()
                            
                            # Pattern for Chq No: usually 10+ digits, often starting with 0000
                            # Or just a distinct block at the end of narration
                            match = re.search(r'\s(\d{10,})$', narration)
                            if match and (not chq or len(chq) < 5):
                                # Found a number at the end of narration, move it to Chq
                                extracted_chq = match.group(1)
                                row[1] = narration[:match.start()].strip()
                                row[2] = extracted_chq
                        
                        # 1. Identify Value Date Index (existing logic)
                        # Standard HDFC columns: Date, Narration, Chq/Ref, Value Dt, Withdrawal, Deposit, Closing
                        # We use 'Value Date' as an anchor because it has a distinct date pattern.
                        
                        # 1. Identify Value Date Index
                        val_date_index = -1
                        # Search for Value Date starting from index 1 (to catch shifted rows)
                        for idx in range(1, len(row)):
                            # Check if it looks like a date and is NOT the first column (unless row length is small)
                            if self.date_pattern.match(str(row[idx]).strip()):
                                val_date_index = idx
                                break
                        
                        # if "UPI" in str(row):
                        #    print(f"Row: {row}, ValDateIdx: {val_date_index}")
                        
                        if val_date_index != -1:
                            # We found the Value Date anchor.
                            
                            # Check if row[0] is a valid Txn Date
                            first_col = str(row[0]).strip()
                            if self.date_pattern.match(first_col):
                                txn_date = first_col
                                start_narration_idx = 1
                            else:
                                # Row 0 is NOT a date, but we found a Value Date later.
                                # This implies a shifted row (Txn Date missing/merged).
                                # We'll use Value Date as Txn Date
                                txn_date = row[val_date_index]
                                start_narration_idx = 0
                            
                            # The column immediately before Value Date is CANDIDATE for Chq/Ref No
                            # But if start_narration_idx == val_date_index, then we have no narration/chq columns?
                            # e.g. [ValDt, ...] -> unlikely if we search from range 1
                            
                            if val_date_index > start_narration_idx:
                                candidate_chq = str(row[val_date_index - 1]).strip()
                            else:
                                candidate_chq = ""
                            
                            # Validate Candidate
                            is_valid_chq = False
                            if re.match(r'^0000\d+', candidate_chq):
                                is_valid_chq = True
                            elif candidate_chq.isdigit() and len(candidate_chq) >= 3:
                                is_valid_chq = True
                            elif len(candidate_chq) > 6 and sum(c.isdigit() for c in candidate_chq) > len(candidate_chq) / 2:
                                is_valid_chq = True
                                
                            if is_valid_chq:
                                chq_ref = candidate_chq
                                # Everything before is Narration
                                narration_parts = row[start_narration_idx : val_date_index - 1]
                                
                                # HEAL SPLIT CHQ/REF:
                                if narration_parts:
                                    last_part = str(narration_parts[-1]).strip()
                                    if last_part.isdigit() and chq_ref.isdigit():
                                        combined = last_part + chq_ref
                                        if len(combined) > 10:
                                            chq_ref = combined
                                            narration_parts.pop()
                            else:
                                # It's part of Narration
                                chq_ref = ""
                                narration_parts = row[start_narration_idx : val_date_index]
                                
                            narration = " ".join([str(p).strip() for p in narration_parts])
                            
                            # Regex Repair for Merged Narration/Chq
                            if not chq_ref or len(chq_ref) < 5:
                                match = re.search(r'\s(0000\d{9,})$', narration)
                                if match:
                                    chq_ref = match.group(1)
                                    narration = narration[:match.start()].strip()
                            
                            # Now handle the amounts (Withdrawal, Deposit, Closing)
                            remaining = row[val_date_index + 1 :]
                            
                            if len(remaining) == 3:
                                withdrawal, deposit, balance = remaining[0], remaining[1], remaining[2]
                            elif len(remaining) > 3:
                                withdrawal = remaining[0]
                                deposit = remaining[1]
                                balance = remaining[-1]
                            else:
                                while len(remaining) < 3: remaining.append("0")
                                withdrawal, deposit, balance = remaining[0], remaining[1], remaining[2]

                            # Reconstruct the row
                            row = [txn_date, narration, chq_ref, row[val_date_index], withdrawal, deposit, balance]
                        
                        # Fallback: If no Value Date found (maybe it's empty?), use standard logic or existing row
                        # But if len(row) > 7 and we didn't find Value Date, we might have issues.
                        # For now, let the standard flow handle it or the previous 9-col fix (which we replaced).
                        
                        first_cell = str(row[0]).strip()
                        if self.date_pattern.match(first_cell):
                            # Process the PREVIOUS row before starting a new one
                            if last_row is not None:
                                # Check if it was the very last row of previous page logic? 
                                # User code does normalize_last_page only at end or specific condition
                                # But standard normalize for every row transition
                                
                                # Check length condition from user code
                                if len(last_row) == 8: # User code specific
                                     last_row, prev_balance = self.normalize_last_page(last_row, prev_balance)
                                else:
                                     last_row, prev_balance = self.normalize_balance(last_row, prev_balance)
                                
                                all_rows.append(last_row)
                                
                            last_row = row
                        else:
                            # Append narration
                            if last_row is not None:
                                if len(row) > 1 and row[1].strip():
                                    last_row[1] = str(last_row[1]) + " " + str(row[1]).strip()
                                if len(row) > 2 and row[2].strip():
                                    last_row[2] = str(last_row[2]) + "" + str(row[2]).strip()

        # Handle the very last row
        if last_row is not None:
            if len(last_row) > 7:
                 last_row, prev_balance = self.normalize_last_page(last_row, prev_balance)
            else:
                 last_row, prev_balance = self.normalize_balance(last_row, prev_balance)
            all_rows.append(last_row)

        if all_rows:
            # Post-processing
            # Clean Narration and Chq/Ref as per user code
            for row in all_rows:
                if len(row) > 1:
                    row[1] = str(row[1]).split("STATEMENT SUMMARY")[0]
                if len(row) > 2:
                    match = re.search(r"\d+(?=Dr)", str(row[2]))
                    if match:
                        row[2] = match.group()

            df_statement = pd.DataFrame(all_rows, columns=columns)
            
            # Extract metadata from first page
            metadata = {}
            with pdfplumber.open(pdf_path) as pdf:
                 if len(pdf.pages) > 0:
                     first_text = pdf.pages[0].extract_text()
                     metadata = self.extract_metadata(first_text)

            df_metadata = pd.DataFrame([metadata]) # Single row dataframe

            if output_path is None:
                output_path = os.path.splitext(pdf_path)[0] + ".xlsx"
                
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                df_statement.to_excel(writer, sheet_name='Statement', index=False)
                df_metadata.to_excel(writer, sheet_name='Details', index=False)
                
            return output_path
        else:
            raise Exception("No valid data extracted")

def parse_hdfc(pdf_path, progress_callback=None):
    parser = HDFCParser()
    return parser.parse(pdf_path, output_path=None, progress_callback=progress_callback)
