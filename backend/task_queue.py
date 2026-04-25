"""
Background task queue utilities for AI DJ processing.

Uses Python's in-process queue module so expensive audio work can happen
outside the Flask request thread without requiring external services.
"""

from __future__ import annotations

import queue
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional


class TaskQueueFullError(RuntimeError):
    """Raised when the in-process task queue is full."""


ProgressCallback = Callable[[int], None]
TaskHandler = Callable[[ProgressCallback], Dict[str, Any]]
ExpiredTaskCallback = Callable[[Dict[str, Any]], None]


@dataclass
class TaskRecord:
    """Tracks task lifecycle and result metadata."""

    task_id: str
    task_type: str
    status: str = 'queued'
    progress: int = 0
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

    def as_dict(self) -> Dict[str, Any]:
        """Return a JSON-safe task snapshot."""
        return {
            'task_id': self.task_id,
            'task_type': self.task_type,
            'status': self.status,
            'progress': self.progress,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'result': self.result,
            'error': self.error,
        }


class BackgroundTaskQueue:
    """Simple worker pool backed by queue.Queue."""

    def __init__(
        self,
        worker_count: int = 2,
        max_queue_size: int = 8,
        result_ttl_seconds: int = 3600,
        logger: Any = None,
        on_expire: Optional[ExpiredTaskCallback] = None,
    ) -> None:
        self.worker_count = max(1, worker_count)
        self.result_ttl_seconds = max(60, result_ttl_seconds)
        self.logger = logger
        self.on_expire = on_expire
        self._queue: "queue.Queue[tuple[str, TaskHandler]]" = queue.Queue(maxsize=max_queue_size)
        self._tasks: Dict[str, TaskRecord] = {}
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._workers = []

        for index in range(self.worker_count):
            worker = threading.Thread(
                target=self._worker_loop,
                name=f"ai-dj-worker-{index + 1}",
                daemon=True,
            )
            worker.start()
            self._workers.append(worker)

    def submit(self, task_type: str, handler: TaskHandler, task_id: Optional[str] = None) -> str:
        """Queue a task and return its generated id."""
        task_id = task_id or str(uuid.uuid4())
        task_record = TaskRecord(task_id=task_id, task_type=task_type)

        self._purge_expired_tasks()
        with self._lock:
            self._tasks[task_id] = task_record

        try:
            self._queue.put_nowait((task_id, handler))
        except queue.Full as queue_error:
            with self._lock:
                self._tasks.pop(task_id, None)
            raise TaskQueueFullError("Background task queue is full. Please retry shortly.") from queue_error

        return task_id

    def get(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Return task metadata if the task still exists."""
        self._purge_expired_tasks()
        with self._lock:
            task_record = self._tasks.get(task_id)
            if task_record is None:
                return None
            return task_record.as_dict()

    def stats(self) -> Dict[str, int]:
        """Return lightweight queue health information."""
        self._purge_expired_tasks()
        with self._lock:
            queued = sum(1 for task in self._tasks.values() if task.status == 'queued')
            processing = sum(1 for task in self._tasks.values() if task.status == 'processing')
            completed = sum(1 for task in self._tasks.values() if task.status == 'completed')
            failed = sum(1 for task in self._tasks.values() if task.status == 'failed')

        return {
            'workers': self.worker_count,
            'queued': queued,
            'processing': processing,
            'completed': completed,
            'failed': failed,
            'queue_capacity': self._queue.maxsize,
        }

    def shutdown(self) -> None:
        """Signal workers to stop on process shutdown."""
        self._stop_event.set()

    def _worker_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                task_id, handler = self._queue.get(timeout=0.5)
            except queue.Empty:
                continue

            self._update_task(task_id, status='processing', progress=5, error=None)

            def set_progress(value: int) -> None:
                clamped_value = max(0, min(100, int(value)))
                self._update_task(task_id, progress=clamped_value)

            try:
                result = handler(set_progress)
                self._update_task(
                    task_id,
                    status='completed',
                    progress=100,
                    result=result,
                    error=None,
                )
            except Exception as task_error:  # pylint: disable=broad-except
                if self.logger:
                    self.logger.error("[%s] Background task failed: %s", task_id, task_error, exc_info=True)
                self._update_task(
                    task_id,
                    status='failed',
                    error=str(task_error),
                    progress=100,
                )
            finally:
                self._queue.task_done()

    def _update_task(self, task_id: str, **updates: Any) -> None:
        with self._lock:
            task_record = self._tasks.get(task_id)
            if task_record is None:
                return

            for key, value in updates.items():
                setattr(task_record, key, value)
            task_record.updated_at = time.time()

    def _purge_expired_tasks(self) -> None:
        expired_tasks = []
        cutoff = time.time() - self.result_ttl_seconds

        with self._lock:
            for task_id, task_record in list(self._tasks.items()):
                if task_record.status not in {'completed', 'failed'}:
                    continue
                if task_record.updated_at >= cutoff:
                    continue
                expired_tasks.append(task_record.as_dict())
                self._tasks.pop(task_id, None)

        if self.on_expire is None:
            return

        for expired_task in expired_tasks:
            try:
                self.on_expire(expired_task)
            except Exception:  # pylint: disable=broad-except
                if self.logger:
                    self.logger.warning(
                        "Failed to clean expired task artifacts for %s",
                        expired_task['task_id'],
                        exc_info=True,
                    )
