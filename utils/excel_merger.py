import pandas as pd
import os
from openpyxl import load_workbook

def merge_excel_files(file_paths, output_path):
    """
    Merges multiple Excel files into a single workbook.
    Each source file becomes a separate sheet in the output.
    
    Args:
        file_paths: List of Excel file paths to merge
        output_path: Path for the merged output file
    
    Returns:
        output_path on success
    """
    if not file_paths:
        raise ValueError("No files provided for merging")
    
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        for i, file_path in enumerate(file_paths):
            if not os.path.exists(file_path):
                continue
                
            try:
                # Read all sheets from the source file
                xl_file = pd.ExcelFile(file_path)
                
                for sheet_name in xl_file.sheet_names:
                    df = pd.read_excel(file_path, sheet_name=sheet_name)
                    
                    # Create unique sheet name
                    base_name = os.path.splitext(os.path.basename(file_path))[0]
                    if len(xl_file.sheet_names) > 1:
                        # Multiple sheets in source
                        new_sheet_name = f"{base_name}_{sheet_name}"
                    else:
                        # Single sheet
                        new_sheet_name = base_name
                    
                    # Truncate to Excel's 31 char limit
                    new_sheet_name = new_sheet_name[:31]
                    
                    # Handle duplicate names
                    counter = 1
                    original_name = new_sheet_name
                    while new_sheet_name in writer.sheets:
                        new_sheet_name = f"{original_name[:28]}_{counter}"
                        counter += 1
                    
                    df.to_excel(writer, sheet_name=new_sheet_name, index=False)
                    
            except Exception as e:
                print(f"Error processing {file_path}: {e}")
                continue
    
    return output_path

def merge_statements_to_single_sheet(file_paths, output_path):
    """
    Merges all 'Statement' sheets from multiple Excel files into a single consolidated sheet.
    
    Args:
        file_paths: List of Excel file paths to merge
        output_path: Path for the merged output file
    
    Returns:
        output_path on success
    """
    if not file_paths:
        raise ValueError("No files provided for merging")
    
    all_statements = []
    
    for file_path in file_paths:
        if not os.path.exists(file_path):
            continue
            
        try:
            # Try to read 'Statement' sheet
            df = pd.read_excel(file_path, sheet_name='Statement')
            all_statements.append(df)
        except Exception as e:
            # If no 'Statement' sheet, try first sheet
            try:
                df = pd.read_excel(file_path, sheet_name=0)
                all_statements.append(df)
            except:
                print(f"Error processing {file_path}: {e}")
                continue
    
    if not all_statements:
        raise ValueError("No valid statement data found in provided files")
    
    # Concatenate all dataframes
    merged_df = pd.concat(all_statements, ignore_index=True)
    
    # Write to output
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        merged_df.to_excel(writer, sheet_name='Merged_Statements', index=False)
    
    return output_path
