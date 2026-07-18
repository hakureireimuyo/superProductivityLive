"""Markdown 格式导出。"""

from datetime import datetime

from .filters import ReportResult
from .models import Project, Tag, Task


def export_markdown(
    tasks: list[Task],
    tags: dict[str, Tag],
    projects: dict[str, Project],
    export_type: str,
    range_label: str,
    output_path: str | None = None,
) -> str:
    """将筛选结果格式化为 Markdown 内容，可选写入文件。

    Args:
        tasks: 筛选后的任务列表。
        tags: id → Tag 映射。
        projects: id → Project 映射。
        export_type: "created" | "done" | "incomplete"
        range_label: 可读的时间范围描述。
        output_path: 可选，输出文件路径。为 None 时仅返回内容不写文件。

    Returns:
        Markdown 格式的字符串内容。
    """
    type_label_map = {
        "created": "创建的任务",
        "done": "已完成的任务",
        "incomplete": "未完成的任务",
    }
    type_label = type_label_map.get(export_type, export_type)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    lines = [
        "# 任务导出报告",
        "",
        f"**导出类型**: {type_label}",
        f"**时间范围**: {range_label}",
        f"**导出时间**: {now_str}",
        f"**任务数量**: {len(tasks)}",
        "",
        "---",
        "",
    ]

    if not tasks:
        lines.append("*没有符合条件的任务。*")
        lines.append("")
    else:
        for task in tasks:
            lines.append(f"## {task.title}")
            lines.append("")
            lines.append(f"- **创建时间**: {ms_to_date_str(task.created)}")
            if export_type == "done" or task.done_on:
                lines.append(f"- **完成时间**: {ms_to_date_str(task.done_on)}")
            lines.append(f"- **耗时**: {_format_duration(task.time_spent)}")

            tag_names = _resolve_tags(task.tag_ids, tags)
            if tag_names:
                lines.append(f"- **标签**: {', '.join(tag_names)}")
            else:
                lines.append("- **标签**: -")

            project_name = _resolve_project(task.project_id, projects)
            lines.append(f"- **项目**: {project_name}")

            if task.notes:
                lines.append("")
                lines.append("### 备注")
                lines.append("")
                lines.append(task.notes)

            lines.append("")
            lines.append("---")
            lines.append("")

    content = "\n".join(lines)

    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)

    return content


