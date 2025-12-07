#!/usr/bin/env python3
"""
Admin License Key Generator for BankZip
Usage: python admin_keygen.py <email> [expiry_date]
Example: python admin_keygen.py user@example.com 2026-12-31
"""

import hmac
import json
import base64
import hashlib
import sys
from datetime import datetime

SECRET_KEY = b"SIVAPRAKASH_BANKZIP_SECRET_2025_SECURE"

def generate_license_key(email, expiry=None):
    """
    Generates a signed license key.
    
    Args:
        email: User's email address
        expiry: Optional expiry date in YYYY-MM-DD format (None for lifetime)
    
    Returns:
        License key string in format: payload_b64.signature_b64
    """
    payload = {"email": email}
    
    if expiry:
        # Validate date format
        try:
            datetime.strptime(expiry, "%Y-%m-%d")
            payload["expiry"] = expiry
        except ValueError:
            raise ValueError("Invalid date format. Use YYYY-MM-DD")
    
    # Encode payload
    payload_json = json.dumps(payload)
    payload_b64 = base64.urlsafe_b64encode(payload_json.encode()).decode()
    
    # Sign payload
    signature = hmac.new(SECRET_KEY, payload_b64.encode(), hashlib.sha256).digest()
    signature_b64 = base64.urlsafe_b64encode(signature).decode()
    
    # Combine
    license_key = f"{payload_b64}.{signature_b64}"
    
    return license_key

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python admin_keygen.py <email> [expiry_date]")
        print("Example: python admin_keygen.py user@example.com 2026-12-31")
        print("         python admin_keygen.py user@example.com  (for lifetime)")
        sys.exit(1)
    
    email = sys.argv[1]
    expiry = sys.argv[2] if len(sys.argv) > 2 else None
    
    try:
        key = generate_license_key(email, expiry)
        
        print("\n" + "="*70)
        print("BankZip License Key Generated Successfully")
        print("="*70)
        print(f"Email: {email}")
        print(f"Expiry: {expiry if expiry else 'Lifetime'}")
        print(f"\nLicense Key:\n{key}")
        print("="*70)
        print("\nProvide this key to the user to activate their license.")
        print("="*70 + "\n")
        
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
