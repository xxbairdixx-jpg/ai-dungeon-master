"""
Task Queue - Persistent task management for development tracking.
"""

import json
import os
from datetime import datetime


class Task:
    """A single task in the development queue."""

    def __init__(self, task_id, description, status="planned",
                 dependencies=None, created_at=None, updated_at=None):
        self.id = task_id
        self.description = description
        self.status = status  # planned, in_progress, complete
        self.dependencies = dependencies or []
        self.created_at = created_at or datetime.now().isoformat()
        self.updated_at = updated_at or self.created_at

    def to_dict(self):
        return {
            "id": self.id,
            "description": self.description,
            "status": self.status,
            "dependencies": self.dependencies,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }

    @classmethod
    def from_dict(cls, data):
        return cls(**data)


class TaskQueue:
    """Manages a persistent queue of development tasks."""

    def __init__(self):
        self.tasks = []
        self._next_id = 1

    def add(self, description, dependencies=None):
        """Add a new task."""
        task = Task(self._next_id, description, dependencies=dependencies or [])
        self.tasks.append(task)
        self._next_id += 1
        return task

    def start(self, task_id):
        """Mark a task as in progress."""
        task = self._find(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")
        task.status = "in_progress"
        task.updated_at = datetime.now().isoformat()
        return task

    def complete(self, task_id):
        """Mark a task as complete."""
        task = self._find(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")
        task.status = "complete"
        task.updated_at = datetime.now().isoformat()
        return task

    def get_pending(self):
        """Get all planned tasks."""
        return [t for t in self.tasks if t.status == "planned"]

    def get_by_status(self, status):
        """Get tasks by status."""
        return [t for t in self.tasks if t.status == status]

    def get_ready(self):
        """Get tasks whose dependencies are all complete."""
        complete_ids = {t.id for t in self.tasks if t.status == "complete"}
        return [
            t for t in self.tasks
            if t.status == "planned"
            and all(dep in complete_ids for dep in t.dependencies)
        ]

    def save(self, path):
        """Save queue to JSON file."""
        os.makedirs(os.path.dirname(path) if os.path.dirname(path) else '.', exist_ok=True)
        with open(path, 'w') as f:
            json.dump({
                "next_id": self._next_id,
                "tasks": [t.to_dict() for t in self.tasks]
            }, f, indent=2)

    def load(self, path):
        """Load queue from JSON file."""
        if not os.path.exists(path):
            return
        with open(path, 'r') as f:
            data = json.load(f)
        self._next_id = data.get("next_id", 1)
        self.tasks = [Task.from_dict(t) for t in data.get("tasks", [])]

    def print_status(self):
        """Print formatted task status table."""
        if not self.tasks:
            print("No tasks in queue.")
            return

        print(f"{'ID':<4} {'Status':<12} {'Description':<40} {'Dependencies'}")
        print("-" * 80)
        for t in self.tasks:
            deps = ", ".join(str(d) for d in t.dependencies) if t.dependencies else "-"
            print(f"{t.id:<4} {t.status:<12} {t.description[:40]:<40} {deps}")
