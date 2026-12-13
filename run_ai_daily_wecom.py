"""AI 产品动态日报机器人（企业微信智能机器人 · 长连接）。

用法：
    python run_ai_daily_wecom.py             # 常驻：连企微 + 每天定时推送日报
    python run_ai_daily_wecom.py --check     # 只自检：凭证、目标会话、数据源
    python run_ai_daily_wecom.py --run-now   # 立刻跑一次并推送后退出
    python run_ai_daily_wecom.py --preview   # 只生成本地日报，不发企微

和飞书版（run_ai_daily.py）的关系：
    内容生成完全相同（都调用 app.aidaily.media：官方动态 + 科技媒体文章 + HN 评论）。
    区别只在「怎么发出去」——这个走企业微信长连接，飞书版走飞书 IM 接口。
    推送逻辑抽在 app/aidaily/wecom_push.py，所以两个入口不会各写一份。

长连接约束：企业微信一个 Bot 只允许一条长连接。此进程与「竞品机器人」若用同一个
Bot 凭证，会互相顶下线。日报建议用独立 Bot 凭证（AIDAILY_BOT_ID），或只跑其中之一。
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

logger = logging.getLogger("run_ai_daily_wecom")

STATE_FILE = "ai_daily_bot_state.json"

HELP_TEXT = """**AI 产品动态日报**

每天定时汇总阿里、字节、百度等 AI 产品的最新动态：
官方更新、科技媒体报道、Hacker News 上的真实评价，附原文链接。

**指令**
- `/run` 立刻生成并推送一次
- `/help` 看这段说明

