"""AI 产品动态 + 网络讨论：抓科技媒体文章、产品官方动态，以及 HN 真实网友评论。

为什么这么设计（实测结论）：
- 小红书 / 知乎 / 微博 / 公众号 都有强反爬：小红书返回登录墙、知乎 403、
  微博纯前端渲染、公众号无公开接口。这些在纯 HTTP 采集下抓不到，硬写只会天天报空。
- 量子位是 WordPress 站，RSS 和 REST API 都通，文章能抓正文；但评论区是关闭的，
  所以「文章底下的读者评价」在量子位拿不到。
- Hacker News 有公开 API，能按关键词搜到帖子，并抓到真实的顶层评论——
  这是目前唯一能稳定拿到「网友真实评价」的源。

因此这里的组合是：
    产品动态   来自厂商官方新闻页（如火山引擎，条目带标题+日期）
    媒体文章   来自科技博客 RSS（量子位），按产品关键词筛相关
    网友评价   来自 HN 评论（英文社区，覆盖 DeepSeek/Qwen 等更充分）
总结与观点提炼交给 agent（不走外部 LLM API）。
"""

from __future__ import annotations

import asyncio
import html as html_lib
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone

import feedparser
import httpx

from ..config import settings
from .collect import extract_news_items
from .sources import source_by_id
from .webutil import html_to_blocks

# 关注的产品 → 命中关键词。用于把泛 AI 新闻筛成「和这些产品相关」。
PRODUCTS: dict[str, tuple[str, ...]] = {
    "DeepSeek": ("deepseek", "深度求索", "deepinfer"),
    "豆包 Doubao": ("豆包", "doubao", "seedream", "seedance", "seed-audio", "火山引擎"),
    "通义千问 Qwen": ("qwen", "通义", "千问", "qoder"),
    "文心 ERNIE": ("文心", "ernie", "百度智能云", "千帆"),
    "阿里云": ("阿里云", "百炼"),
}

# 科技媒体 RSS。量子位实测可靠；机器之心 rss 返回的是网页不是真 RSS，故不列。
ARTICLE_FEEDS = (
    ("量子位", "https://www.qbitai.com/feed"),
)

# 每个源最多抓多少篇、每篇正文取多少字，控制总量与耗时
MAX_ITEMS_PER_FEED = 20
MAX_ARTICLE_BODY = 1200
MAX_ARTICLES_TO_FETCH_BODY = 5

# HN 搜索参数
HN_LOOKBACK_DAYS = 10
HN_MIN_POINTS = 1
HN_MAX_STORIES_PER_PRODUCT = 3
HN_MAX_COMMENTS = 4


def _clean(text: str, limit: int = 0) -> str:
    text = html_lib.unescape(text or "")
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    if limit and len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"
    return text


def _client() -> httpx.Client:
    return httpx.Client(
        timeout=httpx.Timeout(25.0, connect=8.0),
        proxy=settings.http_proxy or None,
        follow_redirects=True,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
            )
        },
    )


def match_products(text: str) -> list[str]:
    """返回这段文字命中了哪些关注产品。"""
    lowered = (text or "").lower()
    hits = []
    for product, keywords in PRODUCTS.items():
        if any(keyword in lowered for keyword in keywords):
            hits.append(product)
    return hits


def collect_product_news(client: httpx.Client) -> list[dict]:
    """产品官方动态（如火山引擎新闻页）。条目自带标题+日期+分类。"""
    items: list[dict] = []
    source = source_by_id("doubao-news")
    if source is None:
        return items
    try:
        response = client.get(source.url)
        if response.status_code != 200:
            return items
        blocks = html_to_blocks(response.text or "")
    except Exception:
        return items
    for entry in extract_news_items(blocks):
        items.append(
            {
                "kind": "官方动态",
                # 官方新闻都来自同一个源，统一用厂商名分组，不再按标题猜测产品，
                # 否则「命中关键词的」和「没命中的」会被拆成两组同源内容。
                "product": source.vendor,
                "title": entry["title"],
                "date": entry["date"],
                "link": source.url,
                "source": source.vendor,
                "summary": "",
            }
        )
    return items


