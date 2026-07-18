"""Super Productivity 数据导出工具（基于 Local REST API）— 程序入口。

每次运行自动连接 Super Productivity Local REST API 获取最新数据，
无需手动导出 JSON 文件。

用法示例:

    # 今日工作日报（默认）
    sp-live

    # 本周工作周报
    sp-live -r week

    # 昨日/本月
    sp-live -r yesterday
    sp-live -r month

    # 自定义时间范围
    sp-live -s 2026-07-10 -e 2026-07-16

    # 指定导出类型
    sp-live -t done -r today
    sp-live -t created -r week
    sp-live -t incomplete

    # 指定输出文件
    sp-live -o my_report.md

    # 自定义 API 地址
    sp-live --base-url http://127.0.0.1:3876
"""

import argparse
import sys

from .client import ApiClient, ApiError
from .exporter import export_markdown, export_report
from .filters import filter_report, filter_tasks
from .stats import compute_compare, compute_stats
from .utils import get_time_range, range_label, shift_range_back


def _generate_output_name(export_type: str, range_name: str) -> str:
    """自动生成输出文件名，例如 done_today.md。"""
    type_part = {
        "created": "created",
        "done": "done",
        "incomplete": "incomplete",
        "report": "report",
        "stats": "stats",
        "compare": "compare",
        "queue": "queue",
    }.get(export_type, export_type)
    return f"{type_part}_{range_name}.md"


def _fmt_ms(ms: int) -> str:
    """毫秒 → 可读时长（用于 info 日志）。"""
    if ms <= 0:
        return "0m"
    s = ms // 1000
    h = s // 3600
    m = (s % 3600) // 60
    if h > 0:
        return f"{h}h{m}m"
    return f"{m}m"