直接把消息发给我也行，我会记住这个会话作为推送目标。"""


def _setup_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except (AttributeError, ValueError):
            pass


def _setup_logging() -> None:
    from app.config import settings

    log_dir = settings.data_dir
    log_dir.mkdir(parents=True, exist_ok=True)
    handlers: list[logging.Handler] = [
        logging.FileHandler(log_dir / "ai_daily_bot.log", encoding="utf-8")
    ]
    if sys.stderr is not None:
        handlers.append(logging.StreamHandler())
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=handlers,
    )


# ---------------------------------------------------------------- 机器人


class AiDailyBot:
    def __init__(self, bot) -> None:
        self.bot = bot

    async def handle(self, callback: dict) -> None:
        from app.wecom_bot import extract_text

        text = extract_text(callback.get("body") or {})
        command = (text or "").strip().lower()
        logger.info("收到消息：%s", (text or "<空>")[:80])

        if command in ("/help", "help", "帮助", "?"):
            await self.bot.reply_markdown(callback, HELP_TEXT)
            return

        if command in ("/run", "run", "跑一次", "立即"):
            await self.trigger(callback)
            return

        if not command:
            return

        from app.config import settings

        await self.bot.reply_markdown(
            callback,
            f"已记住这个会话，之后每天 {settings.aidaily_hour:02d}:"
            f"{settings.aidaily_minute:02d} 我会主动推送。\n\n想立刻看一次就发 `/run`。",
        )

    async def trigger(self, callback: dict) -> None:
        from app.aidaily import wecom_push

        stream_id = "ai-daily-run"
        await self.bot.reply_stream(
            callback, stream_id, "**正在汇总 AI 产品动态…**\n\n> 采集 → 总结 → 约 30-60 秒", finish=False
        )
        try:
            result, markdown, path = await asyncio.to_thread(wecom_push.build_report)
            stats = result["stats"]
            await self.bot.reply_stream(
                callback,
                stream_id,
                f"**汇总完成**\n\n> 动态 {stats['news']} · 文章 {stats['articles']}"
                f" · 讨论 {stats['reactions']}",
                finish=True,
            )
            await wecom_push.push_report(self.bot, result, markdown, path)
        except Exception as exc:
            logger.exception("手动触发失败")
            await self.bot.reply_stream(
                callback, stream_id, f"生成失败：{type(exc).__name__}: {exc}", finish=True
            )


async def schedule_loop(bot) -> None:
    """每天定时生成并推送。跟长连接跑在同一事件循环里。"""
    from app.aidaily import wecom_push
    from app.config import settings

    logger.info(
        "定时任务已启动：每天 %02d:%02d 推送 AI 日报",
        settings.aidaily_hour, settings.aidaily_minute,
    )
    while True:
        try:
            now = datetime.now(ZoneInfo(settings.timezone))
            target = now.replace(
                hour=settings.aidaily_hour, minute=settings.aidaily_minute, second=0, microsecond=0
            )
            if now >= target:
                target += timedelta(days=1)
            wait_seconds = max(30, (target - now).total_seconds())
            logger.info("下次推送：%s（%.1f 小时后）", target.strftime("%Y-%m-%d %H:%M"), wait_seconds / 3600)
            await asyncio.sleep(wait_seconds)
            try:
                await wecom_push.run_and_push(bot)
            except Exception:
                logger.exception("定时生成失败，等下一个时间点")
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("定时循环异常，60 秒后重试")
            await asyncio.sleep(60)


def build_bot():
    from app.config import settings
    from app.wecom_bot import WeComBot

    if not settings.aidaily_bot_enabled:
        raise RuntimeError("未配置 AIDAILY_BOT_ID / AIDAILY_BOT_SECRET")

    handler = AiDailyBot(None)
    bot = WeComBot(
        bot_id=settings.aidaily_bot_id,
        secret=settings.aidaily_bot_secret,
        label="AI 产品日报",
        state_file=settings.data_dir / STATE_FILE,
        on_message=handler.handle,
    )
    handler.bot = bot
    return bot, handler


def _mask(value: str) -> str:
    """凭证状态描述：只说有没有配，不打印任何字符。"""
    return "缺失" if not value else f"已配置（{len(value)} 字符）"


def _check() -> int:
    from app.aidaily import media
    from app.config import settings

    problems: list[str] = []
    print("== 企业微信凭证（AI 产品日报机器人）==")
    if settings.aidaily_bot_enabled:
        print(f"  bot_id: {_mask(settings.aidaily_bot_id)}")
        print(f"  secret: {_mask(settings.aidaily_bot_secret)}")
    else:
        problems.append("缺 AIDAILY_BOT_ID / AIDAILY_BOT_SECRET")

    print("== 数据源 ==")
    with media._client() as client:
        try:
            news = media.collect_product_news(client)
            print(f"  官方动态: {len(news)} 条")
        except Exception as exc:
            print(f"  官方动态: 失败 {type(exc).__name__}")
            problems.append("官方动态抓取失败")
        for name, url in media.ARTICLE_FEEDS:
            try:
                resp = client.get(url)
                from feedparser import parse as fp

                n = len(fp(resp.content).entries) if resp.status_code == 200 else 0
                print(f"  {name}: {n} 篇")
                if n == 0:
                    problems.append(f"{name} 无内容")
            except Exception as exc:
                print(f"  {name}: 失败 {type(exc).__name__}")

    print("== 定时 ==")
    print(f"  每天 {settings.aidaily_hour:02d}:{settings.aidaily_minute:02d}（{settings.timezone}）")

    if problems:
        print("\n== 待解决 ==")
        for item in problems:
            print(f"  ✗ {item}")
        return 1
    print("\n自检通过，可以 python run_ai_daily_wecom.py 了")
    return 0


async def _serve(bot, handler) -> None:
    scheduler = asyncio.create_task(schedule_loop(bot))
    try:
        await bot.run_forever()
    finally:
        scheduler.cancel()


def main() -> int:
    _setup_console()
    _setup_logging()

    parser = argparse.ArgumentParser(description="企业微信 AI 产品动态日报机器人")
    parser.add_argument("--check", action="store_true", help="只自检")
    parser.add_argument("--run-now", action="store_true", help="立刻生成并推送后退出")
    parser.add_argument("--preview", action="store_true", help="只生成本地日报，不发企微")
    args = parser.parse_args()

    if args.check:
        return _check()

    if args.preview:
        from app.aidaily import wecom_push

        result, markdown, path = wecom_push.build_report()
        print(f"日报：{path}")
        print(f"动态 {result['stats']['news']} · 文章 {result['stats']['articles']}"
              f" · 讨论 {result['stats']['reactions']}")
        return 0

    if args.run_now:
        from app.aidaily import wecom_push

        async def _one_shot() -> int:
            bot, _ = build_bot()
            # 必须先建立长连接才能发消息：run_forever 会循环维持连接，
            # 这里把它挂到后台任务，等 connected 再推，推完取消。
            task = asyncio.create_task(bot.run_forever())
            try:
                for _ in range(60):
                    if getattr(bot, "connected", False):
                        break
                    await asyncio.sleep(0.5)
                if not getattr(bot, "connected", False):
                    print("长连接未能建立，检查 Bot ID / Secret 与网络", file=sys.stderr)
                    return 1
                sent = await wecom_push.run_and_push(bot)
                print(f"已推送 {sent} 条消息")
                return 0 if sent else 1
            finally:
                task.cancel()

        try:
            return asyncio.run(_one_shot())
        except Exception as exc:
            print(f"失败：{type(exc).__name__}: {exc}", file=sys.stderr)
            return 1

    from app.config import settings
    from app.singleton import InstanceLock

    lock = InstanceLock(settings.data_dir / "ai_daily_bot.lock")
    if not lock.acquire():
        print("已有 AI 日报机器人在运行，多开会互相踢掉长连接。", file=sys.stderr)
        return 3

    try:
        bot, handler = build_bot()
        asyncio.run(_serve(bot, handler))
    except KeyboardInterrupt:
        pass
    finally:
        lock.release()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