def collect_articles(client: httpx.Client) -> list[dict]:
    """科技媒体文章，按产品关键词筛出相关的。"""
    articles: list[dict] = []
    for name, feed_url in ARTICLE_FEEDS:
        try:
            response = client.get(feed_url)
            if response.status_code != 200:
                continue
            feed = feedparser.parse(response.content)
        except Exception:
            continue
        for entry in feed.entries[:MAX_ITEMS_PER_FEED]:
            title = _clean(entry.get("title") or "")
            summary = _clean(entry.get("summary") or "")
            if not title:
                continue
            products = match_products(title + " " + summary)
            if not products:
                continue
            published = entry.get("published") or entry.get("updated") or ""
            date = ""
            if published:
                try:
                    date = datetime(*entry.get("published_parsed")[:3]).strftime("%Y-%m-%d")
                except (TypeError, ValueError):
                    date = published[:10]
            articles.append(
                {
                    "kind": "媒体文章",
                    "product": ", ".join(products),
                    "title": title,
                    "date": date,
                    "link": entry.get("link") or "",
                    "source": name,
                    "summary": summary[:160],
                }
            )
    return articles


def _fetch_article_body(client: httpx.Client, url: str) -> str:
    """抓一篇文章正文（用于让 agent 提炼观点）。失败返回空。"""
    if not url:
        return ""
    try:
        response = client.get(url)
        if response.status_code != 200:
            return ""
        blocks = html_to_blocks(response.text or "")
    except Exception:
        return ""
    # 去掉站点导航/页脚那类碎块，保留较长的正文段
    body = [b for b in blocks if len(b) >= 20]
    return _clean(" ".join(body[:40]), MAX_ARTICLE_BODY)


def collect_hn_reactions(client: httpx.Client) -> list[dict]:
    """Hacker News 上关于各产品的近期真实评论。

    为什么直接搜评论、而不是「搜帖子再取评论」：
    实测近期关于这些产品的「帖子」往往 0 评论（太新，还没人讨论），
    但站内「评论」里散落着大量真实评价——有人说 Deepseek Flash「便宜好用」、
    有人说 Qwen 本地跑「很惊艳」。直接搜评论才能把这些真实原话捞出来，
    这才是用户要的「网友评价」。豆包等中文产品在英文社区讨论少，命中 0 属正常。
    """
    cutoff = int(time.time()) - HN_LOOKBACK_DAYS * 86400
    results: list[dict] = []
    seen_texts: set[str] = set()
    for product, keywords in PRODUCTS.items():
        query = keywords[0]
        try:
            response = client.get(
                "https://hn.algolia.com/api/v1/search",
                params={
                    "query": query,
                    "tags": "comment",
                    "numericFilters": f"created_at_i>{cutoff}",
                    "hitsPerPage": HN_MAX_COMMENTS * 2,
                },
            )
            hits = (response.json() or {}).get("hits") or []
        except Exception:
            continue
        taken = 0
        for hit in hits:
            text = _clean(hit.get("comment_text") or "", 220)
            if len(text) < 20:
                continue
            # 只保留确实谈到这个产品的评论，避免关键词误命中
            if product.lower() not in text.lower() and not match_products(text):
                continue
            sig = text[:60]
            if sig in seen_texts:
                continue
            seen_texts.add(sig)
            results.append(
                {
                    "kind": "网友评价",
                    "product": product,
                    "title": _clean(hit.get("story_title") or "", 80) or "（讨论帖）",
                    "text": text,
                    "date": datetime.fromtimestamp(
                        int(hit.get("created_at_i") or 0), tz=timezone.utc
                    ).strftime("%Y-%m-%d"),
                    "hn_link": f"https://news.ycombinator.com/item?id={hit.get('objectID')}",
                    "source": "Hacker News",
                }
            )
            taken += 1
            if taken >= HN_MAX_COMMENTS:
                break
    return results


