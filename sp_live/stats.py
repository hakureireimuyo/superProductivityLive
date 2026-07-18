"""统计分析 — 纯数据计算，不含任务细节。

职责：接受任务列表和时间范围，返回聚合统计数据。
输出始终为可 JSON 序列化的字典/列表，不涉及 Markdown 格式化。
"""

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from .models import Project, Tag, Task
from .filters import _find_excluded_tag_ids, _has_excluded_tag


def compute_stats(
    tasks: list[Task],
    start_ms: int,
    end_ms: int,
    tags: dict[str, Tag] | None = None,
    projects: dict[str, Project] | None = None,
    *,
    exclude_recurring: bool = True,
) -> dict:
    """计算时间范围内的聚合统计数据。

    输出仅包含计数和耗时汇总——零条任务细节，结果大小不随任务数膨胀。

    Args:
        tasks: 所有任务列表。
        start_ms / end_ms: 时间范围（毫秒，闭区间）。
        tags: id → Tag 映射。None 则按 ID 输出。
        projects: id → Project 映射。None 则按 ID 输出。
        exclude_recurring: 是否排除循环任务（默认 True）。

    Returns:
        {
            "range": {"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"},
            "summary": { "totalFiltered", "createdInRange", "doneInRange",
                         "activeInRange", "timeSpentInRange" },
            "daily": [ { "date": "...", "created": N, "done": N,
                         "timeSpent": ms, "activeCount": N }, ... ],
            "byProject": [ { "id": "...", "title": "...", "taskCount": N,
                             "timeSpent": ms }, ... ],
            "byTag": [ { "id": "...", "title": "...",
                         "taskCount": N, "timeSpent": ms }, ... ]
        }
    """
    # ---- 过滤 ----
    excluded_tag_ids = _find_excluded_tag_ids(tags) if tags and exclude_recurring else set()

    filtered: list[Task] = []
    for t in tasks:
        if exclude_recurring:
            if t.repeat_cfg_id:
                continue
            if _has_excluded_tag(t, excluded_tag_ids):
                continue
        filtered.append(t)

    # ---- 日期范围 ----
    start_date = _ts_to_date(start_ms)
    end_date = _ts_to_date(end_ms)
    date_range = _gen_date_range(start_date, end_date)

    # ---- 累加器 ----
    daily_acc: dict[str, dict] = {
        d: {"created": 0, "done": 0, "timeSpent": 0, "activeCount": 0}
        for d in date_range
    }
    proj_acc: dict[str, dict] = defaultdict(
        lambda: {"taskCount": 0, "timeSpent": 0, "taskIds": set()}
    )
    tag_acc: dict[str, dict] = defaultdict(
        lambda: {"taskCount": 0, "timeSpent": 0, "taskIds": set()}
    )

    created_in_range = 0
    done_in_range = 0
    time_spent_in_range = 0
    active_task_ids: set[str] = set()

    for t in filtered:
        # 项目归属
        pid = t.project_id or ""
        # 标签归属
        for tid in t.tag_ids:
            if not tid.startswith("KANBAN_"):
                tag_acc[tid]["taskIds"].add(t.id)

        # 时间投入
        task_range_spent = 0
        for date_str, ms in t.time_spent_on_day.items():
            if start_date <= date_str <= end_date:
                task_range_spent += ms
                if date_str in daily_acc:
                    daily_acc[date_str]["timeSpent"] += ms
                    daily_acc[date_str]["activeCount"] += 1

        if task_range_spent > 0:
            time_spent_in_range += task_range_spent
            active_task_ids.add(t.id)
            proj_acc[pid]["taskIds"].add(t.id)
            proj_acc[pid]["timeSpent"] += task_range_spent
            for tid in t.tag_ids:
                if not tid.startswith("KANBAN_"):
                    tag_acc[tid]["timeSpent"] += task_range_spent

        # 创建
        if start_ms <= t.created <= end_ms:
            created_in_range += 1
            cd = _ts_to_date(t.created)
            if cd in daily_acc:
                daily_acc[cd]["created"] += 1

        # 完成
        if t.is_done and t.done_on is not None and start_ms <= t.done_on <= end_ms:
            done_in_range += 1
            dd = _ts_to_date(t.done_on)
            if dd in daily_acc:
                daily_acc[dd]["done"] += 1

    # ---- 构建输出 ----
    # 只保留有数据的日期
    daily_list = [
        {"date": d, **daily_acc[d]}
        for d in date_range
        if daily_acc[d]["created"] > 0
        or daily_acc[d]["done"] > 0
        or daily_acc[d]["timeSpent"] > 0
    ]

    # 项目：计算 taskCount，按耗时降序
    proj_list = sorted(
        [
            {
                "id": pid,
                "title": _project_name(pid, projects),
                "taskCount": len(v["taskIds"]),
                "timeSpent": v["timeSpent"],
            }
            for pid, v in proj_acc.items()
        ],
        key=lambda x: x["timeSpent"],
        reverse=True,
    )

    # 标签：计算 taskCount，按耗时降序
    tag_list = sorted(
        [
            {
                "id": tid,
                "title": _tag_name(tid, tags),
                "taskCount": len(v["taskIds"]),
                "timeSpent": v["timeSpent"],
            }
            for tid, v in tag_acc.items()
        ],
        key=lambda x: x["timeSpent"],
        reverse=True,
    )

    return {
        "range": {"start": start_date, "end": end_date},
        "summary": {
            "totalFiltered": len(filtered),
            "createdInRange": created_in_range,
            "doneInRange": done_in_range,
            "activeInRange": len(active_task_ids),
            "timeSpentInRange": time_spent_in_range,
        },
        "daily": daily_list,
        "byProject": proj_list,
        "byTag": tag_list,
    }


