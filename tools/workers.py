"""Số tiến trình chạy song song cho các bộ sinh và bản vẽ thử."""
import os


def workers():
    """Chừa hai nhân cho việc khác. Theo số nhân tiến trình này được dùng, nên `taskset` cũng giới hạn được."""
    usable = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 1
    return max(1, usable - 2)