def collect_all() -> dict:
    """一次采集：产品动态 + 媒体文章 + HN 讨论。"""
    with _client() as client:
        news = collect_product_news(client)
        articles = collect_articles(client)
        # 只给前几篇相关文章抓正文，控制耗时
        for article in articles[:MAX_ARTICLES_TO_FETCH_BODY]:
            body = _fetch_article_body(client, article.get("link", ""))
            if body:
                article["body"] = body
        reactions = collect_hn_reactions(client)

    by_product: dict[str, dict[str, list[dict]]] = {}
    for bucket, items in (("动态", news), ("文章", articles), ("讨论", reactions)):
        for item in items:
            products = [p.strip() for p in item["product"].split(",") if p.strip()]
            for product in products:
                slot = by_product.setdefault(product, {"动态": [], "文章": [], "讨论": []})
                slot[bucket].append(item)

    return {
        "by_product": by_product,
        "stats": {
            "news": len(news),
            "articles": len(articles),
            "reactions": len(reactions),
        },
    }


def _now_text() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _build_summary_prompt(result: dict) -> str:
    lines = [
        "你是 AI 行业分析师。下面是今天从官方动态、科技媒体、Hacker News 讨论中",
        "采集到的 AI 产品相关内容。请用 4-6 句话写一段中文导读：",
        "1) 点出今天最值得注意的 1-2 条产品动态；",
        "2) 归纳网友/媒体的整体评价倾向（看好、质疑、观望分别是什么原因）；",
        "3) 不要编造没给出的信息。只输出导读正文，不要标题、不要分点。",
        "",
    ]
    for product, buckets in result["by_product"].items():
        lines.append(f"【{product}】")
        for item in buckets["动态"][:3]:
            lines.append(f"- 动态：{item.get('date','')} {item['title']}")
        for item in buckets["文章"][:3]:
            snippet = item.get("summary") or item.get("body") or ""
            lines.append(f"- 文章：{item['title']}（{item.get('source','')}）{snippet[:120]}")
        for item in buckets["讨论"][:2]:
            lines.append(f"- 网友评价（关于「{item['title']}」）：{item.get('text','')[:140]}")
    return "\n".join(lines)


async def _run_agent(prompt: str, timeout: float = 120.0) -> str:
    """调本机 agent CLI 跑一次，拿最终文本。失败抛异常，由调用方降级。"""
    from pathlib import Path

    from ..agent_runner import AgentRunner, resolve_cli
    from ..config import settings

    cli = resolve_cli(settings.agent_cli)
    runner = AgentRunner(
        cli=cli,
        workspace=Path(settings.agent_workspace).expanduser(),
        model=settings.agent_model,
        effort=settings.agent_effort,
        permission_mode=settings.agent_permission_mode,
        timeout=timeout,
        max_budget_usd=float(settings.agent_max_budget_usd or 0),
        api_key=settings.agent_api_key,
        base_url=settings.agent_base_url,
        # 导读只需要文字：禁掉会改动系统的工具，降低误操作风险
        disallowed_tools=("Bash", "PowerShell", "Write", "Edit", "NotebookEdit"),
    )
    final_text = ""
    async for event in runner.run(prompt):
        if event.kind == "text" and event.text.strip():
            final_text = event.text
        elif event.kind == "done":
            final_text = event.text or final_text
        elif event.kind == "error":
            raise RuntimeError(event.text or "agent 返回错误")
    return final_text.strip()


def generate_summary(result: dict) -> str:
    """用本机 agent 写导读（不走 Kimi）。失败返回空串，前端降级为无导读。"""
    if not result.get("by_product"):
        return ""
    try:
        return asyncio.run(_run_agent(_build_summary_prompt(result))).strip()
    except Exception as exc:  # noqa: BLE001
        import logging

        logging.getLogger(__name__).warning("agent 导读生成失败：%s", exc)
        return ""


