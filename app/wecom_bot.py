"""企业微信智能机器人长连接的通用客户端。

为什么单独抽一层而不是改 `app/bot.py`：那个文件跟「AI 日报」的业务逻辑（digest、
wecom 渲染）绑在一起。这里要的是通用的「收消息 → 调模型/跑任务 → 把结果和文件发回去」，
两个新机器人共用一套，不各自复制一遍长连接代码。

协议要点（官方文档 path/101463）：
- 连接 `wss://openws.work.weixin.qq.com`，发 `aibot_subscribe` 用 bot_id + secret 鉴权
- 每 30 秒发 `ping` 保活；超时服务端会主动断开
- `aibot_msg_callback` 收消息，`aibot_respond_msg` 回复（req_id 要透传回调里的）
- `aibot_send_msg` 主动推送，**前提是用户先给机器人发过消息**
- 图片/文件走三步分片上传拿 media_id，分片 ≤512KB（base64 编码前）
- 一个机器人同时只能有一条长连接，新连接会踢掉旧连接

三个容易踩的坑，这里都做了处理：
1. 同一回调的所有流式刷新必须复用同一个 `req_id` 和 `stream.id`，否则会刷出多条消息
2. 流式消息从首次发送起 10 分钟内必须 `finish=true`，否则自动结束
3. 单会话限流 30 条/分钟，所以推送前要限速，而不是一口气把图全发出去
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import logging
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Coroutine

import websockets

logger = logging.getLogger(__name__)

WS_URL = "wss://openws.work.weixin.qq.com"
HEARTBEAT_SECONDS = 25

# 分片上限 512KB（base64 编码前），留余量取 400KB；最多 100 片
CHUNK_BYTES = 400 * 1024
MAX_CHUNKS = 100
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_FILE_BYTES = 20 * 1024 * 1024

# markdown 单条上限 20480 字节；中文一个字 3 字节
MAX_MARKDOWN_BYTES = 19000

# 文档明确写的限制：单会话 30 条/分钟
MIN_SEND_INTERVAL = 2.1

# 流式消息 10 分钟内必须 finish；提前 60 秒收尾，避免卡在边界上
STREAM_DEADLINE_SECONDS = 9 * 60

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif"}


def _req_id() -> str:
    return uuid.uuid4().hex[:16]


def truncate_bytes(text: str, limit: int = MAX_MARKDOWN_BYTES) -> str:
    encoded = text.encode("utf-8")
    if len(encoded) <= limit:
        return text
    cut = encoded[:limit].decode("utf-8", "ignore")
    return cut.rsplit("\n", 1)[0] + "\n\n…（内容过长已截断）"


def media_kind_for(path: Path) -> str:
    return "image" if path.suffix.lower() in IMAGE_SUFFIXES else "file"


class WeComBot:
    """一个企业微信智能机器人的长连接客户端。"""

    def __init__(
        self,
        bot_id: str,
        secret: str,
        label: str,
        state_file: Path,
        on_message: Callable[[dict], Coroutine[Any, Any, None]],
    ) -> None:
        if not bot_id or not secret:
            raise ValueError(f"{label} 缺 bot_id / secret")
        self.bot_id = bot_id
        self.secret = secret
        self.label = label
        self.state_file = state_file
        self.on_message = on_message
        self.ws: Any = None
        self.connected = False
        self._pending: dict[str, asyncio.Future] = {}
        self._state = self._load_state()
        self._last_send = 0.0
        self._seen_msgids: dict[str, float] = {}

    # ------------------------------------------------------------ 状态

    def _load_state(self) -> dict:
        if not self.state_file.exists():
            return {}
        try:
            return json.loads(self.state_file.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}

    def _save_state(self, **updates: Any) -> None:
        self._state.update(updates)
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.state_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._state, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.state_file)

    @property
    def target(self) -> tuple[str, int]:
        """推送目标 (chatid, chat_type)。群聊优先——定时报告发群里更有用。"""
        chatid = str(self._state.get("chatid") or "")
        chat_type = int(self._state.get("chat_type") or 0)
        if chatid and chat_type in (1, 2):
            return chatid, chat_type
        userid = str(self._state.get("userid") or "")
        return userid, 1

    def remember(self, chatid: str, chattype: str, userid: str) -> None:
        """记住会话，作为后续主动推送的目标。

        文档要求「用户先给机器人发消息，后续才能主动推送」，所以这个会话既是
        推送地址，也是「可以推送」的前提。
        """
        if userid and userid != self._state.get("userid"):
            self._save_state(userid=userid)
        if not chatid:
            return
        chat_type = 2 if chattype == "group" else 1
        if self._state.get("chatid") == chatid and int(self._state.get("chat_type") or 0) == chat_type:
            return
        self._save_state(chatid=chatid, chat_type=chat_type)
        logger.info("[%s] 已记录推送会话 type=%s", self.label, chat_type)

    # ------------------------------------------------------------ 连接

    async def run_forever(self) -> None:
        backoff = 5
        while True:
            try:
                await self._session()
                backoff = 5
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.warning(
                    "[%s] 长连接中断：%s，%s 秒后重连",
                    self.label, exc or type(exc).__name__, backoff,
                )
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 30)

    async def _session(self) -> None:
        async with websockets.connect(WS_URL, ping_interval=None, max_size=2 ** 22) as ws:
            self.ws = ws
            await self._subscribe(ws)
            self.connected = True
            logger.info("[%s] 长连接已建立", self.label)
            heartbeat = asyncio.create_task(self._heartbeat(ws))
            try:
                async for raw in ws:
                    await self._dispatch(raw)
            finally:
                heartbeat.cancel()
                self.connected = False
                self.ws = None
                for future in self._pending.values():
                    if not future.done():
                        future.set_exception(ConnectionError("长连接已断开"))
                self._pending.clear()

    async def _subscribe(self, ws) -> None:
        await ws.send(
            json.dumps(
                {
                    "cmd": "aibot_subscribe",
                    "headers": {"req_id": _req_id()},
                    "body": {"bot_id": self.bot_id, "secret": self.secret},
                },
                ensure_ascii=False,
            )
        )
        raw = await asyncio.wait_for(ws.recv(), timeout=20)
        data = json.loads(raw)
        if data.get("errcode") != 0:
            raise RuntimeError(f"订阅失败：{data}")

    async def _heartbeat(self, ws) -> None:
        while True:
            await asyncio.sleep(HEARTBEAT_SECONDS)
            try:
                await ws.send(json.dumps({"cmd": "ping", "headers": {"req_id": _req_id()}}))
            except Exception:
                return

    async def _dispatch(self, raw: Any) -> None:
        try:
            data = json.loads(raw)
        except (TypeError, ValueError):
            return
        command = data.get("cmd")
        if command == "aibot_msg_callback":
            await self._on_msg_callback(data)
        elif command == "aibot_event_callback":
            await self._on_event_callback(data)
        else:
            self._resolve(data)

    def _resolve(self, data: dict) -> None:
        request_id = (data.get("headers") or {}).get("req_id")
        future = self._pending.pop(request_id, None) if request_id else None
        if future and not future.done():
            future.set_result(data)

    def _is_duplicate(self, msgid: str) -> bool:
        """事件排重。文档给了 msgid 用于去重，重投不处理，否则会生成两份 PRD。"""
        if not msgid:
            return False
        now = time.time()
        self._seen_msgids = {k: v for k, v in self._seen_msgids.items() if now - v < 600}
        if msgid in self._seen_msgids:
            logger.info("[%s] 跳过重复消息 %s", self.label, msgid[:12])
            return True
        self._seen_msgids[msgid] = now
        return False

    async def _on_msg_callback(self, data: dict) -> None:
        body = data.get("body") or {}
        if self._is_duplicate(str(body.get("msgid") or "")):
            return
        userid = (body.get("from") or {}).get("userid") or ""
        chatid = body.get("chatid") or ""
        chattype = body.get("chattype") or "single"
        self.remember(chatid, chattype, userid)
        try:
            await self.on_message(data)
        except Exception:
            logger.exception("[%s] 处理消息失败", self.label)

    async def _on_event_callback(self, data: dict) -> None:
        body = data.get("body") or {}
        event = body.get("event") or {}
        event_type = event.get("eventtype")
        userid = (body.get("from") or {}).get("userid") or ""
        chatid = body.get("chatid") or ""
        chattype = body.get("chattype") or "single"
        self.remember(chatid, chattype, userid)

        if event_type == "disconnected_event":
            logger.warning("[%s] 连接被新连接顶替，准备重连", self.label)
            if self.ws:
                await self.ws.close()
            return

        if event_type == "enter_chat":
            # 欢迎语必须在 5 秒内发，超时发不出去
            await self.respond_welcome(
                data,
                {"msgtype": "text", "text": {"content": self.welcome_text()}},
            )

    def welcome_text(self) -> str:
        return "你好，我是智能助手。直接发需求给我就行。"

    # ------------------------------------------------------------ 发送底层

    async def _throttle(self) -> None:
        """单会话 30 条/分钟，主动限速留出余量。"""
        elapsed = time.time() - self._last_send
        if elapsed < MIN_SEND_INTERVAL:
            await asyncio.sleep(MIN_SEND_INTERVAL - elapsed)
        self._last_send = time.time()

    async def _send_cmd(self, command: str, body: dict, timeout: float = 30.0) -> dict:
        if not self.ws:
            raise RuntimeError(f"[{self.label}] 长连接未建立")
        request_id = _req_id()
        future: asyncio.Future = asyncio.get_running_loop().create_future()
        self._pending[request_id] = future
        try:
            await self.ws.send(
                json.dumps(
                    {"cmd": command, "headers": {"req_id": request_id}, "body": body},
                    ensure_ascii=False,
                )
            )
            data = await asyncio.wait_for(future, timeout)
        finally:
            self._pending.pop(request_id, None)
        if data.get("errcode") not in (0, None):
            raise RuntimeError(f"{command} 失败：{data.get('errcode')} {data.get('errmsg')}")
        return data

    async def _respond(self, callback: dict, body: dict) -> None:
        """回复某次回调。req_id 必须透传回调里的，否则关联不上。"""
        if not self.ws:
            return
        request_id = (callback.get("headers") or {}).get("req_id")
        if not request_id:
            return
        await self.ws.send(
            json.dumps(
                {"cmd": "aibot_respond_msg", "headers": {"req_id": request_id}, "body": body},
                ensure_ascii=False,
            )
        )

    async def respond_welcome(self, callback: dict, body: dict) -> None:
        if not self.ws:
            return
        request_id = (callback.get("headers") or {}).get("req_id")
        if not request_id:
            return
        await self.ws.send(
            json.dumps(
                {"cmd": "aibot_respond_welcome_msg", "headers": {"req_id": request_id}, "body": body},
                ensure_ascii=False,
            )
        )

    # ------------------------------------------------------------ 回复（被动）

    async def reply_markdown(self, callback: dict, markdown: str) -> None:
        await self._respond(
            callback,
            {"msgtype": "markdown", "markdown": {"content": truncate_bytes(markdown)}},
        )

    async def reply_text(self, callback: dict, text: str) -> None:
        await self._respond(callback, {"msgtype": "text", "text": {"content": text[:4000]}})

    async def reply_stream(
        self, callback: dict, stream_id: str, content: str, finish: bool = False
    ) -> None:
        """流式回复。同一 stream_id 反复推送会原地更新同一条消息。"""
        await self._respond(
            callback,
            {
                "msgtype": "stream",
                "stream": {"id": stream_id, "finish": finish, "content": content[:4000]},
            },
        )

    async def reply_media(self, callback: dict, media_id: str, kind: str = "file") -> None:
        await self._respond(callback, {"msgtype": kind, kind: {"media_id": media_id}})

    # ------------------------------------------------------------ 推送（主动）

    async def send_markdown(
        self, markdown: str, chatid: str | None = None, chat_type: int | None = None
    ) -> dict:
        target, target_type = self.target
        target = chatid or target
        target_type = chat_type or target_type
        if not target:
            raise RuntimeError(
                f"[{self.label}] 还不知道推给谁：先在企业微信里给机器人发一句话"
            )
        await self._throttle()
        await self._send_cmd(
            "aibot_send_msg",
            {
                "chatid": target,
                "chat_type": target_type,
                "msgtype": "markdown",
                "markdown": {"content": truncate_bytes(markdown)},
            },
        )
        return {"ok": True, "chatid": target, "chat_type": target_type}

    async def send_media(
        self,
        media_id: str,
        kind: str = "file",
        chatid: str | None = None,
        chat_type: int | None = None,
    ) -> dict:
        target, target_type = self.target
        target = chatid or target
        target_type = chat_type or target_type
        if not target:
            raise RuntimeError(f"[{self.label}] 还不知道推给谁")
        await self._throttle()
        await self._send_cmd(
            "aibot_send_msg",
            {"chatid": target, "chat_type": target_type, "msgtype": kind, kind: {"media_id": media_id}},
        )
        return {"ok": True, "chatid": target}

    # ------------------------------------------------------------ 上传素材

    async def upload_media(self, path: Path) -> str:
        """三步分片上传，返回 media_id（3 天内有效）。

        分片乱序、重复上传都幂等，所以这里不需要复杂的重传逻辑；
        失败就整次重来，比维护半截会话简单可靠。
        """
        data = path.read_bytes()
        kind = media_kind_for(path)
        limit = MAX_IMAGE_BYTES if kind == "image" else MAX_FILE_BYTES
        if len(data) > limit:
            raise ValueError(f"{path.name} 超过 {limit // 1024 // 1024}MB 上限")
        if len(data) < 5:
            raise ValueError(f"{path.name} 太小，服务端要求至少 5 字节")

        chunks = [data[i : i + CHUNK_BYTES] for i in range(0, len(data), CHUNK_BYTES)]
        if len(chunks) > MAX_CHUNKS:
            raise ValueError(f"{path.name} 分片数 {len(chunks)} 超过 {MAX_CHUNKS}")

        init = await self._send_cmd(
            "aibot_upload_media_init",
            {
                "type": kind,
                "filename": path.name,
                "total_size": len(data),
                "total_chunks": len(chunks),
                "md5": hashlib.md5(data).hexdigest(),
            },
        )
        upload_id = (init.get("body") or {}).get("upload_id")
        if not upload_id:
            raise RuntimeError(f"上传初始化没拿到 upload_id：{init}")

        for index, chunk in enumerate(chunks):
            await self._send_cmd(
                "aibot_upload_media_chunk",
                {
                    "upload_id": upload_id,
                    "chunk_index": index,
                    "base64_data": base64.b64encode(chunk).decode("ascii"),
                },
                timeout=60.0,
            )

        done = await self._send_cmd("aibot_upload_media_finish", {"upload_id": upload_id}, timeout=60.0)
        media_id = (done.get("body") or {}).get("media_id")
        if not media_id:
            raise RuntimeError(f"上传结束没拿到 media_id：{done}")
        logger.info("[%s] 已上传 %s（%s，%.0f KB）", self.label, path.name, kind, len(data) / 1024)
        return media_id

    async def send_file(
        self, path: Path, chatid: str | None = None, chat_type: int | None = None
    ) -> bool:
        """上传并发送本地文件。失败返回 False，由调用方决定要不要降级成文字。"""
        try:
            media_id = await self.upload_media(path)
            await self.send_media(media_id, media_kind_for(path), chatid, chat_type)
            return True
        except Exception:
            logger.exception("[%s] 发送文件失败：%s", self.label, path.name)
            return False


# ------------------------------------------------------------ 消息解析辅助


def extract_text(body: dict) -> str:
    """取消息里的纯文本。

    群聊 @机器人 时 content 形如 `@RobotA hello`，这里把开头的 @ 去掉。
    """
    msgtype = body.get("msgtype")
    if msgtype == "text":
        text = str((body.get("text") or {}).get("content") or "")
    elif msgtype == "mixed":
        parts = []
        for item in (body.get("mixed") or {}).get("msg_item") or []:
            if item.get("msgtype") == "text":
                parts.append(str((item.get("text") or {}).get("content") or ""))
        text = "".join(parts)
    else:
        return ""

    import re

    text = re.sub(r"^@\S+\s*", "", text.strip())
    return text.strip()


__all__ = [
    "WeComBot",
    "extract_text",
    "truncate_bytes",
    "media_kind_for",
    "STREAM_DEADLINE_SECONDS",
]