def compute_compare(
    tasks: list[Task],
    start_a_ms: int,
    end_a_ms: int,
    start_b_ms: int,
    end_b_ms: int,
    tags: dict[str, Tag] | None = None,
    projects: dict[str, Project] | None = None,
    *,
    exclude_recurring: bool = True,
) -> dict:
    """对比两个时间周期的统计数据。

    Args:
        tasks: 所有任务列表（会在内部过滤）。
        start_a_ms / end_a_ms: 周期 A 范围（基准）。
        start_b_ms / end_b_ms: 周期 B 范围（对比）。
        tags / projects: 映射表，用于名称解析。
        exclude_recurring: 是否排除循环任务（默认 True）。

    Returns:
        {
            "periodA": { "label": "...", ...compute_stats },
            "periodB": { "label": "...", ...compute_stats },
            "diff": {
                "createdInRange": delta,
                "doneInRange": delta,
                "activeInRange": delta,
                "timeSpentInRange": delta,
            }
        }
    """
    stats_a = compute_stats(
        tasks, start_a_ms, end_a_ms, tags, projects,
        exclude_recurring=exclude_recurring,
    )
    stats_b = compute_stats(
        tasks, start_b_ms, end_b_ms, tags, projects,
        exclude_recurring=exclude_recurring,
    )

    s_a = stats_a["summary"]
    s_b = stats_b["summary"]

    diff = {}
    for key in ("createdInRange", "doneInRange", "activeInRange", "timeSpentInRange"):
        diff[key] = s_b[key] - s_a[key]

    return {
        "periodA": {
            "label": _format_label(stats_a["range"]["start"], stats_a["range"]["end"]),
            **stats_a,
        },
        "periodB": {
            "label": _format_label(stats_b["range"]["start"], stats_b["range"]["end"]),
            **stats_b,
        },
        "diff": diff,
    }


# ---------------------------------------------------------------------------
# 内部工具
# ---------------------------------------------------------------------------

# 标签名称常量（与 filters.py 保持一致）
_EXCLUDED_TAG_NAMES = {"循环"}


def _ts_to_date(ms: int) -> str:
    """毫秒时间戳 → 'YYYY-MM-DD'（UTC）。"""
    if ms <= 0:
        return ""
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d")


def _gen_date_range(start_date: str, end_date: str) -> list[str]:
    """生成 [start_date, end_date] 之间的所有日期字符串。"""
    if not start_date or not end_date:
        return []
    try:
        s = datetime.strptime(start_date, "%Y-%m-%d").date()
        e = datetime.strptime(end_date, "%Y-%m-%d").date()
    except ValueError:
        return []
    if s > e:
        return []
    days = (e - s).days
    return [(s + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(days + 1)]


def _project_name(project_id: str, projects: dict[str, Project] | None) -> str:
    """项目 ID → 项目名称，无映射时返回 ID 本身。"""
    if not project_id:
        return "(无)"
    if projects and project_id in projects:
        return projects[project_id].title
    return project_id


def _tag_name(tag_id: str, tags: dict[str, Tag] | None) -> str:
    """标签 ID → 标签名称，无映射时返回 ID 本身。"""
    if tags and tag_id in tags:
        return tags[tag_id].title
    return tag_id


def _format_label(start: str, end: str) -> str:
    """格式化时间范围标签。"""
    if start == end:
        return start
    return f"{start} ~ {end}"
