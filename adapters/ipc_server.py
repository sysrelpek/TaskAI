import threading
import json
import os
from datetime import datetime
from multiprocessing.connection import Listener
from ports.ipc_config import get_ipc_address
from ports.input_ports import EventSchedulerService

class IPCListenerAdapter:
    def __init__(self, scheduler_service: EventSchedulerService):
        self.scheduler = scheduler_service
        self.address = get_ipc_address()
        self.running = False
        self._thread = None

    def start(self):
        self.running = True
        self._thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._thread.start()

    def stop(self):
        self.running = False

    def _listen_loop(self):
        if os.name != 'nt' and os.path.exists(self.address):
            try: os.unlink(self.address)
            except: pass
        try:
            with Listener(self.address) as listener:
                while self.running:
                    try:
                        with listener.accept() as conn:
                            raw = conn.recv()
                            data = json.loads(raw)
                            if data.get("command") == "ping":
                                conn.send("PONG")
                                continue
                            self.scheduler.schedule_new_event(
                                name=data["name"], run_at=datetime.fromisoformat(data["run_at"]),
                                payload=data["payload"], requested_by=data.get("triggered_by_user", "IPC"),
                                correlation_id=data["correlation_id"], dependencies=data.get("dependencies", [])
                            )
                            conn.send("SUCCESS")
                    except: pass
        except: pass
