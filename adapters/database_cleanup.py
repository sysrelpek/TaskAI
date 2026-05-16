import sqlite3
import datetime

class SQLiteCleanUpAdapter:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def purge_historical_records(self, retention_days: int) -> int:
        cutoff = (datetime.datetime.utcnow() - datetime.timedelta(days=retention_days)).isoformat()
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("DELETE FROM scheduled_events WHERE state IN ('COMPLETED', 'FAILED') AND datetime(execution_time) < datetime(?)", (cutoff,))
                conn.commit()
                return cursor.rowcount
        except: return 0
