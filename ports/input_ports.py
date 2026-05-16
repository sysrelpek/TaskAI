import datetime
import time
import uuid
from domain.models import ScheduledEvent, TaskState
from domain.services import TaskGraphDomainService
from ports.output_ports import EventRepositoryPort, CentralLoggerPort, GrokWorkerPort, DatabaseBackupPort

class EventSchedulerService:
    def __init__(self, repository: EventRepositoryPort, logger: CentralLoggerPort, 
                 grok_service: GrokWorkerPort, backup_service: DatabaseBackupPort, operational_mode: str = "DEV"):
        self.repository = repository
        self.logger = logger
        self.grok_service = grok_service
        self.backup_service = backup_service
        self.mode = operational_mode.upper()

    def schedule_new_event(self, name: str, run_at: datetime.datetime, payload: dict, 
                           requested_by: str, correlation_id: str, dependencies: list = None) -> str:
        deps = dependencies or []
        existing_tasks = self.repository.get_all_events()

        if TaskGraphDomainService.detect_circular_dependency(name, deps, existing_tasks):
            self.logger.error(f"[{correlation_id}] Rejected Task '{name}': Circular dependency detected!", component="CORE_GUARD")
            raise ValueError("Circular dependency detected.")

        if self.mode == "DEV" and "smart_description" not in payload:
            prompt = f"Provide a single brief tracking description for an automated task named '{name}'."
            payload["smart_description"] = self.grok_service.process_chat(prompt)

        event_id = str(uuid.uuid4())
        event = ScheduledEvent(event_id=event_id, name=name, execution_time=run_at, 
                               payload=payload, correlation_id=correlation_id, dependencies=deps)
        self.repository.save(event)
        
        self.logger.info(
            message=f"[{correlation_id}] Node mapped: '{name}' links parents: {deps}",
            user=requested_by, component="CORE_GRAPH",
            extra_metrics={"event_id": event_id, "parents": deps, "task_name": name}
        )
        return event_id

    def execute_due_events(self, current_time: datetime.datetime) -> None:
        all_events = self.repository.get_all_events()
        completed_names = [e.name for e in all_events if e.state == TaskState.COMPLETED]
        
        for event in all_events:
            if event.can_execute(current_time, completed_names):
                event.mark_running(datetime.datetime.utcnow())
                self.repository.save(event)
                start_tick = time.perf_counter()
                
                self.logger.info(f"[{event.correlation_id}] Task Started: {event.name}", component="TASK_LIFECYCLE", extra_metrics={"event_id": event.event_id, "state": "START", "task_name": event.name})
                
                try:
                    if event.payload.get("force_fail") == True:
                        raise RuntimeError("Intentional processing infrastructure crash simulation.")
                        
                    event.mark_completed(datetime.datetime.utcnow())
                    self.repository.save(event)
                    latency_ms = round((time.perf_counter() - start_tick) * 1000, 2)
                    
                    self.logger.info(
                        message=f"[{event.correlation_id}] Task Stopped: {event.name} over {latency_ms}ms",
                        component="TASK_LIFECYCLE",
                        extra_metrics={"event_id": event.event_id, "state": "STOP", "task_name": event.name, "duration_ms": latency_ms, "execution_latency_ms": latency_ms}
                    )
                except Exception as crash_err:
                    if self.mode == "PROD":
                        healing_plan = self.grok_service.execute_autonomous_healing(event.name, str(crash_err), event.payload)
                        if healing_plan.get("reschedule_delay_seconds", 0) > 0:
                            event.state = TaskState.RETRYING
                            event.payload.update(healing_plan.get("updated_payload", {}))
                            event.payload["force_fail"] = False
                            event.execution_time = datetime.datetime.utcnow() + datetime.timedelta(seconds=healing_plan["reschedule_delay_seconds"])
                            self.repository.save(event)
                            
                            saved_path = self.backup_service.execute_backup(f"healed_{event.event_id[:8]}")
                            self.logger.info(f"[{event.correlation_id}] GROK PROD SUCCESS: Task self-healed. Snapshot: {saved_path}", component="GROK_PROD")
                            continue

                    is_retry = event.handle_execution_failure(datetime.datetime.utcnow(), backoff_seconds=15)
                    if is_retry:
                        self.repository.save(event)
                        self.logger.info(f"[{event.correlation_id}] Temporary Crash: '{event.name}'. Retrying #{event.retry_count}", component="RETRY_ENGINE")
                    else:
                        event.mark_failed(datetime.datetime.utcnow())
                        self.repository.save(event)
                        self.logger.error(f"[{event.correlation_id}] Critical Failure: '{event.name}' exhausted retries. Dropping children.", component="TASK_LIFECYCLE")
                        
                        cascaded = TaskGraphDomainService.propagate_cascade_failures(event.name, all_events)
                        for child in cascaded:
                            self.repository.save(child)
                            self.logger.error(f"[{event.correlation_id}] Cascaded Failure: Drop child '{child.name}'", component="TASK_LIFECYCLE")

class PerformanceProfilingWrapper:
    def __init__(self, core_service, logger: CentralLoggerPort):
        self.core = core_service
        self.logger = logger

    def execute_profiled_cycle(self) -> None:
        start_time = time.perf_counter()
        self.core.execute_due_events(datetime.datetime.utcnow())
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        if elapsed_ms > 10.0:
            self.logger.info(f"[PROFILE] Traversal cycle latency: {elapsed_ms}ms", component="CORE_PROFILER", extra_metrics={"graph_traversal_latency_ms": elapsed_ms})
