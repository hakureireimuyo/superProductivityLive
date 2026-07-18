"""时间范围计算等工具函数。"""

from datetime import date, datetime, timedelta
from typing import Tuple


def _start_of_day(d: date) -> int:
    """返回指定日期 00:00:00 的毫秒级时间戳。"""
    dt = datetime(d.year, d.month, d.day, 0, 0, 0)
    return int(dt.timestamp() * 1000)


def _end_of_day(d: date) -> int:
    """返回指定日期 23:59:59.999 的毫秒级时间戳。"""
    dt = datetime(d.year, d.month, d.day, 23, 59, 59, 999000)
    return int(dt.timestamp() * 1000)


def get_time_range(
    range_name: str,
    start_str: str | None = None,
    end_str: str | None = None,
) -> Tuple[int, int]:
    """根据范围名称或自定义日期字符串，返回 [start_ms, end_ms]（闭区间）。

    Args:
        range_name: today | yesterday | week | month | custom
        start_str: 自定义开始日期 (YYYY-MM-DD)，仅 range=custom 时使用。
        end_str:   自定义结束日期 (YYYY-MM-DD)，仅 range=custom 时使用。

    Returns:
        (start_timestamp_ms, end_timestamp_ms)
    """

    today = date.today()

    if range_name == "today":
        return _start_of_day(today), _end_of_day(today)

    if range_name == "yesterday":
        yesterday = today - timedelta(days=1)
        return _start_of_day(yesterday), _end_of_day(yesterday)

    if range_name == "week":
        # 本周：周一 00:00 ～ 周日 23:59
        monday = today - timedelta(days=today.weekday())
        sunday = monday + timedelta(days=6)
        return _start_of_day(monday), _end_of_day(sunday)

    if range_name == "month":
        # 本月：1 号 00:00 ～ 今天 23:59
        first_day = today.replace(day=1)
        return _start_of_day(first_day), _end_of_day(today)

    if range_name == "year":
        # 本年：1 月 1 号 00:00 ～ 今天 23:59
        first_day = today.replace(month=1, day=1)
        return _start_of_day(first_day), _end_of_day(today)

    if range_name == "custom":
        if not start_str or not end_str:
            raise ValueError("自定义时间范围需要同时提供 --start 和 --end")
        start_date = datetime.strptime(start_str, "%Y-%m-%d").date()
        end_date = datetime.strptime(end_str, "%Y-%m-%d").date()
        return _start_of_day(start_date), _end_of_day(end_date)

    raise ValueError(f"未知的时间范围: {range_name}")


def ms_to_date_str(timestamp_ms: int | None) -> str:
    """将毫秒级时间戳转换为 YYYY-MM-DD 字符串。"""
    if timestamp_ms is None or timestamp_ms == 0:
        return "-"
    dt = datetime.fromtimestamp(timestamp_ms / 1000.0)
    return dt.strftime("%Y-%m-%d")


def ms_to_datetime_str(timestamp_ms: int | None) -> str:
    """将毫秒级时间戳转换为 YYYY-MM-DD HH:MM:SS 字符串。"""
    if timestamp_ms is None or timestamp_ms == 0:
        return "-"
    dt = datetime.fromtimestamp(timestamp_ms / 1000.0)
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def range_label(range_name: str, start_ms: int, end_ms: int) -> str:
    """生成可读的时间范围描述。"""
    if range_name == "all":
        return "全部（不限时间）"
    if range_name in ("today", "yesterday"):
        return f"{ms_to_date_str(start_ms)} ({range_name})"
    if range_name == "year":
        return f"{ms_to_date_str(start_ms)} ~ {ms_to_date_str(end_ms)} (本年)"
    return f"{ms_to_date_str(start_ms)} ~ {ms_to_date_str(end_ms)}"


def shift_range_back(start_ms: int, end_ms: int) -> tuple[int, int]:
    """将时间范围向前偏移一个等长周期。

    例如：7 天范围 → 前 7 天；1 天范围 → 昨天。
    用于周期对比时自动计算对比期。
    """
    duration_ms = end_ms - start_ms
    # 以 start_ms 的前一毫秒为对比期结束，保证不重叠
    compare_end_ms = start_ms - 1
    compare_start_ms = compare_end_ms - duration_ms
    return compare_start_ms, compare_end_ms
