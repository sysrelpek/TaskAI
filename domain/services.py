from typing import Dict, List
from domain.models import ScheduledEvent, TaskState

class TaskGraphDomainService:
    @staticmethod
    def detect_circular_dependency(new_task_name: str, dependencies: List[str], existing_tasks: List[ScheduledEvent]) -> bool:
        graph: Dict[str, List[str]] = {t.name: t.dependencies for t in existing_tasks}
        graph[new_task_name] = dependencies
        visited = set()
        rec_stack = set()

        def has_cycle(node: str) -> bool:
            if node in rec_stack: return True
            if node in visited: return False
            visited.add(node)
            rec_stack.add(node)
            for neighbor in graph.get(node, []):
                if has_cycle(neighbor): return True
            rec_stack.remove(node)
            return False

        return has_cycle(new_task_name)

    @classmethod
    def propagate_cascade_failures(cls, failed_task_name: str, all_tasks: List[ScheduledEvent]) -> List[ScheduledEvent]:
        modified_tasks = []
        for task in all_tasks:
            if task.state == TaskState.PENDING and failed_task_name in task.dependencies:
                import datetime
                task.mark_failed(datetime.datetime.utcnow())
                modified_tasks.append(task)
                modified_tasks.extend(cls.propagate_cascade_failures(task.name, all_tasks))
        return modified_tasks
