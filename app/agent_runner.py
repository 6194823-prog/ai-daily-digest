"""把一句自然语言指令交给本机的 agent CLI（无头模式）真正执行。

不自己实现 agent，只做「管道」：
- 用 stream-json 输出格式调用，逐行解析成结构化事件（干活过程 / 最终答复）
- 记住 session_id，第二轮起用 --resume 续上同一个上下文
- 可以被随时取消（Windows 下按进程树杀，避免子进程变孤儿）

调用方（飞书）只关心三件事：开工了、正在干什么、干完了给什么。
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import shutil
import subprocess
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import AsyncIterator

logger = logging.getLogger(__name__)

IS_WINDOWS = sys.platform == "win32"

# 只用于「进度提示」的短标签，太长的命令会把飞书那条状态卡撑爆
DETAIL_LIMIT = 90


@dataclass
class AgentEvent:
    """执行器吐出来的一条事件。"""

    kind: str  # session / tool / text / done / error
    session_id: str = ""
    tool: str = ""
    detail: str = ""
    text: str = ""
    is_error: bool = False
    cost_usd: float = 0.0
    duration_ms: int = 0
    num_turns: int = 0


def _clip(value: str, limit: int = DETAIL_LIMIT) -> str:
    value = " ".join(str(value or "").split())
    return value if len(value) <= limit else value[: limit - 1] + "…"


def _tool_detail(name: str, payload: dict) -> str:
    """把工具入参压成一句人话，例如 `Bash  npm test`。"""
    payload = payload or {}
    for key in ("command", "file_path", "notebook_path", "path", "pattern", "url", "query", "description"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return _clip(value)
    for value in payload.values():
        if isinstance(value, str) and value.strip():
            return _clip(value)
    return ""


def _probe(path: str) -> bool:
    """真跑一次 --version，确认这个可执行文件能用（npm 版的 .cmd/.ps1 常常只剩包壳）。"""
    try:
        result = subprocess.run(
            [path, "--version"],
            capture_output=True,
            timeout=25,
            creationflags=subprocess.CREATE_NO_WINDOW if IS_WINDOWS else 0,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return result.returncode == 0


def resolve_cli(configured: str = "") -> str:
    """找可用的 agent 可执行文件。

    优先用配置值；其次逐一探测 PATH 与常见安装位置。
    必须实际探活：Windows 上 `claude` 常常解析到一个失效的 .cmd/.ps1 包壳，
    而 ~/.local/bin/claude.exe 才是能跑的。
    """
    candidate = (configured or "").strip()
    if candidate:
        found = shutil.which(candidate) or (candidate if Path(candidate).exists() else "")
        if not found:
            raise FileNotFoundError(f"配置的 AGENT_CLI 找不到：{candidate}")
        if not _probe(found):
            raise RuntimeError(f"配置的 AGENT_CLI 无法执行（--version 失败）：{found}")
        return found

    home = Path.home()
    guesses: list[str] = []
    for name in ("claude.exe", "claude"):
        found = shutil.which(name)
        if found and Path(found).exists():
            guesses.append(found)
    for guess in (
        home / ".local" / "bin" / "claude.exe",
        home / ".local" / "bin" / "claude",
        home / ".claude" / "local" / "claude",
    ):
        if guess.exists():
            guesses.append(str(guess))

    tried: list[str] = []
    for path in dict.fromkeys(guesses):
        if _probe(path):
            return path
        tried.append(path)

    detail = "、".join(tried) if tried else "（没有找到任何候选）"
    raise FileNotFoundError(
        f"找不到可用的 agent CLI，试过：{detail}。"
        "请安装后把路径写进 .env 的 AGENT_CLI，例如 "
        "AGENT_CLI=C:\\Users\\you\\.local\\bin\\claude.exe"
    )


class AgentRunner:
    """一个 runner 可以服务多个会话，互不干扰。"""

    def __init__(
        self,
        cli: str,
        workspace: Path,
        model: str = "",
        effort: str = "",
        permission_mode: str = "bypassPermissions",
        timeout: float = 900.0,
        max_budget_usd: float = 0.0,
        api_key: str = "",
        base_url: str = "",
        system_prompt_append: str = "",
        disallowed_tools: tuple[str, ...] = (),
    ) -> None:
        self.cli = cli
        self.workspace = workspace
        self.model = model
        self.effort = effort
        self.permission_mode = permission_mode
        self.timeout = timeout
        self.max_budget_usd = max_budget_usd
        self.api_key = api_key
        self.base_url = base_url
        self.system_prompt_append = system_prompt_append
        self.disallowed_tools = disallowed_tools
        self._proc: asyncio.subprocess.Process | None = None
        self._cancelled = False

    # ---------- 进程管理 ----------

    def _env(self) -> dict[str, str]:
        env = dict(os.environ)
        if self.api_key:
            env["ANTHROPIC_API_KEY"] = self.api_key
        if self.base_url:
            env["ANTHROPIC_BASE_URL"] = self.base_url
        env.setdefault("PYTHONIOENCODING", "utf-8")
        return env

    def _build_args(self, session_id: str, resume: bool) -> list[str]:
        args = [
            self.cli,
            "--print",
            "--output-format",
            "stream-json",
            "--verbose",
            "--input-format",
            "text",
            f"--permission-mode={self.permission_mode}",
        ]
        if self.model:
            args += ["--model", self.model]
        if self.effort:
            args += ["--effort", self.effort]
        if self.max_budget_usd > 0:
            args += ["--max-budget-usd", str(self.max_budget_usd)]
        if self.system_prompt_append:
            args += ["--append-system-prompt", self.system_prompt_append]
        if self.disallowed_tools:
            args += ["--disallowedTools", " ".join(self.disallowed_tools)]
        args += ["--resume", session_id] if resume else ["--session-id", session_id]
        return args

    async def cancel(self) -> bool:
        """打断当前这一轮。返回是否真的杀掉了进程。"""
        proc = self._proc
        if proc is None or proc.returncode is not None:
            return False
        self._cancelled = True
        try:
            if IS_WINDOWS:
                # 必须按进程树杀：agent 会起 powershell/python 子进程
                await asyncio.create_subprocess_exec(
                    "taskkill",
                    "/F",
                    "/T",
                    "/PID",
                    str(proc.pid),
                    stdout=asyncio.subprocess.DEVNULL,
                    stderr=asyncio.subprocess.DEVNULL,
                )
            else:
                proc.kill()
        except ProcessLookupError:
            return False
        except Exception:
            logger.warning("取消进程失败，退回 kill()", exc_info=True)
            try:
                proc.kill()
            except ProcessLookupError:
                return False
        return True

    # ---------- 主流程 ----------

    async def run(
        self,
        prompt: str,
        session_id: str = "",
        resume: bool | None = None,
    ) -> AsyncIterator[AgentEvent]:
        """跑一轮，边跑边吐事件。最后一个事件一定是 done 或 error。"""
        sid = session_id or str(uuid.uuid4())
        should_resume = bool(session_id) if resume is None else resume
        self._cancelled = False

        async for event in self._run_once(prompt, sid, should_resume):
            yield event
            if event.kind in ("done", "error"):
                return

    async def _run_once(
        self, prompt: str, sid: str, should_resume: bool
    ) -> AsyncIterator[AgentEvent]:
        args = self._build_args(sid, should_resume)
        logger.info(
            "启动执行器（%s，session=%s）", "续接" if should_resume else "新建", sid[:8]
        )
        try:
            proc = await asyncio.create_subprocess_exec(
                *args,
                cwd=str(self.workspace),
                env=self._env(),
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                creationflags=subprocess.CREATE_NO_WINDOW if IS_WINDOWS else 0,
            )
        except FileNotFoundError:
            yield AgentEvent(
                kind="error",
                session_id=sid,
                text=f"执行器启动失败：找不到 {self.cli}",
            )
            return

        self._proc = proc
        stderr_task = asyncio.create_task(self._collect_stderr(proc))
        final_text = ""
        cost = 0.0
        duration_ms = 0
        num_turns = 0
        is_error = False
        saw_result = False

        try:
            assert proc.stdin is not None
            proc.stdin.write(prompt.encode("utf-8"))
            await proc.stdin.drain()
            proc.stdin.close()

            assert proc.stdout is not None
            async for raw in self._iter_lines(proc.stdout):
                line = raw.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    continue

                kind = data.get("type")
                if kind == "system" and data.get("subtype") == "init":
                    yield AgentEvent(kind="session", session_id=data.get("session_id") or sid)
                elif kind == "assistant":
                    for event in self._parse_assistant(data, sid):
                        if event.kind == "text":
                            final_text = event.text or final_text
                        yield event
                elif kind == "result":
                    saw_result = True
                    cost = float(data.get("total_cost_usd") or 0)
                    duration_ms = int(data.get("duration_ms") or 0)
                    num_turns = int(data.get("num_turns") or 0)
                    is_error = bool(data.get("is_error"))
                    result_text = data.get("result")
                    if isinstance(result_text, str) and result_text.strip():
                        final_text = result_text
                    sid = data.get("session_id") or sid

            await proc.wait()
        except asyncio.CancelledError:
            await self.cancel()
            raise
        finally:
            stderr_text = await stderr_task
            if self._proc is proc:
                self._proc = None

        if self._cancelled:
            yield AgentEvent(
                kind="error",
                session_id=sid,
                text="已按你的要求中断。",
                is_error=True,
            )
            return

        if not saw_result and proc.returncode not in (0, None):
            reason = _tail(stderr_text) or f"退出码 {proc.returncode}"
            # 会话丢了（换了工作目录 / 清过缓存）就自动重新开一轮
            if should_resume and _is_missing_session(reason):
                logger.info("会话 %s 已失效，重新开一轮", sid[:8])
                async for event in self._run_once(prompt, str(uuid.uuid4()), False):
                    yield event
                return
            yield AgentEvent(
                kind="error",
                session_id=sid,
                text=f"执行器异常退出：{_clip(reason, 500)}",
                is_error=True,
            )
            return

        if is_error:
            yield AgentEvent(
                kind="error",
                session_id=sid,
                text=final_text or "执行器返回错误。",
                is_error=True,
                cost_usd=cost,
                duration_ms=duration_ms,
                num_turns=num_turns,
            )
            return

        yield AgentEvent(
            kind="done",
            session_id=sid,
            text=final_text or "（执行完了，但没有输出内容）",
            cost_usd=cost,
            duration_ms=duration_ms,
            num_turns=num_turns,
        )

    def _parse_assistant(self, data: dict, sid: str) -> list[AgentEvent]:
        events: list[AgentEvent] = []
        message = data.get("message") or {}
        for block in message.get("content") or []:
            block_type = block.get("type")
            if block_type == "tool_use":
                name = block.get("name") or "tool"
                events.append(
                    AgentEvent(
                        kind="tool",
                        session_id=sid,
                        tool=name,
                        detail=_tool_detail(name, block.get("input") or {}),
                    )
                )
            elif block_type == "text":
                text = (block.get("text") or "").strip()
                if text:
                    events.append(AgentEvent(kind="text", session_id=sid, text=text))
        return events

    async def _iter_lines(self, stream: asyncio.StreamReader) -> AsyncIterator[str]:
        """按行读，但不让单行无限阻塞（agent 有时会静默很久）。"""
        while True:
            try:
                line = await asyncio.wait_for(stream.readline(), timeout=self.timeout)
            except asyncio.TimeoutError:
                logger.warning("执行器 %.0f 秒无输出，强制结束", self.timeout)
                await self.cancel()
                return
            if not line:
                return
            yield line.decode("utf-8", "replace")

    async def _collect_stderr(self, proc: asyncio.subprocess.Process) -> str:
        if proc.stderr is None:
            return ""
        chunks: list[str] = []
        size = 0
        while True:
            chunk = await proc.stderr.read(4096)
            if not chunk:
                break
            if size < 65536:
                chunks.append(chunk.decode("utf-8", "replace"))
                size += len(chunk)
        text = "".join(chunks).strip()
        if text:
            logger.debug("执行器 stderr：%s", _tail(text))
        return text


def _tail(text: str, limit: int = 800) -> str:
    text = (text or "").strip()
    return text if len(text) <= limit else "…" + text[-limit:]


def _is_missing_session(reason: str) -> bool:
    lowered = reason.lower()
    return any(
        hint in lowered
        for hint in (
            "no conversation found",
            "session not found",
            "no such session",
            "could not find session",
        )
    )
