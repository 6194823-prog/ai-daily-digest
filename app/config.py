"""配置加载：只包含 AI 产品动态日报需要的字段。

刻意保持精简——一个作品仓库里，配置项应当和项目实际用到的东西一一对应，
而不是堆一堆和历史模块有关的开关。
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _env(key: str, default: str = "") -> str:
    value = os.getenv(key)
    return default if value is None or value.strip() == "" else value.strip()


def _env_int(key: str, default: int) -> int:
    try:
        return int(_env(key, str(default)))
    except ValueError:
        return default


def _env_float(key: str, default: float) -> float:
    try:
        return float(_env(key, str(default)))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    # 运行
    data_dir: Path
    timezone: str
    http_proxy: str
    # 企业微信智能机器人（长连接）
    aidaily_bot_id: str
    aidaily_bot_secret: str
    aidaily_hour: int
    aidaily_minute: int
    # 本机 agent CLI：负责写每日导读
    agent_cli: str
    agent_workspace: str
    agent_model: str
    agent_effort: str
    agent_permission_mode: str
    agent_max_budget_usd: float
    agent_api_key: str
    agent_base_url: str

    @property
    def aidaily_bot_enabled(self) -> bool:
        return bool(self.aidaily_bot_id and self.aidaily_bot_secret)


def load_settings() -> Settings:
    return Settings(
        data_dir=BASE_DIR / _env("DATA_DIR", "data"),
        timezone=_env("TIMEZONE", "Asia/Shanghai"),
        http_proxy=_env("HTTP_PROXY", ""),
        aidaily_bot_id=_env("AIDAILY_BOT_ID"),
        aidaily_bot_secret=_env("AIDAILY_BOT_SECRET"),
        aidaily_hour=_env_int("AIDAILY_HOUR", 8),
        aidaily_minute=_env_int("AIDAILY_MINUTE", 30),
        agent_cli=_env("AGENT_CLI"),
        agent_workspace=_env("AGENT_WORKSPACE", str(BASE_DIR)),
        agent_model=_env("AGENT_MODEL"),
        agent_effort=_env("AGENT_EFFORT"),
        agent_permission_mode=_env("AGENT_PERMISSION_MODE", "bypassPermissions"),
        agent_max_budget_usd=_env_float("AGENT_MAX_BUDGET_USD", 0),
        agent_api_key=_env("AGENT_API_KEY"),
        agent_base_url=_env("AGENT_BASE_URL"),
    )


settings = load_settings()
