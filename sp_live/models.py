"""数据模型定义 — 适配 REST API 返回的数组格式。"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Task:
    """Super Productivity 任务模型。"""

    id: str
    title: str
    created: int  # 创建时间（毫秒级 Unix 时间戳）
    done_on: Optional[int] = None  # 完成时间（毫秒级 Unix 时间戳）
    is_done: bool = False
    tag_ids: list = field(default_factory=list)
    notes: str = ""
    project_id: str = ""
    time_spent: int = 0  # 已花费时间（毫秒）
    time_estimate: int = 0  # 预估时间（毫秒）
    time_spent_on_day: dict = field(default_factory=dict)  # {"YYYY-MM-DD": 毫秒}
    sub_task_ids: list = field(default_factory=list)
    due_day: Optional[str] = None  # 截止日期 "YYYY-MM-DD"
    deadline_day: Optional[str] = None  # 硬性截止日期 "YYYY-MM-DD"
    modified: int = 0  # 最后修改时间（毫秒级 Unix 时间戳）
    repeat_cfg_id: Optional[str] = None  # 循环配置 ID（非空 = 循环任务实例）


@dataclass
class Tag:
    """Super Productivity 标签模型。"""

    id: str
    title: str
    color: Optional[str] = None


@dataclass
class Project:
    """Super Productivity 项目模型。"""

    id: str
    title: str
    is_archived: bool = False
    is_hidden_from_menu: bool = False


@dataclass
class SuperProductivityData:
    """从 REST API 获取的 Super Productivity 数据。"""

    tasks: list  # list[Task]
    tags: dict  # dict[str, Tag]  — id → Tag
    projects: dict  # dict[str, Project]  — id → Project
