"""
Error Logger Module for BankZip
Provides detailed error logging with rotation and structured error reporting
"""

import os
import sys
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
import traceback

class ErrorLogger:
    """Handles error logging with rotation and structured error reporting"""
    
    def __init__(self, log_dir="logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        
        # Setup logger
        self.logger = logging.getLogger("BankZip")
        self.logger.setLevel(logging.DEBUG)
        
        # Create log file with date
        today = datetime.now().strftime("%Y%m%d")
        log_file = self.log_dir / f"error_{today}.log"
        
        # File handler
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.ERROR)
        
        # Console handler for debugging
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.WARNING)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # Add handlers
        if not self.logger.handlers:
            self.logger.addHandler(file_handler)
            self.logger.addHandler(console_handler)
        
        # Rotate old logs
        self.rotate_logs()
    
    def rotate_logs(self, days_to_keep=30):
        """Remove log files older than specified days"""
        cutoff_date = datetime.now() - timedelta(days=days_to_keep)
        
        for log_file in self.log_dir.glob("error_*.log"):
            try:
                # Extract date from filename
                date_str = log_file.stem.replace("error_", "")
                file_date = datetime.strptime(date_str, "%Y%m%d")
                
                if file_date < cutoff_date:
                    log_file.unlink()
                    self.logger.info(f"Rotated old log: {log_file.name}")
            except Exception as e:
                # Skip files that don't match pattern
                pass
    
    def log_error(self, error_type, message, file_path=None, bank=None, exception=None):
        """
        Log a detailed error with context
        
        Args:
            error_type: Type of error (e.g., "ParseError", "FileNotFound")
            message: Human-readable error message
            file_path: Path to file that caused error
            bank: Bank name being processed
            exception: Original exception object
        
        Returns:
            dict: Structured error object
        """
        error_data = {
            "timestamp": datetime.now().isoformat(),
            "type": error_type,
            "message": message,
            "file": str(file_path) if file_path else None,
            "bank": bank,
            "traceback": None
        }
        
        # Add traceback if exception provided
        if exception:
            error_data["traceback"] = traceback.format_exc()
            error_data["exception_type"] = type(exception).__name__
            error_data["exception_message"] = str(exception)
        
        # Log to file
        log_message = f"[{error_type}] {message}"
        if file_path:
            log_message += f" | File: {file_path}"
        if bank:
            log_message += f" | Bank: {bank}"
        
        self.logger.error(log_message)
        
        if error_data["traceback"]:
            self.logger.debug(error_data["traceback"])
        
        return error_data
    
    def get_user_friendly_message(self, error_data):
        """
        Convert error data to user-friendly message with suggestions
        
        Returns:
            dict: {title, message, causes, actions}
        """
        error_type = error_data.get("type", "Unknown")
        file_name = Path(error_data.get("file", "Unknown")).name if error_data.get("file") else "Unknown"
        
        # Define user-friendly messages
        messages = {
            "FileNotFound": {
                "title": "File Not Found",
                "message": f"Could not find the file: {file_name}",
                "causes": [
                    "File was moved or deleted",
                    "File path is incorrect",
                    "Network drive disconnected"
                ],
                "actions": ["Check file location", "Browse for file again"]
            },
            "ParseError": {
                "title": "Conversion Failed",
                "message": f"Unable to extract data from: {file_name}",
                "causes": [
                    "PDF is password protected",
                    "PDF is scanned (try enabling OCR)",
                    "Unsupported statement format",
                    "Corrupted PDF file"
                ],
                "actions": ["Enable OCR", "Try different bank", "Check PDF file"]
            },
            "NoDataExtracted": {
                "title": "No Data Found",
                "message": f"No transaction data found in: {file_name}",
                "causes": [
                    "Empty statement",
                    "Incorrect bank selected",
                    "Scanned PDF without OCR"
                ],
                "actions": ["Verify bank selection", "Enable OCR", "Check PDF content"]
            },
            "PermissionError": {
                "title": "Permission Denied",
                "message": f"Cannot access file: {file_name}",
                "causes": [
                    "File is open in another program",
                    "Insufficient permissions",
                    "File is read-only"
                ],
                "actions": ["Close file in other programs", "Check file permissions"]
            },
            "LicenseError": {
                "title": "License Issue",
                "message": "License validation failed",
                "causes": [
                    "Trial period expired",
                    "Invalid license key",
                    "License file corrupted"
                ],
                "actions": ["Enter valid license key", "Contact support"]
            }
        }
        
        # Return specific message or generic
        return messages.get(error_type, {
            "title": "Error Occurred",
            "message": error_data.get("message", "An unexpected error occurred"),
            "causes": ["Unknown error"],
            "actions": ["Retry", "Contact support"]
        })
    
    def export_error_report(self, output_path=None):
        """Export recent errors to JSON file"""
        if not output_path:
            output_path = self.log_dir / f"error_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        # Read today's log file
        today = datetime.now().strftime("%Y%m%d")
        log_file = self.log_dir / f"error_{today}.log"
        
        if log_file.exists():
            with open(log_file, 'r', encoding='utf-8') as f:
                log_content = f.read()
            
            report = {
                "generated": datetime.now().isoformat(),
                "log_file": str(log_file),
                "content": log_content
            }
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2)
            
            return str(output_path)
        
        return None

# Global error logger instance
_error_logger = None

def get_error_logger():
    """Get or create global error logger instance"""
    global _error_logger
    if _error_logger is None:
        _error_logger = ErrorLogger()
    return _error_logger
