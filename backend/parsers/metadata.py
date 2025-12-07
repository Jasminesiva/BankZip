import re

class MetadataExtractor:
    def __init__(self):
        # Common patterns. We can add bank-specific overrides if needed.
        self.patterns = {
            'Account No': [
                r"Account\s*No\s*[:\.-]?\s*(\d+)",
                r"A/c\s*No\s*[:\.-]?\s*(\d+)",
                r"Account\s*Number\s*[:\.-]?\s*(\d+)"
            ],
            'IFSC': [
                r"IFSC\s*[:\.-]?\s*([A-Z0-9]+)",
                r"IFSC\s*Code\s*[:\.-]?\s*([A-Z0-9]+)"
            ],
            'MICR': [
                r"MICR\s*[:\.-]?\s*(\d+)",
                r"MICR\s*Code\s*[:\.-]?\s*(\d+)"
            ],
            'Cust ID': [
                r"Cust\s*ID\s*[:\.-]?\s*(\d+)",
                r"Customer\s*ID\s*[:\.-]?\s*(\d+)",
                r"CIF\s*No\s*[:\.-]?\s*(\d+)"
            ],
            'Branch': [
                r"Branch\s*[:\.-]?\s*([A-Za-z\s]+)",
                r"Branch\s*Name\s*[:\.-]?\s*([A-Za-z\s]+)"
            ],
            'Currency': [
                 r"Currency\s*[:\.-]?\s*([A-Z]+)"
            ],
            'Statement Period': [
                r"Statement\s*Period\s*[:\.-]?\s*(\d{2}[/-]\d{2}[/-]\d{4}\s*to\s*\d{2}[/-]\d{2}[/-]\d{4})",
                r"Period\s*[:\.-]?\s*(\d{2}[/-]\d{2}[/-]\d{4}\s*to\s*\d{2}[/-]\d{2}[/-]\d{4})"
            ]
        }

    def extract(self, text):
        metadata = {}
        text_lines = text.split('\n')
        
        # Simple Key-Value extraction
        for key, regex_list in self.patterns.items():
            for pattern in regex_list:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    metadata[key] = match.group(1).strip()
                    break
            if key not in metadata:
                 metadata[key] = ""
                 
        return metadata
