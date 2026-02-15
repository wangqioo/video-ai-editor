"""
任务管理器 - 支持多任务并发和进度追踪
"""
from typing import Dict, Any, Callable, Optional
import threading
import time
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime


class TaskStatus(Enum):
    """任务状态"""
    PENDING = "pending"       # 等待中
    PROCESSING = "processing"  # 处理中
    COMPLETED = "completed"   # 已完成
    FAILED = "failed"         # 失败
    CANCELLED = "cancelled"   # 已取消


@dataclass
class Task:
    """任务对象"""
    task_id: str
    status: TaskStatus = TaskStatus.PENDING
    progress: float = 0.0  # 0-100
    message: str = ""
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class TaskManager:
    """任务管理器 - 单例模式"""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self._initialized = True
        self._tasks: Dict[str, Task] = {}
        self._progress_callbacks: Dict[str, list] = {}
        self._task_lock = threading.Lock()

    def create_task(self, task_id: str, metadata: Dict[str, Any] = None) -> Task:
        """创建新任务"""
        with self._task_lock:
            task = Task(
                task_id=task_id,
                metadata=metadata or {}
            )
            self._tasks[task_id] = task
            return task

    def get_task(self, task_id: str) -> Optional[Task]:
        """获取任务"""
        return self._tasks.get(task_id)

    def update_progress(self, task_id: str, progress: float, message: str = ""):
        """更新任务进度"""
        task = self.get_task(task_id)
        if not task:
            return

        with self._task_lock:
            task.progress = min(max(progress, 0), 100)
            task.message = message
            
            # 只在非终态时更新状态为 PROCESSING
            # 不覆盖 COMPLETED/FAILED/CANCELLED 状态
            if task.status not in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
                task.status = TaskStatus.PROCESSING
            
            # 如果进度100且有结果，确保状态为 COMPLETED
            if task.progress >= 100 and task.result:
                task.status = TaskStatus.COMPLETED
                if not task.completed_at:
                    task.completed_at = datetime.now()

        # 触发进度回调
        self._trigger_progress_callbacks(task_id, task)

    def set_status(self, task_id: str, status: TaskStatus, message: str = ""):
        """设置任务状态"""
        task = self.get_task(task_id)
        if not task:
            return

        with self._task_lock:
            task.status = status
            task.message = message

            if status == TaskStatus.PROCESSING and not task.started_at:
                task.started_at = datetime.now()
            elif status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
                task.completed_at = datetime.now()

        # 触发进度回调
        self._trigger_progress_callbacks(task_id, task)

    def set_result(self, task_id: str, result: Dict[str, Any]):
        """设置任务结果"""
        task = self.get_task(task_id)
        if not task:
            return

        with self._task_lock:
            task.result = result
            task.status = TaskStatus.COMPLETED

        # 触发进度回调
        self._trigger_progress_callbacks(task_id, task)

    def set_error(self, task_id: str, error: str):
        """设置任务错误"""
        task = self.get_task(task_id)
        if not task:
            return

        with self._task_lock:
            task.error = error
            task.status = TaskStatus.FAILED

        # 触发进度回调
        self._trigger_progress_callbacks(task_id, task)

    def register_progress_callback(self, task_id: str, callback: Callable):
        """注册进度回调函数"""
        if task_id not in self._progress_callbacks:
            self._progress_callbacks[task_id] = []
        self._progress_callbacks[task_id].append(callback)

    def unregister_progress_callback(self, task_id: str, callback: Callable):
        """注销进度回调函数"""
        if task_id in self._progress_callbacks:
            if callback in self._progress_callbacks[task_id]:
                self._progress_callbacks[task_id].remove(callback)

    def _trigger_progress_callbacks(self, task_id: str, task: Task):
        """触发进度回调"""
        callbacks = self._progress_callbacks.get(task_id, [])
        for callback in callbacks:
            try:
                callback(task)
            except Exception as e:
                print(f"Progress callback error: {e}")

    def list_tasks(self, status: TaskStatus = None) -> list:
        """列出所有任务"""
        tasks = list(self._tasks.values())
        if status:
            tasks = [t for t in tasks if t.status == status]
        return sorted(tasks, key=lambda t: t.created_at, reverse=True)

    def delete_task(self, task_id: str) -> bool:
        """删除任务"""
        with self._task_lock:
            if task_id in self._tasks:
                del self._tasks[task_id]
                if task_id in self._progress_callbacks:
                    del self._progress_callbacks[task_id]
                return True
        return False

    def cleanup_old_tasks(self, max_age_hours: int = 24):
        """清理旧任务"""
        import time
        now = time.time()
        to_delete = []

        with self._task_lock:
            for task_id, task in self._tasks.items():
                if task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
                    age_hours = (now - task.completed_at.timestamp()) / 3600 if task.completed_at else 0
                    if age_hours > max_age_hours:
                        to_delete.append(task_id)

        for task_id in to_delete:
            self.delete_task(task_id)

        return len(to_delete)
