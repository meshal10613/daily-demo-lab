"""Data models for tasks, workflows, and execution results."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
import json


@dataclass
class Task:
    name: str
    command: Optional[str] = None
    dependencies: List[str] = field(default_factory=list)
    description: str = ""
    ignore_errors: bool = False
    timeout: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        data = {
            "name": self.name,
            "command": self.command,
            "dependencies": list(self.dependencies),
            "description": self.description,
            "ignore_errors": self.ignore_errors,
        }
        if self.timeout is not None:
            data["timeout"] = self.timeout
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Task":
        return cls(
            name=data["name"],
            command=data.get("command"),
            dependencies=list(data.get("dependencies", [])),
            description=data.get("description", ""),
            ignore_errors=bool(data.get("ignore_errors", False)),
            timeout=data.get("timeout"),
            metadata=data.get("metadata", {}),
        )


@dataclass
class TaskResult:
    task_name: str
    status: str  # 'success', 'failed', 'skipped', 'dry_run'
    return_code: int = 0
    stdout: str = ""
    stderr: str = ""
    duration_sec: float = 0.0
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_name": self.task_name,
            "status": self.status,
            "return_code": self.return_code,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "duration_sec": round(self.duration_sec, 4),
            "error_message": self.error_message,
        }


@dataclass
class WorkflowReport:
    workflow_name: str
    success: bool
    total_tasks: int
    succeeded: int
    failed: int
    skipped: int
    total_duration_sec: float
    results: Dict[str, TaskResult] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "workflow_name": self.workflow_name,
            "success": self.success,
            "summary": {
                "total": self.total_tasks,
                "succeeded": self.succeeded,
                "failed": self.failed,
                "skipped": self.skipped,
                "duration_sec": round(self.total_duration_sec, 4),
            },
            "results": {name: res.to_dict() for name, res in self.results.items()},
        }


class Workflow:
    def __init__(self, name: str = "workflow", description: str = ""):
        self.name = name
        self.description = description
        self.tasks: Dict[str, Task] = {}

    def add_task(self, task: Task) -> "Workflow":
        if task.name in self.tasks:
            raise ValueError(f"Task with name '{task.name}' already exists")
        self.tasks[task.name] = task
        return self

    def get_task(self, name: str) -> Optional[Task]:
        return self.tasks.get(name)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "tasks": [task.to_dict() for task in self.tasks.values()],
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Workflow":
        wf = cls(
            name=data.get("name", "workflow"),
            description=data.get("description", ""),
        )
        raw_tasks = data.get("tasks", [])
        if isinstance(raw_tasks, list):
            for item in raw_tasks:
                wf.add_task(Task.from_dict(item))
        elif isinstance(raw_tasks, dict):
            for key, val in raw_tasks.items():
                if "name" not in val:
                    val = dict(val, name=key)
                wf.add_task(Task.from_dict(val))
        else:
            raise ValueError("'tasks' must be a list or a dictionary")
        return wf

    @classmethod
    def from_json(cls, text: str) -> "Workflow":
        return cls.from_dict(json.loads(text))
