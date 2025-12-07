"""
Recent Files Manager for BankZip
Tracks recently converted files for quick access
"""

import json
import os
from datetime import datetime
from pathlib import Path

class RecentFilesManager:
    """Manages recent file conversions"""
    
    def __init__(self, max_files=10, storage_file=".recent_files.json"):
        self.max_files = max_files
        self.storage_file = Path(storage_file)
        self.recent_files = self._load()
    
    def _load(self):
        """Load recent files from storage"""
        if self.storage_file.exists():
            try:
                with open(self.storage_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                return []
        return []
    
    def _save(self):
        """Save recent files to storage"""
        try:
            with open(self.storage_file, 'w', encoding='utf-8') as f:
                json.dump(self.recent_files, f, indent=2)
        except Exception as e:
            print(f"Error saving recent files: {e}")
    
    def add(self, file_path, bank, output_path=None):
        """
        Add a file to recent list
        
        Args:
            file_path: Path to source PDF
            bank: Bank name used for conversion
            output_path: Path to output Excel file
        """
        # Create entry
        entry = {
            "file_path": str(file_path),
            "bank": bank,
            "output_path": str(output_path) if output_path else None,
            "timestamp": datetime.now().isoformat(),
            "file_name": Path(file_path).name
        }
        
        # Remove if already exists (update to top)
        self.recent_files = [f for f in self.recent_files if f["file_path"] != str(file_path)]
        
        # Add to beginning
        self.recent_files.insert(0, entry)
        
        # Limit to max files
        self.recent_files = self.recent_files[:self.max_files]
        
        # Save
        self._save()
    
    def get_all(self):
        """Get all recent files"""
        # Filter out files that no longer exist
        valid_files = []
        for entry in self.recent_files:
            if Path(entry["file_path"]).exists():
                valid_files.append(entry)
        
        # Update if any were removed
        if len(valid_files) != len(self.recent_files):
            self.recent_files = valid_files
            self._save()
        
        return self.recent_files
    
    def get_display_list(self):
        """Get formatted list for display in GUI"""
        display_list = []
        for entry in self.get_all():
            # Format: "filename.pdf (Bank) - 2 hours ago"
            timestamp = datetime.fromisoformat(entry["timestamp"])
            time_ago = self._format_time_ago(timestamp)
            
            display_text = f"{entry['file_name']} ({entry['bank']}) - {time_ago}"
            display_list.append({
                "text": display_text,
                "data": entry
            })
        
        return display_list
    
    def _format_time_ago(self, timestamp):
        """Format timestamp as 'X time ago'"""
        now = datetime.now()
        diff = now - timestamp
        
        seconds = diff.total_seconds()
        
        if seconds < 60:
            return "just now"
        elif seconds < 3600:
            minutes = int(seconds / 60)
            return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
        elif seconds < 86400:
            hours = int(seconds / 3600)
            return f"{hours} hour{'s' if hours != 1 else ''} ago"
        else:
            days = int(seconds / 86400)
            return f"{days} day{'s' if days != 1 else ''} ago"
    
    def clear(self):
        """Clear all recent files"""
        self.recent_files = []
        self._save()
    
    def remove(self, file_path):
        """Remove specific file from recent list"""
        self.recent_files = [f for f in self.recent_files if f["file_path"] != str(file_path)]
        self._save()

# Global instance
_recent_files_manager = None

def get_recent_files_manager():
    """Get or create global recent files manager"""
    global _recent_files_manager
    if _recent_files_manager is None:
        _recent_files_manager = RecentFilesManager()
    return _recent_files_manager
