import logging
import json
import os
import sys
from datetime import datetime
from typing import Optional
import psutil

class JSONCentralLoggerAdapter:
    def __init__(self, log_file_path: str = "scheduler_system.log"):
        self.log_file_path = log_file_path
        self.process = psutil.Process(os.getpid())
        self.logger = logging.getLogger("HexagonalScheduler")
        self.logger.setLevel(logging.INFO)
        if self.logger.hasHandlers(): self.logger.handlers.clear()
        console = logging.StreamHandler(sys.stdout)
        console.setFormatter(logging.Formatter('%(message)s'))
        self.logger.addHandler(console)

    def _get_system_telemetry(self) -> dict:
        try:
            return {
                "cpu_percentage": psutil.cpu_percent(interval=None),
                "process_memory_mb": round(self.process.memory_info().rss / (1024 * 1024), 2),
                "system_memory_usage_pct": psutil.virtual_memory().percent
            }
        except: return {"cpu_percentage": 0.0, "process_memory_mb": 0.0, "system_memory_usage_pct": 0.0}

    def _format_structured_message(self, level: str, msg: str, user: str, component: str, extra_metrics: dict = None) -> str:
        metrics = self._get_system_telemetry()
        if extra_metrics: metrics.update(extra_metrics)
        log_packet = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": level.upper(),
            "component": component.upper(),
            "operator_user": user,
            "message": msg,
            "pid": os.getpid(),
            "metrics": metrics
        }
        return json.dumps(log_packet)

    def info(self, message: str, user: Optional[str] = "SYSTEM", component: Optional[str] = "CORE", extra_metrics: Optional[dict] = None) -> None:
        payload = self._format_structured_message("INFO", message, user, component, extra_metrics)
        self.logger.info(payload)
        self._append_to_file(payload)

    def error(self, message: str, user: Optional[str] = "SYSTEM", component: Optional[str] = "CORE", extra_metrics: Optional[dict] = None) -> None:
        payload = self._format_structured_message("ERROR", message, user, component, extra_metrics)
        self.logger.error(payload)
        self._append_to_file(payload)

    def _append_to_file(self, formatted_line: str) -> None:
        try:
            with open(self.log_file_path, "a", encoding="utf-8") as f: f.write(formatted_line + "\n")
        except: pass
