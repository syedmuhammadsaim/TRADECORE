import os
import sys
import shutil
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

def run_restore(backup_filename):
    """
    Restores the SQLite database from a specified backup archive.
    """
    backups_dir = BASE_DIR / 'backups'
    backup_path = backups_dir / backup_filename
    
    if not backup_path.exists():
        print(f"[ERROR] Backup file not found: {backup_path}")
        return False
        
    db_target = BASE_DIR / 'db.sqlite3'
    shutil.copy2(backup_path, db_target)
    print(f"[SUCCESS] Database restored successfully from: {backup_path.name}")
    return True

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python scripts/restore.py <backup_filename>")
        print("Example: python scripts/restore.py tradecore_db_20261128_230000.sqlite3")
        sys.exit(1)
        
    run_restore(sys.argv[1])
