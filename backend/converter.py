import time
import os

def convert(path, bank_name, progress_callback):
    """
    Converts PDF(s) to Excel.
    path: str - Path to file or folder
    bank_name: str - Name of the bank parser to use
    progress_callback: func - Callback to update progress (0.0 to 1.0) and status text
    """
    
    files_to_process = []
    if os.path.isfile(path):
        files_to_process.append(path)
    elif os.path.isdir(path):
        for root, dirs, files in os.walk(path):
            for file in files:
                if file.lower().endswith(".pdf"):
                    files_to_process.append(os.path.join(root, file))
    
    total_files = len(files_to_process)
    if total_files == 0:
        raise Exception("No PDF files found.")

    progress_callback(0.1, "Starting conversion...")
    
    # Placeholder for actual logic
    # Here we would import the specific bank parser based on bank_name
    # and run the extraction.
    
    # Import parsers
    from backend.parsers import hdfc
    from backend.parsers import generic_lattice
    from backend.parsers import idfc
    from backend.parsers import icici
    from backend.parsers import maharashtra

    results = []
    for i, file in enumerate(files_to_process):
        progress_callback((i / total_files), f"Processing {os.path.basename(file)}...")
        
        try:
            output_file = None
            if bank_name == "HDFC":
                def file_progress_callback(internal_progress, message):
                    global_progress = (i / total_files) + (internal_progress * (1 / total_files))
                    if global_progress > ((i + 1) / total_files):
                         global_progress = ((i + 1) / total_files)
                    progress_callback(global_progress, f"[{i+1}/{total_files}] {os.path.basename(file)}: {message}")

                output_file = hdfc.parse_hdfc(file, progress_callback=file_progress_callback)
            
            elif bank_name == "IDFC":
                output_file = idfc.parse_idfc(file, progress_callback=lambda p, m: None)
            elif bank_name == "ICICI":
                output_file = icici.parse_icici(file, progress_callback=lambda p, m: None)
            elif bank_name == "Bank of Maharashtra":
                output_file = maharashtra.parse_maharashtra(file, progress_callback=lambda p, m: None)
            
            elif bank_name in ["Federal", "Equitas", "PNB", "Fino", "Slice", "Indian Post Payment Bank", 
                               "SBI", "Axis", "Kotak", "KVB", "Indian Bank", "Canara", "Bandhan"]:
                output_file = generic_lattice.parse_with_pdfplumber(file, bank_name)
            
            else:
                # Fallback for other banks or dummy
                output_file = os.path.splitext(file)[0] + ".xlsx"
                import pandas as pd
                df = pd.DataFrame({'Status': ['Converted'], 'Source': [os.path.basename(file)]})
                df.to_excel(output_file, index=False)
            
            results.append(f"Success: {output_file}")
            print(f"Generated: {output_file}") # Console log
                
        except Exception as e:
            error_msg = f"Error converting {os.path.basename(file)}: {str(e)}"
            print(error_msg)
            results.append(error_msg)
            # Continue to next file
        
    progress_callback(1.0, "Done!")
    return results
