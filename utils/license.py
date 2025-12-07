import hmac
import json
import base64
import hashlib
import os
from datetime import datetime

LICENSE_FILE = "license.key"
TRIAL_FILE = ".trial_info"
MAX_TRIAL_USES = 5
SECRET_KEY = b"SIVAPRAKASH_BANKZIP_SECRET_2025_SECURE" # Change this to something very secret in production!

def parse_license_key(license_key):
    try:
        # Format: payload_b64.signature_b64
        parts = license_key.split(".")
        if len(parts) != 2: return None
        
        payload_b64, signature_b64 = parts[0], parts[1]
        
        # Verify Signature
        expected_sig = hmac.new(SECRET_KEY, payload_b64.encode(), hashlib.sha256).digest()
        actual_sig = base64.urlsafe_b64decode(signature_b64)
        
        # Use constant time compare if available (mitigates timing attacks, though low risk here)
        if not hmac.compare_digest(expected_sig, actual_sig):
            return None
            
        # Decode Payload
        payload_json = base64.urlsafe_b64decode(payload_b64).decode()
        payload = json.loads(payload_json)
        return payload
    except Exception as e:
        return None

def validate_license(key):
    """Validates the provided license key."""
    if not key: return False
    
    payload = parse_license_key(key)
    if not payload: return False
    
    # Check Expiry if present
    if "expiry" in payload:
        try:
            exp_date = datetime.strptime(payload["expiry"], "%Y-%m-%d")
            if datetime.now() > exp_date:
                return False
        except:
            return False # Invalid date format
            
    return True

def check_license():
    """Checks if a valid license file exists."""
    if os.path.exists(LICENSE_FILE):
        with open(LICENSE_FILE, "r") as f:
            key = f.read().strip()
            payload = parse_license_key(key)
            if payload:
                # Provide rich info
                msg = f"Licensed to: {payload.get('email', 'User')}"
                if 'expiry' in payload:
                    msg += f" (Expires: {payload['expiry']})"
                else:
                    msg += " (Lifetime)"
                return {"status": "licensed", "message": msg}
            else:
                # Invalid key file
                pass
    
    return check_trial()

def check_trial():
    """Checks trial status."""
    trial_data = {"uses": 0, "first_use": str(datetime.now())}
    
    if os.path.exists(TRIAL_FILE):
        try:
            with open(TRIAL_FILE, "r") as f:
                trial_data = json.load(f)
        except:
            pass # Corrupt file, reset or block? Let's reset for now
            
    if trial_data["uses"] < MAX_TRIAL_USES:
        return {
            "status": "trial", 
            "message": f"Trial Version ({MAX_TRIAL_USES - trial_data['uses']} uses remaining)",
            "uses_left": MAX_TRIAL_USES - trial_data['uses']
        }
    else:
        return {"status": "expired", "message": "Trial Expired. Please purchase a license."}

def increment_trial_use():
    """Increments the trial usage counter."""
    status = check_license()
    if status["status"] == "licensed":
        return
        
    trial_data = {"uses": 0, "first_use": str(datetime.now())}
    if os.path.exists(TRIAL_FILE):
        try:
            with open(TRIAL_FILE, "r") as f:
                trial_data = json.load(f)
        except:
            pass
            
    trial_data["uses"] += 1
    
    with open(TRIAL_FILE, "w") as f:
        json.dump(trial_data, f)

def save_license(key):
    """Saves the license key to a file."""
    with open(LICENSE_FILE, "w") as f:
        f.write(key)
