import sqlite3
import os
import gzip
import datetime

class SQLiteBackupAdapter:
    def __init__(self, source_db_path: str, backup_directory: str = "backups"):
        self.source_path = source_db_path
        self.backup_dir = backup_directory
        os.makedirs(self.backup_dir, exist_ok=True)

    def execute_backup(self, backup_suffix: str) -> str:
        timestamp = datetime.datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        target_raw = os.path.join(self.backup_dir, f"backup_{timestamp}_{backup_suffix}.db")
        target_gz = f"{target_raw}.gz"
        try:
            with sqlite3.connect(self.source_path) as src, sqlite3.connect(target_raw) as dst:
                src.backup(dst)
            with open(target_raw, "rb") as f_in, gzip.open(target_gz, "wb") as f_out:
                f_out.writelines(f_in)
            os.remove(target_raw)
            return target_gz
        except: return ""
