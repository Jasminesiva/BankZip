# BankZip - Technical Documentation

## Overview
**BankZip** is a desktop application for converting bank statement PDFs to Excel format with support for 17+ Indian banks. Built with Python, it features a modern GUI, secure licensing, and Excel merging capabilities.

---

## System Architecture

### Technology Stack

#### Core Technologies
- **Language**: Python 3.13
- **GUI Framework**: CustomTkinter (modern, cross-platform)
- **PDF Processing**: pdfplumber (portable, no external dependencies)
- **Data Processing**: pandas, openpyxl
- **Security**: HMAC-SHA256 for license keys
- **Packaging**: PyInstaller (single-file executable)

#### Key Libraries
```
customtkinter >= 5.0.0    # Modern UI components
pdfplumber >= 0.9.0       # PDF text/table extraction
pandas >= 2.0.0           # Data manipulation
openpyxl >= 3.1.0         # Excel file handling
```

---

## Application Structure

```
BankZip/
├── main.py                      # Application entry point
├── build.py                     # PyInstaller build script
├── admin_keygen.py              # License key generator (admin)
├── LICENSE.txt                  # EULA and legal terms
├── ACCESSIBILITY.md             # WCAG compliance documentation
│
├── backend/
│   ├── converter.py             # Main conversion orchestrator
│   └── parsers/
│       ├── hdfc.py              # HDFC-specific parser
│       ├── icici.py             # ICICI-specific parser
│       ├── idfc.py              # IDFC-specific parser
│       ├── maharashtra.py       # Bank of Maharashtra parser
│       ├── generic_lattice.py   # Generic parser (10+ banks)
│       └── metadata.py          # Metadata extraction utility
│
├── gui/
│   └── app.py                   # Main GUI application
│
└── utils/
    ├── license.py               # License validation & trial logic
    ├── version.py               # Version and copyright info
    ├── excel_merger.py          # Excel file merging utilities
    └── accessibility.py         # Tooltip and accessibility helpers
```

---

## Core Components

### 1. PDF Parsing Engine

#### Strategy Pattern
Each bank has a dedicated parser implementing bank-specific extraction logic:

**Generic Lattice Parser** (`generic_lattice.py`)
- Supports: SBI, Axis, Federal, Equitas, PNB, Fino, Slice, KVB, Indian Bank, Canara, Bandhan, Kotak
- Uses: `pdfplumber` lattice table extraction
- Crop areas: Dynamically adjusted per bank

**Specialized Parsers**
- **HDFC**: Custom row merging, multi-page handling
- **ICICI**: Column merge detection, row modification
- **IDFC**: Stream-based extraction with specific crop areas
- **Bank of Maharashtra**: Account info extraction, row merging

#### Metadata Extraction
- Regex-based pattern matching for:
  - Account Number
  - IFSC Code
  - MICR Code
  - Customer ID
  - Branch Name
  - Statement Period
  - Currency

### 2. License Management System

#### Security Model
- **Algorithm**: HMAC-SHA256 signed payloads
- **Format**: `base64(payload).base64(signature)`
- **Payload**: JSON with email, optional expiry date
- **Secret Key**: `SIVAPRAKASH_BANKZIP_SECRET_2025_SECURE`

#### Trial System
- **Limit**: 5 conversions
- **Storage**: `.trial_info` (JSON file)
- **Tracking**: Conversion count, first use timestamp

#### License Validation Flow
```python
1. Check for license.key file
2. Parse and verify HMAC signature
3. Validate expiry date (if present)
4. Fall back to trial if no valid license
5. Block if trial expired
```

### 3. Excel Merger

#### Two Merge Modes

**Separate Sheets Mode**
- Each input Excel → Separate sheet in output
- Preserves all source sheets
- Handles duplicate sheet names
- Sheet name limit: 31 characters (Excel constraint)

**Consolidated Mode**
- Merges all "Statement" sheets → Single sheet
- Falls back to first sheet if no "Statement" sheet
- Uses `pandas.concat()` with `ignore_index=True`
- Output sheet: "Merged_Statements"

---

## GUI Architecture

### Design Pattern: Tabbed Interface

#### Tab 1: PDF Converter
- Bank selection dropdown (17 banks)
- File/Folder selection (radio buttons)
- Browse button with file dialog
- Convert button
- Progress bar with status label

#### Tab 2: Excel Merger
- File list (CTkTextbox, 80px height)
- Add Files / Clear List buttons
- Merge mode selection (radio buttons)
- Merge button (green, prominent)
- Status label

#### Footer
- License key entry button (if unlicensed)
- Proprietor email (center)
- About button (right)

### Accessibility Features (WCAG 2.1 Partial)

**Keyboard Shortcuts**
- `Ctrl+O` - Browse files
- `Ctrl+C` - PDF Converter tab
- `Ctrl+M` - Excel Merger tab
- `F1` - About dialog
- `Ctrl+L` - License entry

