"""任务筛选逻辑。"""

from dataclasses import dataclass, field
from datetime import datetime, timezone

from .models import Tag, Task


@dataclass
class ReportResult:
    """日报/周报的分组筛选结果。"""

    active: list = field(default_factory=list)  # list[(Task, day_spent_ms)]
    done: list[Task] = field(default_factory=list)
    created: list[Task] = field(default_factory=list)
    incomplete: list[Task] = field(default_factory=list)


# 需要自动过滤的标签名称（精确匹配）
_EXCLUDED_TAG_NAMES = {"循环"}


def _find_excluded_tag_ids(tags: dict[str, Tag]) -> set[str]:
    """从标签映射中找出需要排除的标签 ID。"""
    excluded: set[str] = set()
    for tid, tag in tags.items():
        if tag.title in _EXCLUDED_TAG_NAMES:
            excluded.add(tid)
    return excluded


def _has_excluded_tag(task: Task, excluded_tag_ids: set[str]) -> bool:
    """检查任务是否带有需要排除的标签。"""
    if not excluded_tag_ids:
        return False
    return bool(set(task.tag_ids) & excluded_tag_ids)


def filter_tasks(
    tasks: list[Task],
    export_type: str,
    start_ms: int,
    end_ms: int,
    tags: dict[str, Tag] | None = None,
) -> list[Task]:
    """根据导出类型和时间范围筛选任务。

    Args:
        tasks: 所有任务列表。
        export_type: "created" | "done" | "incomplete"
        start_ms: 开始时间戳（毫秒，闭区间）。
        end_ms:   结束时间戳（毫秒，闭区间）。
        tags: id → Tag 映射，用于排除特定标签（如"循环"）的任务。

    Returns:
        符合条件的任务列表，按时间倒序排列。
    """
    excluded_ids = _find_excluded_tag_ids(tags) if tags else set()

    if export_type == "created":
        result = _filter_by_created(tasks, start_ms, end_ms)
    elif export_type == "done":
        result = _filter_by_done(tasks, start_ms, end_ms)
    elif export_type == "incomplete":
        result = _filter_by_incomplete(tasks)
    else:
        raise ValueError(f"未知的导出类型: {export_type}")

    if excluded_ids:
        result = [t for t in result if not _has_excluded_tag(t, excluded_ids)]
    return result


def filter_report(
    tasks: list[Task],
    start_ms: int,
    end_ms: int,
    tags: dict[str, Tag] | None = None,
) -> ReportResult:
    """按时间范围生成日报/周报分组。

    Args:
        tasks: 所有任务列表。
        start_ms: 开始时间戳（毫秒，闭区间）。
        end_ms:   结束时间戳（毫秒，闭区间）。
        tags: id → Tag 映射，用于排除特定标签（如"循环"）的任务。

    Returns:
        ReportResult，包含 active / done / created / incomplete 四个分组。
    """
    excluded_ids = _find_excluded_tag_ids(tags) if tags else set()

    done_list: list[Task] = []
    created_list: list[Task] = []
    active_list: list[tuple[Task, int]] = []
    incomplete_list: list[Task] = []

    start_date = _ms_to_date_str(start_ms)
    end_date = _ms_to_date_str(end_ms)

    for t in tasks:
        if _has_excluded_tag(t, excluded_ids):
            continue

        # ---- 已完成 ----
        if t.is_done and t.done_on is not None and start_ms <= t.done_on <= end_ms:
            done_list.append(t)

        # ---- 创建 ----
        if t.created > 0 and start_ms <= t.created <= end_ms:
            created_list.append(t)

        # ---- 未完成 ----
        if not t.is_done:
            incomplete_list.append(t)

            # ---- 投入时间（仅未完成任务） ----
            day_spent = _sum_time_in_range(t.time_spent_on_day, start_date, end_date)
            if day_spent > 0:
                active_list.append((t, day_spent))

    # 排序
    done_list.sort(key=lambda t: t.done_on or 0, reverse=True)
    created_list.sort(key=lambda t: t.created, reverse=True)
    active_list.sort(key=lambda x: x[1], reverse=True)
    incomplete_list.sort(key=lambda t: t.created, reverse=True)

    return ReportResult(
        active=active_list,
        done=done_list,
        created=created_list,
        incomplete=incomplete_list,
    )


def _ms_to_date_str(ms: int) -> str:
    """将毫秒时间戳转为 'YYYY-MM-DD' 字符串（UTC）。"""
    if ms <= 0:
        return ""
    dt = datetime.fromtimestamp(ms / 1000, tz=timezone.utc)
    return dt.strftime("%Y-%m-%d")


def _sum_time_in_range(
    time_spent_on_day: dict[str, int],
    start_date: str,
    end_date: str,
) -> int:
    """计算 timeSpentOnDay 中在 [start_date, end_date] 范围内的总值。"""
    total = 0
    for date_str, ms in time_spent_on_day.items():
        if start_date <= date_str <= end_date:
            total += ms
    return total


