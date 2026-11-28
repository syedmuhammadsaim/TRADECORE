import os
import sys
import shutil
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

def run_backup():
    """
    Creates a timestamped snapshot of the local database and configuration.
    """
    backups_dir = BASE_DIR / 'backups'
    backups_dir.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    db_file = BASE_DIR / 'db.sqlite3'
    
    if db_file.exists():
        backup_db_path = backups_dir / f"tradecore_db_{timestamp}.sqlite3"
        shutil.copy2(db_file, backup_db_path)
        print(f"[SUCCESS] Database backup created: {backup_db_path.name}")
        print(f"Size: {backup_db_path.stat().st_size} bytes")
        return str(backup_db_path)
    else:
        print("[ERROR] db.sqlite3 does not exist to back up.")
        return None

if __name__ == '__main__':
    run_backup()