def render_markdown(result: dict) -> str:
    """完整日报：导读 + 按产品分「动态/文章/网友讨论」+ 来源清单。"""
    by_product = result["by_product"]
    stats = result["stats"]
    lines: list[str] = [
        "# AI 产品动态 · 文章与评价日报",
        "",
        f"_{_now_text()} · 官方动态 {stats['news']} · 媒体文章 {stats['articles']}"
        f" · 网友讨论 {stats['reactions']}_",
        "",
    ]

    if result.get("summary"):
        lines += ["## 今日导读", "", result["summary"], ""]

    if not by_product:
        lines += ["> 今日没有采集到和关注产品相关的内容。", ""]
        return "\n".join(lines)

    for product, buckets in by_product.items():
        lines.append(f"## {product}")
        lines.append("")

        if buckets["动态"]:
            lines.append("### 官方动态")
            for item in buckets["动态"]:
                date = f"**{item['date']}** " if item.get("date") else ""
                lines.append(f"- {date}{item['title']}（来源：{item.get('source','')}）")
            lines.append("")

        if buckets["文章"]:
            lines.append("### 相关文章")
            for item in buckets["文章"]:
                lines.append(f"- [{item['title']}]({item.get('link','')}) — {item.get('source','')}")
                if item.get("summary"):
                    lines.append(f"  {item['summary'][:120]}")
            lines.append("")

        if buckets["讨论"]:
            lines.append("### 网友评价（Hacker News）")
            for item in buckets["讨论"]:
                lines.append(f"- 关于「{item['title']}」（{item.get('date','')}）[原讨论]({item.get('hn_link','')})")
                lines.append(f"  > {item.get('text','')}")
            lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## 来源清单")
    lines.append("")
    seen_sources: set[str] = set()
    for product, buckets in by_product.items():
        for item in buckets["动态"]:
            entry = f"- {item.get('source','')}（官方动态）"
            if entry not in seen_sources:
                seen_sources.add(entry)
                lines.append(entry)
        for item in buckets["文章"]:
            entry = f"- [{item.get('source','')}] {item.get('link','')}"
            if entry not in seen_sources:
                seen_sources.add(entry)
                lines.append(entry)
        for item in buckets["讨论"]:
            entry = f"- [Hacker News] {item.get('hn_link','')}"
            if entry not in seen_sources:
                seen_sources.add(entry)
                lines.append(entry)
    lines.append("")
    return "\n".join(lines)


def render_feishu_summary(result: dict) -> str:
    """飞书卡片精简版。lark_md 不支持标题/表格，只用粗体+列表。"""
    by_product = result["by_product"]
    stats = result["stats"]
    lines = [
        f"**{_now_text()} · 动态 {stats['news']} · 文章 {stats['articles']}"
        f" · 讨论 {stats['reactions']}**",
        "",
    ]
    if result.get("summary"):
        lines += [result["summary"], ""]
    if not by_product:
        lines.append("今日没有采集到和关注产品相关的内容。")
        return "\n".join(lines)

    for product, buckets in list(by_product.items())[:6]:
        lines.append(f"**{product}**")
        for item in buckets["动态"][:2]:
            date = f"{item['date']} " if item.get("date") else ""
            lines.append(f"· 动态：{date}{item['title'][:50]}")
        for item in buckets["讨论"][:1]:
            lines.append(f"· 网友说：{item.get('text','')[:70]}")
        lines.append("")
    lines.append("来源与完整文章见附件。")
    return "\n".join(lines)


def verify_sources() -> list[dict]:
    """自检：文章 RSS 源 + HN 接口是否可用。"""
    results: list[dict] = []
    with _client() as client:
        for name, url in ARTICLE_FEEDS:
            try:
                response = client.get(url)
                feed = feedparser.parse(response.content) if response.status_code == 200 else None
                count = len(feed.entries) if feed else 0
                results.append({"name": name, "url": url, "ok": count > 0, "detail": f"{count} 篇"})
            except Exception as exc:
                results.append({"name": name, "url": url, "ok": False, "detail": type(exc).__name__})
        try:
            response = client.get(
                "https://hn.algolia.com/api/v1/search_by_date",
                params={"query": "DeepSeek", "tags": "story", "hitsPerPage": 1},
            )
            results.append(
                {"name": "Hacker News", "url": "hn.algolia.com", "ok": response.status_code == 200, "detail": "OK"}
            )
        except Exception as exc:
            results.append({"name": "Hacker News", "url": "hn.algolia.com", "ok": False, "detail": type(exc).__name__})
    return results


__all__ = [
    "PRODUCTS",
    "ARTICLE_FEEDS",
    "match_products",
    "collect_product_news",
    "collect_articles",
    "collect_hn_reactions",
    "collect_all",
    "generate_summary",
    "render_markdown",
    "render_feishu_summary",
    "verify_sources",
]
