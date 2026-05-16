from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional
from enum import Enum

class TaskState(Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    RETRYING = "RETRYING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

@dataclass
class ScheduledEvent:
    event_id: str
    name: str
    execution_time: datetime
    payload: dict
    correlation_id: str
    dependencies: List[str] = field(default_factory=list)
    state: TaskState = TaskState.PENDING
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration_ms: float = 0.0
    retry_count: int = 0
    max_retries: int = 3

    def should_execute(self, current_time: datetime) -> bool:
        return not self.is_executed and current_time >= self.execution_time

    def can_execute(self, current_time: datetime, completed_dependencies: List[str]) -> bool:
        if self.state not in (TaskState.PENDING, TaskState.RETRYING):
            return False
        if current_time < self.execution_time:
            return False
        return all(dep_name in completed_dependencies for dep_name in self.dependencies)

    def mark_running(self, start_ts: datetime):
        self.state = TaskState.RUNNING
        self.start_time = start_ts

    def mark_completed(self, end_ts: datetime):
        self.state = TaskState.COMPLETED
        self.end_time = end_ts
        if self.start_time:
            self.duration_ms = (end_ts - self.start_time).total_seconds() * 1000

    def mark_failed(self, end_ts: datetime):
        self.state = TaskState.FAILED
        self.end_time = end_ts

    def handle_execution_failure(self, end_ts: datetime, backoff_seconds: int = 10) -> bool:
        self.end_time = end_ts
        if self.retry_count < self.max_retries:
            self.retry_count += 1
            self.state = TaskState.RETRYING
            import datetime as dt
            self.execution_time = datetime.utcnow() + dt.timedelta(seconds=backoff_seconds)
            return True
        else:
            self.state = TaskState.FAILED
            return False
