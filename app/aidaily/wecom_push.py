"""AI 产品动态日报 · 企业微信推送适配器。

为什么单独成文件、而不写进 run_ai_daily.py：
    推送渠道是可替换的。飞书和企微的发送方式完全不同（飞书走 im/v1/messages，
    企微走长连接的 aibot_send_msg），但「采集 + 总结 + 渲染」是同一套。
    把推送抽出来，换渠道时只改这里，不动内容生成逻辑。

关于长连接：
    企业微信一个 Bot 只允许一条长连接。这个模块不自己建连接，
    只接收一个已经连上的 WeComBot 实例来发送——这样它能安全地挂在
    run_competitor_bot.py / run_bot.py 那条已存在的连接里，不冲突。
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from pathlib import Path

from ..config import settings
from . import media

logger = logging.getLogger(__name__)


def report_path() -> Path:
    """日报落盘路径。带时分，避免同一天多次运行互相覆盖。"""
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d-%H%M")
    directory = settings.data_dir / "aidaily" / "reports"
    directory.mkdir(parents=True, exist_ok=True)
    return directory / f"ai-daily-{stamp}.md"


def build_report(with_summary: bool = True) -> tuple[dict, str, Path]:
    """采集 + 总结 + 渲染 + 落盘。返回 (结果, markdown, 路径)。"""
    result = media.collect_all()
    if with_summary and result["by_product"]:
        result["summary"] = media.generate_summary(result)
    else:
        result["summary"] = ""
    markdown = media.render_markdown(result)
    path = report_path()
    path.write_text(markdown, encoding="utf-8")
    return result, markdown, path


def _total(result: dict) -> int:
    stats = result["stats"]
    return stats["news"] + stats["articles"] + stats["reactions"]


async def push_report(bot, result: dict, markdown: str, path: Path) -> int:
    """推送日报：摘要卡片（markdown）→ 完整报告（文件）。返回送达条数。

    为什么摘要和完整报告分两条发：
    企业微信 markdown 单条上限约 19000 字节，整份日报可能超；
    而且聊天窗口里先看摘要、需要细节再下载文件，体验更好。
    """
    if _total(result) == 0:
        try:
            await bot.send_markdown(
                f"**AI 产品动态日报 · {datetime.now(timezone.utc).strftime('%Y-%m-%d')}**\n\n"
                "今日暂无和关注产品相关的新内容，监控正常。"
            )
            return 1
        except Exception:
            logger.exception("发送空日报提示失败")
            return 0

    sent = 0
    try:
        await bot.send_markdown(media.render_feishu_summary(result))
        sent += 1
    except Exception:
        logger.exception("推送摘要失败（可能还没人给机器人发过消息）")
        return 0

    try:
        media_id = await bot.upload_media(path)
        await bot.send_media(media_id, "file")
        sent += 1
    except Exception as exc:
        logger.warning("报告文件发送失败：%s；改为把正文塞进 markdown 兜底", exc)
        try:
            await bot.send_markdown(f"完整日报（文件发送失败）：\n\n{markdown[:8000]}")
            sent += 1
        except Exception:
            logger.exception("兜底发送日报失败")

    logger.info("AI 日报已推送 %s 条消息", sent)
    return sent


async def run_and_push(bot, with_summary: bool = True) -> int:
    """一次完整流程：出报告 + 推送。给定时任务和 --run-now 共用。

    build_report 内部会 asyncio.run() 去调 agent 写导读；如果这里直接用
    协程调用，就会撞上「已有事件循环」的错误。所以丢到线程里跑，隔离事件循环。
    """
    result, markdown, path = await asyncio.to_thread(build_report, with_summary)
    return await push_report(bot, result, markdown, path)


__all__ = ["build_report", "push_report", "run_and_push", "report_path"]