def main(argv: list[str] | None = None) -> None:
    """命令行入口。"""
    # 强制 UTF-8 输出，避免 Windows 终端中文乱码
    sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        prog="sp-live",
        description="Super Productivity 数据导出工具 — 基于 Local REST API，自动获取最新数据。",
    )

    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:3876",
        help="Super Productivity Local REST API 地址（默认 http://127.0.0.1:3876）。",
    )
    parser.add_argument(
        "--type", "-t",
        choices=["created", "done", "incomplete", "report", "queue", "stats", "compare"],
        default="report",
        help="导出类型: report（日报/周报，默认）| created | done | incomplete | queue（任务队列）| stats（统计分析）| compare（周期对比）",
    )
    parser.add_argument(
        "--range", "-r",
        choices=["today", "yesterday", "week", "month", "year"],
        default="today",
        help="预设时间范围，默认 today。与 --start/--end 互斥。",
    )
    parser.add_argument(
        "--start", "-s",
        default=None,
        help="自定义开始日期 (YYYY-MM-DD)。需同时指定 --end。",
    )
    parser.add_argument(
        "--end", "-e",
        default=None,
        help="自定义结束日期 (YYYY-MM-DD)。需同时指定 --start。",
    )
    parser.add_argument(
        "--output", "-o",
        default=None,
        help="可选，输出 Markdown 文件路径。不指定时仅输出到控制台。",
    )

    # queue 专属参数
    parser.add_argument(
        "--include-done",
        action="store_true",
        default=False,
        help="(queue) 包含已完成任务。默认排除。",
    )
    parser.add_argument(
        "--keep-recurring",
        action="store_true",
        default=False,
        help="(queue) 保留循环任务。默认排除。",
    )
    parser.add_argument(
        "--project",
        default=None,
        help="(queue) 按项目 ID 过滤。",
    )
    parser.add_argument(
        "--tag",
        default=None,
        help="(queue) 按标签 ID 过滤。",
    )

    # compare 专属参数
    parser.add_argument(
        "--compare-start",
        default=None,
        help="(compare) 对比期开始日期 (YYYY-MM-DD)。不指定则自动取等长前推周期。",
    )
    parser.add_argument(
        "--compare-end",
        default=None,
        help="(compare) 对比期结束日期 (YYYY-MM-DD)。需同时指定 --compare-start。",
    )

    args = parser.parse_args(argv)

    # ---- 1. 连接 API 并 fetch 数据 ----
    client = ApiClient(base_url=args.base_url)

    # Health check
    try:
        health = client.check_health()
    except ApiError as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)

    if not health.get("rendererReady", False):
        print(
            "错误: Super Productivity API 已响应但渲染器未就绪。\n"
            "请等待应用完全启动后再试。",
            file=sys.stderr,
        )
        sys.exit(1)

    print(f"[info] 已连接到 Super Productivity API ({args.base_url})")

    # Fetch all data
    try:
        data = client.fetch_all()
    except ApiError as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"[info] 共加载 {len(data.tasks)} 个任务, {len(data.tags)} 个标签, {len(data.projects)} 个项目")

    # ---- 2. 确定时间范围 ----
    if args.type in ("incomplete", "queue"):
        if args.start or args.end:
            print(f"提示: --type {args.type} 会忽略时间范围参数。", file=sys.stderr)
        range_name = "all"
        start_ms, end_ms = 0, 0
    else:
        if args.range and (args.start or args.end):
            print("错误: --range 与 --start/--end 不能同时使用。", file=sys.stderr)
            sys.exit(1)

        if args.range:
            range_name = args.range
            start_ms, end_ms = get_time_range(range_name)
        elif args.start and args.end:
            range_name = "custom"
            start_ms, end_ms = get_time_range("custom", start_str=args.start, end_str=args.end)
        else:
            print(
                "错误: 必须指定 --range (today|yesterday|week|month) "
                "或同时指定 --start 和 --end。",
                file=sys.stderr,
            )
            sys.exit(1)

    # ---- 3. 筛选 / 计算 ----
    if args.type == "queue":
        from .filters import filter_for_queue

        queue_data = filter_for_queue(
            tasks=data.tasks,
            tags=data.tags,
            include_done=args.include_done,
            exclude_recurring=not args.keep_recurring,
            project_id=args.project,
            tag_id=args.tag,
        )
        print(f"[info] 队列任务: {len(queue_data)} 个（过滤后）")
        label = "任务队列（不限时间）"
    elif args.type == "stats":
        stats_data = compute_stats(
            tasks=data.tasks,
            start_ms=start_ms,
            end_ms=end_ms,
            tags=data.tags,
            projects=data.projects,
        )
        label = range_label(range_name, start_ms, end_ms)
        print(
            f"[info] 统计: 活跃 {stats_data['summary']['activeInRange']} | "
            f"完成 {stats_data['summary']['doneInRange']} | "
            f"创建 {stats_data['summary']['createdInRange']} | "
            f"耗时 {_fmt_ms(stats_data['summary']['timeSpentInRange'])}"
        )
    elif args.type == "compare":
        # 周期 A: 使用主时间参数
        # 周期 B: 显式指定 或 自动前推等长周期
        if args.compare_start and args.compare_end:
            cmp_start_ms, cmp_end_ms = get_time_range(
                "custom", start_str=args.compare_start, end_str=args.compare_end
            )
        else:
            cmp_start_ms, cmp_end_ms = shift_range_back(start_ms, end_ms)

        compare_data = compute_compare(
            tasks=data.tasks,
            start_a_ms=start_ms,
            end_a_ms=end_ms,
            start_b_ms=cmp_start_ms,
            end_b_ms=cmp_end_ms,
            tags=data.tags,
            projects=data.projects,
        )
        label = (
            f"A: {compare_data['periodA']['label']}  "
            f"vs  B: {compare_data['periodB']['label']}"
        )
        s_a = compare_data["periodA"]["summary"]
        s_b = compare_data["periodB"]["summary"]
        print(
            f"[info] 周期A: 活跃 {s_a['activeInRange']} | "
            f"完成 {s_a['doneInRange']} | "
            f"创建 {s_a['createdInRange']} | "
            f"耗时 {_fmt_ms(s_a['timeSpentInRange'])}"
        )
        print(
            f"[info] 周期B: 活跃 {s_b['activeInRange']} | "
            f"完成 {s_b['doneInRange']} | "
            f"创建 {s_b['createdInRange']} | "
            f"耗时 {_fmt_ms(s_b['timeSpentInRange'])}"
        )
    elif args.type == "report":
        result = filter_report(
            tasks=data.tasks,
            start_ms=start_ms,
            end_ms=end_ms,
            tags=data.tags,
        )
        total = len(result.active) + len(result.done) + len(result.created)
        print(f"[info] 筛选结果: 投入时间 {len(result.active)} | 完成 {len(result.done)} | 创建 {len(result.created)} | 未完成 {len(result.incomplete)}")
    else:
        filtered = filter_tasks(
            tasks=data.tasks,
            export_type=args.type,
            start_ms=start_ms,
            end_ms=end_ms,
            tags=data.tags,
        )
        print(f"[info] 筛选结果: {len(filtered)} 个任务")

    # ---- 4. 导出 ----
    label = range_label(range_name, start_ms, end_ms)
    if args.type in ("queue", "stats", "compare"):
        import json

        if args.type == "queue":
            payload = queue_data
        elif args.type == "stats":
            payload = stats_data
        elif args.type == "compare":
            payload = compare_data
        else:
            payload = {}
        content = json.dumps(payload, ensure_ascii=False, indent=2)
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(content)
    elif args.type == "report":
        content = export_report(
            result=result,
            tags=data.tags,
            projects=data.projects,
            range_label=label,
            output_path=args.output,
            range_name=range_name,
        )
    else:
        content = export_markdown(
            tasks=filtered,
            tags=data.tags,
            projects=data.projects,
            export_type=args.type,
            range_label=label,
            output_path=args.output,
        )

    # 输出到控制台
    print(content)

    if args.output:
        print(f"[info] 已导出到: {args.output}")


if __name__ == "__main__":
    main()
