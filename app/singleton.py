"""进程级单实例锁。

飞书对同一个应用只保留一条长连接，并且把事件推给其中一条。多开会互相抢消息，
表现就是「连上了但收不到消息」——所以每个机器人进程都必须先抢到锁才允许启动。

用独占文件句柄当锁，进程退出（含崩溃）时操作系统会自动释放，
比「检查 pid 文件」可靠——后者在强杀时容易留下幽灵锁。
"""

from __future__ import annotations

import logging
import os
import subprocess
import sys
from pathlib import Path

logger = logging.getLogger(__name__)


def _owner_alive(path: Path) -> bool:
    """锁文件里记了 pid，判断那个进程是否还活着。"""
    try:
        text = path.read_text(encoding="ascii").strip()
    except OSError:
        return False
    if not text.isdigit():
        return False
    pid = int(text)
    if pid == os.getpid():
        return False
    if sys.platform != "win32":
        try:
            os.kill(pid, 0)
        except OSError:
            return False
        return True
    try:
        output = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
            capture_output=True,
            text=True,
            timeout=10,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return True
    return str(pid) in output


class InstanceLock:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._handle = None

    def acquire(self) -> bool:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        for _ in range(2):
            try:
                handle = open(self.path, "a+b")
            except OSError:
                # 连锁文件都建不出来（比如目录只读），放行并让上层自己判断
                logger.warning("锁文件无法创建：%s", self.path)
                return True
            try:
                if sys.platform == "win32":
                    import msvcrt

                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                handle.close()
                if _owner_alive(self.path):
                    return False
                # 锁在但持有者已死，清掉重来
                try:
                    self.path.unlink()
                except OSError:
                    pass
                continue
            self._handle = handle
            try:
                handle.seek(0)
                handle.truncate()
                handle.write(str(os.getpid()).encode("ascii"))
                handle.flush()
            except OSError:
                pass
            return True
        return False

    def release(self) -> None:
        handle = self._handle
        if handle is None:
            return
        self._handle = None
        try:
            if sys.platform == "win32":
                import msvcrt

                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
        try:
            handle.close()
        except OSError:
            pass
        try:
            self.path.unlink()
        except OSError:
            pass


__all__ = ["InstanceLock"]