def _filter_by_created(
    tasks: list[Task],
    start_ms: int,
    end_ms: int,
) -> list[Task]:
    """筛选在指定时间范围内创建的任务。"""
    result = [
        t
        for t in tasks
        if t.created > 0 and start_ms <= t.created <= end_ms
    ]
    result.sort(key=lambda t: t.created, reverse=True)
    return result


def _filter_by_done(
    tasks: list[Task],
    start_ms: int,
    end_ms: int,
) -> list[Task]:
    """筛选在指定时间范围内已完成的任务。"""
    result = [
        t
        for t in tasks
        if t.is_done
        and t.done_on is not None
        and t.done_on > 0
        and start_ms <= t.done_on <= end_ms
    ]
    result.sort(key=lambda t: t.done_on or 0, reverse=True)
    return result


def _filter_by_incomplete(tasks: list[Task]) -> list[Task]:
    """筛选所有未完成的任务（不限时间范围）。"""
    result = [
        t
        for t in tasks
        if not t.is_done
    ]
    result.sort(key=lambda t: t.created, reverse=True)
    return result


# ---------------------------------------------------------------------------
# 任务队列（queue）— 为 AI 排序提供最小化数据
# ---------------------------------------------------------------------------

def filter_for_queue(
    tasks: list[Task],
    tags: dict[str, Tag] | None = None,
    *,
    include_done: bool = False,
    exclude_recurring: bool = True,
    project_id: str | None = None,
    tag_id: str | None = None,
    recent_days: int = 14,
) -> list[dict]:
    """过滤并裁剪任务数据，供 AI 做优先级排序。

    Python 的职责到此为止：取数据 → 过滤 → 裁剪无关字段 → 输出最小 JSON。
    任务的排序和优先级判断由 Claude 完成。

    Args:
        tasks: 所有任务列表。
        tags: id → Tag 映射，用于解析标签名和识别循环标签。
        include_done: 是否包含已完成任务（默认 False）。
        exclude_recurring: 是否排除循环任务（默认 True）。
        project_id: 按项目过滤（可选）。
        tag_id: 按标签过滤（可选）。
        recent_days: timeSpentOnDay 只保留最近 N 天（默认 14）。

    Returns:
        精简的任务字典列表，每个字典仅含排序所需字段。
    """
    excluded_tag_ids = _find_excluded_tag_ids(tags) if tags and exclude_recurring else set()

    from datetime import datetime, timedelta, timezone
    cutoff_date = (
        datetime.now(timezone.utc) - timedelta(days=recent_days)
    ).strftime("%Y-%m-%d")

    result: list[dict] = []

    for t in tasks:
        # ---- 过滤 ----
        if not include_done and t.is_done:
            continue

        if exclude_recurring:
            # 双重信号：repeatCfgId 非空 或 带有"循环"标签
            if t.repeat_cfg_id:
                continue
            if _has_excluded_tag(t, excluded_tag_ids):
                continue

        if project_id and t.project_id != project_id:
            continue

        if tag_id and tag_id not in t.tag_ids:
            continue

        # ---- 裁剪 ----
        entry: dict = {
            "id": t.id,
            "title": t.title,
            "isDone": t.is_done,
            "timeSpent": t.time_spent,
        }

        # 标签名（解析为可读名称，过滤看板标签）
        if tags:
            tag_names = _resolve_tag_names(t.tag_ids, tags)
            if tag_names:
                entry["tags"] = tag_names

        # 项目
        if t.project_id:
            entry["projectId"] = t.project_id

        # 近期活跃（仅保留最近 N 天）
        recent = {
            d: ms
            for d, ms in t.time_spent_on_day.items()
            if d >= cutoff_date
        }
        if recent:
            entry["recentActivity"] = recent

        # 时间节点
        if t.due_day:
            entry["dueDay"] = t.due_day
        if t.deadline_day:
            entry["deadlineDay"] = t.deadline_day
        if t.modified:
            entry["modified"] = _ms_to_date_str(t.modified)
        if t.created:
            entry["created"] = _ms_to_date_str(t.created)

        # 备注（截断，仅保留前 120 字符）
        if t.notes:
            note = t.notes.strip()
            if len(note) > 500:
                note = note[:500] + "..."
            entry["notes"] = note

        result.append(entry)

    return result


def _resolve_tag_names(tag_ids: list[str], tags: dict[str, Tag]) -> list[str]:
    """将标签 ID 解析为可读名称，跳过看板内部标签。"""
    names: list[str] = []
    for tid in tag_ids:
        if tid.startswith("KANBAN_"):
            continue
        tag = tags.get(tid)
        if tag:
            names.append(tag.title)
    return names
