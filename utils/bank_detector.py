"""
Bank Detector Module for BankZip
Automatically detects bank from PDF content
"""

import pdfplumber
import re
from pathlib import Path

class BankDetector:
    """Automatically detect bank from PDF content"""
    
    # Bank detection patterns (keywords and regex patterns)
    BANK_PATTERNS = {
        "HDFC": [
            r"HDFC\s+Bank",
            r"HDFC\s+Ltd",
            r"Housing\s+Development\s+Finance",
            "www.hdfcbank.com"
        ],
        "ICICI": [
            r"ICICI\s+Bank",
            r"ICICI\s+Bank\s+Limited",
            "www.icicibank.com"
        ],
        "SBI": [
            r"State\s+Bank\s+of\s+India",
            r"SBI",
            "www.sbi.co.in",
            r"State\s+Bank"
        ],
        "Axis": [
            r"Axis\s+Bank",
            "www.axisbank.com"
        ],
        "Kotak": [
            r"Kotak\s+Mahindra\s+Bank",
            r"Kotak\s+Bank",
            "www.kotak.com"
        ],
        "IDFC": [
            r"IDFC\s+First\s+Bank",
            r"IDFC\s+Bank",
            "www.idfcfirstbank.com"
        ],
        "Bank of Maharashtra": [
            r"Bank\s+of\s+Maharashtra",
            r"Maharashtra\s+Bank",
            "www.bankofmaharashtra.in"
        ],
        "Federal": [
            r"Federal\s+Bank",
            "www.federalbank.co.in"
        ],
        "Equitas": [
            r"Equitas\s+Small\s+Finance\s+Bank",
            r"Equitas\s+Bank",
            "www.equitasbank.com"
        ],
        "PNB": [
            r"Punjab\s+National\s+Bank",
            r"PNB",
            "www.pnbindia.in"
        ],
        "Fino": [
            r"Fino\s+Payments\s+Bank",
            r"Fino\s+Bank",
            "www.finobank.com"
        ],
        "Slice": [
            r"Slice",
            r"Fi\s+Money",
            "www.sliceit.com"
        ],
        "Indian Post Payment Bank": [
            r"India\s+Post\s+Payments\s+Bank",
            r"IPPB",
            "www.ippbonline.com"
        ],
        "KVB": [
            r"Karur\s+Vysya\s+Bank",
            r"KVB",
            "www.kvb.co.in"
        ],
        "Indian Bank": [
            r"Indian\s+Bank",
            "www.indianbank.in"
        ],
        "Canara": [
            r"Canara\s+Bank",
            "www.canarabank.com"
        ],
        "Bandhan": [
            r"Bandhan\s+Bank",
            "www.bandhanbank.com"
        ]
    }
    
    def detect_bank(self, pdf_path, max_pages=2):
        """
        Detect bank from PDF content
        
        Args:
            pdf_path: Path to PDF file
            max_pages: Number of pages to analyze (default: 2)
        
        Returns:
            dict: {
                "bank": detected bank name or None,
                "confidence": confidence score (0-100),
                "matches": list of matched patterns
            }
        """
        try:
            with pdfplumber.open(pdf_path) as pdf:
                # Extract text from first few pages
                text = ""
                for i, page in enumerate(pdf.pages[:max_pages]):
                    text += page.extract_text() or ""
                
                # Detect bank
                return self._analyze_text(text)
        
        except Exception as e:
            return {
                "bank": None,
                "confidence": 0,
                "matches": [],
                "error": str(e)
            }
    
    def _analyze_text(self, text):
        """Analyze text and detect bank"""
        results = {}
        
        # Check each bank's patterns
        for bank, patterns in self.BANK_PATTERNS.items():
            matches = []
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    matches.append(pattern)
            
            if matches:
                # Calculate confidence based on number of matches
                confidence = min(100, len(matches) * 30)
                results[bank] = {
                    "matches": matches,
                    "confidence": confidence
                }
        
        # Return bank with highest confidence
        if results:
            best_bank = max(results.items(), key=lambda x: x[1]["confidence"])
            return {
                "bank": best_bank[0],
                "confidence": best_bank[1]["confidence"],
                "matches": best_bank[1]["matches"]
            }
        
        return {
            "bank": None,
            "confidence": 0,
            "matches": []
        }
    
    def detect_from_text(self, text):
        """Detect bank from extracted text (for already opened PDFs)"""
        return self._analyze_text(text)

# Global instance
_bank_detector = None

def get_bank_detector():
    """Get or create global bank detector instance"""
    global _bank_detector
    if _bank_detector is None:
        _bank_detector = BankDetector()
    return _bank_detector