def export_report(
    result: ReportResult,
    tags: dict[str, Tag],
    projects: dict[str, Project],
    range_label: str,
    output_path: str | None = None,
    range_name: str = "today",
) -> str:
    """将日报/周报分组结果格式化为 Markdown 内容，可选写入文件。

    Args:
        result: filter_report() 返回的分组结果。
        tags: id → Tag 映射。
        projects: id → Project 映射。
        range_label: 可读的时间范围描述（如 "2026-07-16 (today)"）。
        output_path: 可选，输出文件路径。为 None 时仅返回内容不写文件。
        range_name: 范围名称（today/week/month/yesterday/custom）。

    Returns:
        Markdown 格式的字符串内容。
    """
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    time_prefix = _time_prefix(range_name)

    lines = [
        "# 工作日报",
        "",
        f"**时间范围**: {range_label}",
        f"**导出时间**: {now_str}",
        "",
        "---",
        "",
    ]

    # ---- 投入时间的任务 ----
    lines.append(f"## {time_prefix}投入时间的任务 ({len(result.active)})")
    lines.append("")
    if result.active:
        for task, day_spent in result.active:
            status = "已完成" if task.is_done else "进行中"
            lines.append(f"- **【{status}】** {task.title} — "
                         f"{time_prefix}{_format_duration(day_spent)}"
                         f" / 累计 {_format_duration(task.time_spent)}")
            tag_names = _resolve_tags(task.tag_ids, tags)
            if tag_names:
                lines.append(f"  - 标签: {', '.join(tag_names)}")
            project_name = _resolve_project(task.project_id, projects)
            if project_name and project_name != "-":
                lines.append(f"  - 项目: {project_name}")
            if task.notes:
                lines.append(_render_notes(task.notes))
            lines.append("")
    else:
        lines.append("*无*")
        lines.append("")

    # ---- 已完成 ----
    lines.append(f"## {time_prefix}完成 ({len(result.done)})")
    lines.append("")
    if result.done:
        for task in result.done:
            lines.append(f"- **{task.title}** — 耗时 {_format_duration(task.time_spent)}")
            tag_names = _resolve_tags(task.tag_ids, tags)
            if tag_names:
                lines.append(f"  - 标签: {', '.join(tag_names)}")
            project_name = _resolve_project(task.project_id, projects)
            if project_name and project_name != "-":
                lines.append(f"  - 项目: {project_name}")
            if task.notes:
                lines.append(_render_notes(task.notes))
            lines.append("")
    else:
        lines.append("*无*")
        lines.append("")

    # ---- 创建 ----
    lines.append(f"## {time_prefix}创建 ({len(result.created)})")
    lines.append("")
    if result.created:
        for task in result.created:
            done_mark = " ~~已完成~~" if task.is_done else ""
            lines.append(f"- **{task.title}**{done_mark}")
            tag_names = _resolve_tags(task.tag_ids, tags)
            if tag_names:
                lines.append(f"  - 标签: {', '.join(tag_names)}")
            project_name = _resolve_project(task.project_id, projects)
            if project_name and project_name != "-":
                lines.append(f"  - 项目: {project_name}")
            if task.notes:
                lines.append(_render_notes(task.notes))
            lines.append("")
    else:
        lines.append("*无*")
        lines.append("")

    # ---- 所有未完成 ----
    lines.append(f"## 所有未完成任务 ({len(result.incomplete)})")
    lines.append("")
    if result.incomplete:
        for task in result.incomplete:
            tag_names = _resolve_tags(task.tag_ids, tags)
            tag_str = f" — {', '.join(tag_names)}" if tag_names else ""
            lines.append(f"- **{task.title}**{tag_str}")
            if task.time_spent > 0:
                lines.append(f"  - 累计耗时: {_format_duration(task.time_spent)}")
        lines.append("")
    else:
        lines.append("*所有任务已完成。*")
        lines.append("")

    content = "\n".join(lines)

    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)

    return content


def _time_prefix(range_name: str) -> str:
    """根据范围名称返回时间前缀（今日/本周/本月/昨日）。"""
    return {
        "today": "今日",
        "yesterday": "昨日",
        "week": "本周",
        "month": "本月",
    }.get(range_name, "本范围")


def _render_notes(notes: str, indent: str = "  ") -> str:
    """渲染备注内容，支持多行。单行内容跟在冒号后，多行内容缩进展示。"""
    if not notes:
        return ""
    lines = notes.strip().split("\n")
    lines = [l for l in lines if l.strip()]
    if not lines:
        return ""
    if len(lines) == 1:
        return f"{indent}- 备注: {lines[0]}"
    result = [f"{indent}- 备注:"]
    for line in lines:
        result.append(f"{indent}  {line}")
    return "\n".join(result)


def _resolve_tags(tag_ids: list[str], tags: dict[str, Tag]) -> list[str]:
    """将标签 ID 列表解析为标签名称列表。"""
    names = []
    for tid in tag_ids:
        if tid.startswith("KANBAN_"):
            continue
        tag = tags.get(tid)
        if tag:
            names.append(tag.title)
    return names


def _resolve_project(project_id: str, projects: dict[str, Project]) -> str:
    """将项目 ID 解析为项目名称。"""
    project = projects.get(project_id)
    if project:
        return project.title
    return project_id or "-"


def _format_duration(ms: int) -> str:
    """将毫秒格式化为可读的时长。"""
    if ms <= 0:
        return "-"
    seconds = ms // 1000
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    if hours > 0:
        return f"{hours}h {minutes}m"
    return f"{minutes}m"


# 复用 utils 的函数，避免循环导入
def ms_to_date_str(timestamp_ms: int | None) -> str:
    """将毫秒级时间戳转换为 YYYY-MM-DD 字符串。"""
    if timestamp_ms is None or timestamp_ms == 0:
        return "-"
    dt = datetime.fromtimestamp(timestamp_ms / 1000.0)
    return dt.strftime("%Y-%m-%d")
