import time
import os
import sys

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.error_logger import get_error_logger

def convert(path, bank_name, progress_callback):
    """
    Converts PDF(s) to Excel with enhanced error handling.
    path: str - Path to file or folder
    bank_name: str - Name of the bank parser to use
    progress_callback: func - Callback to update progress (0.0 to 1.0) and status text
    
    Returns:
        dict: {
            "success": bool,
            "results": list of successful conversions,
            "errors": list of error objects
        }
    """
    error_logger = get_error_logger()
    
    files_to_process = []
    try:
        if os.path.isfile(path):
            files_to_process.append(path)
        elif os.path.isdir(path):
            for root, dirs, files in os.walk(path):
                for file in files:
                    if file.lower().endswith(".pdf"):
                        files_to_process.append(os.path.join(root, file))
    except Exception as e:
        error_data = error_logger.log_error(
            "FileAccessError",
            f"Cannot access path: {path}",
            file_path=path,
            exception=e
        )
        return {
            "success": False,
            "results": [],
            "errors": [error_data]
        }
    
    total_files = len(files_to_process)
    if total_files == 0:
        error_data = error_logger.log_error(
            "NoFilesFound",
            "No PDF files found in the specified location",
            file_path=path
        )
        return {
            "success": False,
            "results": [],
            "errors": [error_data]
        }

    progress_callback(0.1, "Starting conversion...")
    
    # Import parsers
    try:
        from backend.parsers import hdfc
        from backend.parsers import generic_lattice
        from backend.parsers import idfc
        from backend.parsers import icici
        from backend.parsers import maharashtra
    except ImportError as e:
        error_data = error_logger.log_error(
            "ImportError",
            "Failed to load parser modules",
            exception=e
        )
        return {
            "success": False,
            "results": [],
            "errors": [error_data]
        }

    results = []
    errors = []
    
    for i, file in enumerate(files_to_process):
        progress_callback((i / total_files), f"Processing {os.path.basename(file)}...")
        
        try:
            # Check if file exists and is readable
            if not os.path.exists(file):
                error_data = error_logger.log_error(
                    "FileNotFound",
                    f"File not found: {os.path.basename(file)}",
                    file_path=file,
                    bank=bank_name
                )
                errors.append(error_data)
                continue
            
            output_file = None
            
            # Route to appropriate parser with error handling
            try:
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
                    # Unsupported bank
                    error_data = error_logger.log_error(
                        "UnsupportedBank",
                        f"Bank '{bank_name}' is not supported",
                        file_path=file,
                        bank=bank_name
                    )
                    errors.append(error_data)
                    continue
                
                # Verify output was created
                if output_file and os.path.exists(output_file):
                    results.append({
                        "source": file,
                        "output": output_file,
                        "bank": bank_name
                    })
                else:
                    error_data = error_logger.log_error(
                        "NoDataExtracted",
                        f"No data extracted from {os.path.basename(file)}",
                        file_path=file,
                        bank=bank_name
                    )
                    errors.append(error_data)
            
            except PermissionError as e:
                error_data = error_logger.log_error(
                    "PermissionError",
                    f"Permission denied accessing {os.path.basename(file)}",
                    file_path=file,
                    bank=bank_name,
                    exception=e
                )
                errors.append(error_data)
            
            except Exception as e:
                # Generic parse error
                error_data = error_logger.log_error(
                    "ParseError",
                    f"Failed to parse {os.path.basename(file)}: {str(e)}",
                    file_path=file,
                    bank=bank_name,
                    exception=e
                )
                errors.append(error_data)
        
        except Exception as e:
            # Unexpected error
            error_data = error_logger.log_error(
                "UnexpectedError",
                f"Unexpected error processing {os.path.basename(file)}",
                file_path=file,
                bank=bank_name,
                exception=e
            )
            errors.append(error_data)
    
    progress_callback(1.0, "Conversion complete!")
    
    return {
        "success": len(results) > 0,
        "results": results,
        "errors": errors,
        "total_files": total_files,
        "successful": len(results),
        "failed": len(errors)
    }
