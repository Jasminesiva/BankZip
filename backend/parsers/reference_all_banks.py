import os
import re
import camelot
import pandas as pd
from PyPDF2 import PdfReader
import logging
import re

logging.basicConfig(
    level = logging.INFO,
    filename = 'all_banks.log',
    filemode='w',
    format='%(asctime)s - %(levelname)s - %(name)s - %(message)s',
    datefmt = '%D - %m - %Y %H %M %S'
)


class ProcessAllBanks:
    def __init__(self,input_dir='input',output_dir="output"):
        self.current_dir = os.path.dirname(os.path.abspath(__file__))
        self.input_dir = os.path.join(self.current_dir,input_dir)
        self.output_dir = os.path.join(self.current_dir,output_dir)
        os.makedirs(self.output_dir, exist_ok=True)
        # self.federal_date_pattern_or_equitas_small_finance_bank = re.compile(r"\d{2}-[A-Za-z]{3}-\d{2}")
        # self.pnb_date_pattern = re.compile(r"\d{2}-\d{2}-\d{2}")
        # self.fino_date_pattern = re.compile(r"\d{2}/\d{2}/\d{4}")
        # self.utkarsh_or_kvb_datepattern = re.compile(r"\d{2}-[A-Za-z]{3}-\d{4}")
        # self.nsdl_bank_patterns = re.compile(r"\d{2} [A-Za-z]{3} \d{4}")
        
        # self.slice_statemet = re.compile(r"\d{2}\s+[A-Za-z]{3}\s+'?\d{2}")

        self.federal_date_pattern_or_equitas_small_finance_bank = re.compile(r"^\d{2}-[A-Za-z]{3}-\d{2}$")
        self.pnb_date_pattern = re.compile(r"^\d{2}-\d{2}-\d{2}$")
        self.fino_date_pattern = re.compile(r"^\d{2}/\d{2}/\d{4}$")
        # self.nsdl_bank_patterns = re.compile(r"^\d{2} [A-Za-z]{3} \d{4}$")
        self.slice_statemet = re.compile(r"^\d{2}\s+[A-Za-z]{3}\s+'?\d{2}$")
        # self.utkarsh_or_kvb_datepattern = re.compile(r"^\d{2}-[A-Za-z]{3}-\d{4}$")

        
    

    def process_file(self,pdf_file):
        logging.info(f"Processing file: {pdf_file}")
        reader = PdfReader(pdf_file)
        total_pages = len(reader.pages)
        last_row = None
        all_rows = []
        columns =None
        # check_one = 0
        self.check_one = 0
        try:
            for num in range(1, total_pages+1):
                if self.check_one == 1:
                    logging.error("Couldn't Scan the Data Exactly!!")
                    print("Couldn't Scan the Data Exactly!!")
                    break
                print(num)
                logging.info(f"processing file - {pdf_file} and page - {num}")
                try:
                    tables = camelot.read_pdf(pdf_file, pages=str(num), flavor="lattice")
                    if not tables:
                        tables = camelot.read_pdf(pdf_file, pages=str(num), flavor="stream")
                except Exception:
                    tables = []
                if not tables:
                    logging.warning(f"No tables found for {pdf_file} on page {num}")
                    print("no tables found")
                    continue
                print("tables",tables)
                print(len(tables))
                for table in tables:
                    # print("here-------------------------------------------------")
                    df = table.df
                    # print(df)
                    for _, row in df.iloc[0:].iterrows():
                        # print()
                        row_list = row.tolist()
                        print("--------------------------------")
                        # print(row_list)
                        
                        if "Date" in row_list[0] or "Txn Date" in row_list[0] or 'DATE' in row_list[0]:
                            if not columns: 
                                columns = row_list
                                print("columnssssssssssssssssssssss",columns)
                                # for i,j in enumerate(columns):
                                #     if j == '':
                                #         columns.pop(i)
                                columns = list(filter(lambda x: x != '', columns))
                                print("&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&")
                                print(columns)
                                if columns == ['Tran Date', 'Withdrawal', 'Deposit', 'Balance', 'Alpha CHQ. NO.', 'Narration']:
                                    columns = ['Tran Date', 'Withdrawal', 'Deposit', 'Balance', 'Alpha','CHQ.NO.', 'Narration']
                                elif columns == ['Date', 'Withdrawal', 'Deposit', 'Balance', 'Alpha CHQ. NO.', 'Narration']:
                                    columns = ['Date', 'Withdrawal', 'Deposit', 'Balance', 'Alpha','CHQ.NO.', 'Narration']
                                elif columns == ['DATE\nTRAN ID\nTRANSACTION PARTICULARS\nWITHDRAWAL\nDEPOSIT\nBALANCE']:
                                    columns = ['DATE','TRAN ID','TRANSACTION PARTICULARS','WITHDRAWAL','DEPOSIT','BALANCE','']  #for indianpostpayment bank
                                elif columns == ['Txn Date', 'Balance(in Rs.) \nValue Date \nReference No. \nDescription \nDebits \nCredits']:
                                    columns = ['Txn Date', 'Value Date','Reference No','Description','Debits','Credits','Balance']
                                print("columnssssssssssssssssssssss",columns)
                            continue
                        date_string = str(row_list[0]).strip()
                        # print(date_string)
                        # if re.match(self.nsdl_bank_patterns,date_string) or re.match(self.federal_date_pattern_or_equitas_small_finance_bank, date_string) or re.match(self.pnb_date_pattern,date_string) or re.match(self.fino_date_pattern,date_string) or re.match(self.slice_statemet, date_string):
                        if (
                            # (self.nsdl_bank_patterns and re.match(self.nsdl_bank_patterns, date_string)) or
                            (self.federal_date_pattern_or_equitas_small_finance_bank and re.match(self.federal_date_pattern_or_equitas_small_finance_bank, date_string)) or
                            (self.pnb_date_pattern and re.match(self.pnb_date_pattern, date_string)) or
                            (self.fino_date_pattern and re.match(self.fino_date_pattern, date_string)) or
                            (self.slice_statemet and re.match(self.slice_statemet, date_string)) 
                            # (self.utkarsh_or_kvb_datepattern and re.match(self.utkarsh_or_kvb_datepattern, date_string))
                        ):

                            if last_row is not None:
                                print("last_row",last_row)
                                all_rows.append(last_row)
                            last_row = row_list
                        elif date_string == 'Opening Balance' or date_string == "0.00":
                            continue
                        else:
                            if last_row is not None:
                                # if str(row_list[1]).strip():
                                #     last_row[1] += row_list[1]
                                if str(row_list[1]).strip() == 'Grand Total' or str(row_list[0]).strip()=='Page Total' or str(row_list[0]).strip()=='Grand' or str(row_list[0]).strip()=='Transaction Codes in your account statement' or str(row_list[0]).strip() == 'OPENING BALANCE' or str(row_list[2]).strip()=='ACCOUNT SUMMARY' or "Generated on" in str(row_list[0].strip()) or "Need help?" in str(row_list[0].strip()):
                                    continue
                                elif str(row_list[1]).strip()=='******************* END OF REPORT *******************' or 'END OF REPORT' in str(row_list[1]):
                                    break #for indian post payments bank
                                for i,j in enumerate(row_list):
                                    if str(row_list[i]).strip():
                                        last_row[i] += row_list[i]
                        if columns and len(row_list) != len(columns):
                            self.check_one = 1
            if last_row is not None:
                print("last_________________________rowwwwwww",last_row)
                if last_row[1] != "Grand Total":
                    print(last_row)
                    all_rows.append(last_row)
            # print(all_rows)
            if all_rows:
                print("heredevvvvvvvvv_______________________________________")
                final_df = pd.DataFrame(all_rows,columns=columns)
                print(final_df.iloc[0:10])
                # output_file = os.path.join(self.output_dir,os.path.basename(pdf_file).replace(".pdf",".xlsx"))
                base = os.path.splitext(os.path.basename(pdf_file))[0] 
                output_file = os.path.join(self.output_dir, base + ".xlsx")
                final_df.to_excel(output_file,index=False)
                print(f"Saved: {output_file}")
                logging.info(f"Saved as excel: {output_file}")
            else:
                print(f"no valid data extracted from {pdf_file}")
        except Exception as e:
            print(e)
    

    def process_all_files(self):
        print("check")
        for file_name in os.listdir(self.input_dir):
            if file_name.lower().endswith(".pdf"):
                pdf_path = os.path.join(self.input_dir, file_name)
                print(pdf_path)
                self.process_file(pdf_path)



if __name__ == "__main__":
    p = ProcessAllBanks()
    p.process_all_files()
