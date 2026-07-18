"""REST API HTTP 客户端 — 从 Super Productivity Local REST API 获取数据。

替代 sp_export/loader.py 的手动 JSON 文件读取，实现自动数据拉取。
"""

import json
import urllib.request
from typing import Optional

from .models import Project, SuperProductivityData, Tag, Task


class ApiError(Exception):
    """API 客户端异常 — 网络错误、API 错误响应等。"""
    pass


class ApiClient:
    """Super Productivity Local REST API 客户端。"""

    def __init__(self, base_url: str = "http://127.0.0.1:3876", timeout: int = 15):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    # ---- Health ----

    def check_health(self) -> dict:
        """GET /health — 检查 API 是否可用。

        Returns:
            {"server": "up", "rendererReady": True/False}

        Raises:
            ApiError: API 不可达。
        """
        return self._get("/health")

    # ---- Tasks ----

    def get_tasks(
        self,
        source: str = "all",
        include_done: bool = True,
    ) -> list[Task]:
        """GET /tasks — 获取任务列表。

        Args:
            source: "active" | "archived" | "all"
            include_done: 是否包含已完成任务。

        Returns:
            Task 对象列表。
        """
        params = []
        if source:
            params.append(f"source={source}")
        if include_done:
            params.append("includeDone=true")

        query = "&".join(params)
        path = f"/tasks?{query}" if query else "/tasks"
        data = self._get(path)
        return [_parse_task(raw) for raw in data]

    # ---- Projects ----

    def get_projects(self) -> dict[str, Project]:
        """GET /projects — 获取项目列表。

        Returns:
            id → Project 映射。
        """
        data = self._get("/projects")
        result: dict[str, Project] = {}
        for raw in data:
            p = _parse_project(raw)
            result[p.id] = p
        return result

    # ---- Tags ----

    def get_tags(self) -> dict[str, Tag]:
        """GET /tags — 获取标签列表。

        Returns:
            id → Tag 映射。
        """
        data = self._get("/tags")
        result: dict[str, Tag] = {}
        for raw in data:
            t = _parse_tag(raw)
            result[t.id] = t
        return result

    # ---- 批量获取 ----

    def fetch_all(self) -> SuperProductivityData:
        """一次性获取全部数据（任务 + 项目 + 标签）。

        Returns:
            SuperProductivityData 包含所有任务、标签和项目。
        """
        tasks = self.get_tasks()
        tags = self.get_tags()
        projects = self.get_projects()
        return SuperProductivityData(tasks=tasks, tags=tags, projects=projects)

    # ---- 底层 HTTP ----

    def _get(self, path: str) -> list | dict:
        """发送 GET 请求并解析 JSON 响应。

        API 返回格式: {"ok": true, "data": ...} 或 {"ok": false, "error": ...}
        """
        url = f"{self.base_url}{path}"
        try:
            req = urllib.request.Request(url)
            req.add_header("Accept", "application/json")
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = resp.read().decode("utf-8")
        except urllib.error.URLError as e:
            if hasattr(e, "reason") and isinstance(e.reason, ConnectionRefusedError):
                raise ApiError(
                    f"无法连接到 Super Productivity API ({self.base_url})。\n"
                    "请确认:\n"
                    "  1. Super Productivity 桌面应用正在运行\n"
                    "  2. 已在 设置 → 杂项 → 启用 Local REST API 中开启该功能"
                ) from e
            raise ApiError(
                f"API 请求失败: {url}\n{_format_urllib_error(e)}"
            ) from e
        except TimeoutError as e:
            raise ApiError(
                f"API 请求超时 ({self.timeout}s): {url}"
            ) from e

        try:
            envelope = json.loads(body)
        except json.JSONDecodeError as e:
            raise ApiError(f"API 返回了非 JSON 数据: {body[:200]}") from e

        if not isinstance(envelope, dict):
            raise ApiError(f"API 返回格式异常: {type(envelope)}")

        if not envelope.get("ok", False):
            error = envelope.get("error", {})
            code = error.get("code", "UNKNOWN")
            message = error.get("message", "未知错误")
            raise ApiError(f"API 错误 [{code}]: {message}")

        return envelope.get("data", [])


# ---- 解析函数 ----


def _parse_task(raw: dict) -> Task:
    """将 API 返回的原始任务字典转换为 Task 对象。

    API 返回的字段名均为 camelCase，与 JSON 导出格式一致。
    """
    return Task(
        id=raw.get("id", ""),
        title=raw.get("title", ""),
        created=raw.get("created", 0),
        done_on=raw.get("doneOn"),
        is_done=raw.get("isDone", False),
        tag_ids=raw.get("tagIds", []),
        notes=raw.get("notes", ""),
        project_id=raw.get("projectId", ""),
        time_spent=raw.get("timeSpent", 0),
        time_estimate=raw.get("timeEstimate", 0),
        time_spent_on_day=raw.get("timeSpentOnDay", {}),
        sub_task_ids=raw.get("subTaskIds", []),
        due_day=raw.get("dueDay"),
        deadline_day=raw.get("deadlineDay"),
        modified=raw.get("modified", 0),
        repeat_cfg_id=raw.get("repeatCfgId"),
    )


def _parse_tag(raw: dict) -> Tag:
    """将 API 返回的原始标签字典转换为 Tag 对象。"""
    return Tag(
        id=raw.get("id", ""),
        title=raw.get("title", ""),
        color=raw.get("color"),
    )


def _parse_project(raw: dict) -> Project:
    """将 API 返回的原始项目字典转换为 Project 对象。"""
    return Project(
        id=raw.get("id", ""),
        title=raw.get("title", ""),
        is_archived=raw.get("isArchived", False),
        is_hidden_from_menu=raw.get("isHiddenFromMenu", False),
    )


def _format_urllib_error(e: urllib.error.URLError) -> str:
    """格式化 urllib 错误信息。"""
    if hasattr(e, "code"):
        return f"HTTP {e.code}"
    if hasattr(e, "reason"):
        return str(e.reason)
    return str(e)
