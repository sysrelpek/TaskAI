import sqlite3
import json
from datetime import datetime
from typing import List, Optional
from domain.models import ScheduledEvent, TaskState

class SQLiteEventRepository:
    def __init__(self, db_path: str = "scheduler.db"):
        self.db_path = db_path
        self._create_table()

    def _get_connection(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _create_table(self) -> None:
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS scheduled_events (
                    event_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    execution_time TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    correlation_id TEXT NOT NULL,
                    dependencies TEXT NOT NULL,
                    state TEXT NOT NULL,
                    retry_count INTEGER NOT NULL,
                    max_retries INTEGER NOT NULL
                )
            """)
            conn.commit()

    def save(self, event: ScheduledEvent) -> None:
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO scheduled_events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(event_id) DO UPDATE SET
                    state=excluded.state, execution_time=excluded.execution_time,
                    payload=excluded.payload, retry_count=excluded.retry_count
                """,
                (event.event_id, event.name, event.execution_time.isoformat(), json.dumps(event.payload),
                 event.correlation_id, json.dumps(event.dependencies), event.state.value, event.retry_count, event.max_retries)
            )
            conn.commit()

    def get_by_id(self, event_id: str) -> Optional[ScheduledEvent]:
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT * FROM scheduled_events WHERE event_id = ?", (event_id,))
            row = cursor.fetchone()
            return self._map_row_to_domain(row) if row else None

    def get_all_events(self) -> List[ScheduledEvent]:
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT * FROM scheduled_events")
            return [self._map_row_to_domain(r) for r in cursor.fetchall()]

    def get_pending_events(self) -> List[ScheduledEvent]:
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT * FROM scheduled_events WHERE state IN ('PENDING', 'RETRYING')")
            return [self._map_row_to_domain(r) for r in cursor.fetchall()]

    def _map_row_to_domain(self, row: tuple) -> ScheduledEvent:
        return ScheduledEvent(
            event_id=row[0], name=row[1], execution_time=datetime.fromisoformat(row[2]),
            payload=json.loads(row[3]), correlation_id=row[4], dependencies=json.loads(row[5]),
            state=TaskState(row[6]), retry_count=row[7], max_retries=row[8]
        )