**Tooltips**
- Hover-based help text
- Implemented via custom `ToolTip` class
- 500ms delay, auto-hide on leave

---

## Data Flow

### PDF to Excel Conversion

```
1. User selects bank + PDF file(s)
2. converter.convert() orchestrates:
   ├─ Identifies bank type
   ├─ Routes to appropriate parser
   └─ Handles batch processing (multiprocessing)
3. Parser extracts:
   ├─ Transaction data (tables)
   └─ Metadata (regex patterns)
4. Output generation:
   ├─ Sheet 1: "Statement" (transactions)
   └─ Sheet 2: "Details" (metadata)
5. Save as .xlsx (same name as PDF)
```

### Excel Merging

```
1. User adds Excel files to list
2. Selects merge mode
3. excel_merger.merge_excel_files() or
   excel_merger.merge_statements_to_single_sheet()
4. pandas.ExcelWriter creates output
5. User chooses save location
```

---

## Security & Legal

### Intellectual Property
- **Copyright**: © 2025 Sivaprakash A S
- **License Model**: Proprietary Software - EULA
- **Restrictions**: No reverse engineering, redistribution, modification

### Government Compliance
- **FAR 12.212**: Civilian agency use
- **DFARS 227.7202**: Defense agency use
- **Governing Law**: India

### Data Privacy
- **Processing**: 100% local (no cloud/server transmission)
- **Storage**: Files remain on user's computer
- **Collection**: No data collected by proprietor

---

## Performance Characteristics

### Optimization Strategies
1. **Multiprocessing**: Batch PDF conversion uses multiple cores
2. **Lazy Loading**: PDFs processed page-by-page
3. **Memory Management**: Streaming for large files
4. **UI Threading**: Background threads prevent GUI freezing

### Typical Performance
- **Single PDF**: 2-5 seconds (depends on pages)
- **Batch (10 PDFs)**: 10-30 seconds (parallel processing)
- **Excel Merge**: <2 seconds for typical files

---

## Build & Deployment

### PyInstaller Configuration
```python
# build.py
PyInstaller main.py
  --name BankZip
  --onefile
  --windowed
  --icon=icon.ico
  --add-data "LICENSE.txt;."
```

### Output
- **Executable**: `dist/BankZip.exe`
- **Size**: ~150-200 MB (includes Python runtime + dependencies)
- **Platform**: Windows (can be adapted for macOS/Linux)

### Dependencies Bundled
- Python 3.13 runtime
- All pip packages
- CustomTkinter themes
- pdfplumber resources

---

## Version Information

- **Version**: 1.0.0
- **Build Date**: December 2025
- **Proprietor**: Sivaprakash A S
- **Contact**: Sivaprakash.a.s@gmail.com

---

## Supported Banks (17 Total)

1. HDFC Bank
2. ICICI Bank
3. State Bank of India (SBI)
4. Axis Bank
5. Kotak Mahindra Bank
6. IDFC First Bank
7. Bank of Maharashtra
8. Federal Bank
9. Equitas Small Finance Bank
10. Punjab National Bank (PNB)
11. Fino Payments Bank
12. Slice (Fi Money)
13. India Post Payment Bank
14. Karur Vysya Bank (KVB)
15. Indian Bank
16. Canara Bank
17. Bandhan Bank

---

## Future Enhancements (Roadmap)

### Accessibility
- Full screen reader support (ARIA labels)
- High contrast mode
- Customizable font sizes

### Features
- OCR for scanned PDFs
- More bank support
- Cloud backup integration
- Batch scheduling

### Technical
- Database for conversion history
- API for integration
- Plugin architecture for custom parsers

---

## Troubleshooting

### Common Issues

**"Trial Expired"**
- Solution: Enter valid license key or contact proprietor

**"No data extracted"**
- Cause: Unsupported bank format or scanned PDF
- Solution: Verify bank selection, ensure PDF is text-based

**"Permission Denied" during build**
- Cause: BankZip.exe is running
- Solution: Close application before rebuilding

---

## License Key Generation (Admin Only)

```bash
# Generate lifetime license
python admin_keygen.py user@example.com

# Generate time-limited license
python admin_keygen.py user@example.com 2026-12-31
```

Output format:
```
eyJlbWFpbCI6InVzZXJAZXhhbXBsZS5jb20ifQ==.8Zsb-c1dnTA0ksce4twli4Q1UMwRFWkRSY9y0bMO060=
```

---

## Contact & Support

**Proprietor**: Sivaprakash A S  
**Email**: Sivaprakash.a.s@gmail.com  
**License Inquiries**: Same email  
**Technical Support**: Same email

---

*This documentation is current as of December 2025 for BankZip v1.0.0*
