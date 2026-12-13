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
# 覆盖国内外主流 AI 产品，这样日报每天都有真实内容，而不是只盯几个冷清的源。
PRODUCTS: dict[str, tuple[str, ...]] = {
    "OpenAI / GPT": ("openai", "gpt", "chatgpt", "gpt-6", "gpt-5"),
    "Anthropic / Claude": ("anthropic", "claude"),
    "Google / Gemini": ("gemini", "deepmind", "google ai"),
    "DeepSeek": ("deepseek", "深度求索", "deepinfer"),
    "通义千问 Qwen": ("qwen", "通义", "千问", "qoder"),
    "豆包 Doubao": ("豆包", "doubao", "seedream", "seedance", "火山引擎"),
    "文心 ERNIE": ("文心", "ernie", "百度智能云", "千帆"),
}

# 科技媒体 RSS。都是实测有近期内容的源；机器之心/36氪的 rss 返回空或非真 RSS，故不列。
ARTICLE_FEEDS = (
    ("量子位", "https://www.qbitai.com/feed"),
    ("新智元", "https://www.aiera.com.cn/feed"),
    ("InfoQ", "https://www.infoq.cn/feed"),
    ("IT之家", "https://www.ithome.com/rss/"),
)

# 只保留最近 N 天的内容：避免把厂商新闻页的历史旧闻当「今日动态」搬进来
RECENT_DAYS = 7

# 每个源最多抓多少篇、每篇正文取多少字，控制总量与耗时
MAX_ITEMS_PER_FEED = 20
MAX_ARTICLE_BODY = 1200
MAX_ARTICLES_TO_FETCH_BODY = 5

# HN：按产品搜「讨论帖」，再取该帖内的评论。链接指向完整讨论串，而非单条评论。
HN_MIN_COMMENTS = 3          # 讨论帖至少这么多条评论才收录
HN_MAX_STORIES_PER_PRODUCT = 2
HN_MAX_COMMENTS = 3          # 每个帖最多展示几条评论

# V2EX：中文社区，按关键词筛 AI 相关热帖，取回复当评价
V2EX_MAX_TOPICS = 3
V2EX_MAX_REPLIES = 3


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


def _is_recent(date_str: str, days: int = RECENT_DAYS) -> bool:
    """日期是否在最近 days 天内。解析失败就当不新鲜（宁可少报旧闻）。"""
    if not date_str:
        return False
    try:
        parsed = datetime.strptime(date_str[:10], "%Y-%m-%d").date()
    except ValueError:
        return False
    return (datetime.now(timezone.utc).date() - parsed).days <= days


def collect_product_news(client: httpx.Client) -> list[dict]:
    """产品官方动态（如火山引擎新闻页）。条目自带标题+日期+分类，只留近期。"""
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
        # 只保留近期：厂商新闻页常年挂着历史条目，不过滤就会把旧闻当今日动态
        if not _is_recent(entry["date"]):
            continue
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
            published = entry.get("published") or entry.get("updated") or ""
            date = ""
            if published:
                try:
                    date = datetime(*entry.get("published_parsed")[:3]).strftime("%Y-%m-%d")
                except (TypeError, ValueError):
                    date = published[:10]
            # 只保留近期文章：RSS 里也会夹带旧文，按发布时间过滤
            if not _is_recent(date):
                continue
            products = match_products(title + " " + summary)
            if not products:
                continue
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
    """Hacker News 上各产品的近期讨论帖及帖内评论。

    做法：按产品搜「讨论帖」（tags=story），只收标题真的含该产品、且有足够评论的帖，
    链接指向**完整讨论串**（item?id=story_id），再把帖内评论抓出来当「网友评价」。

    为什么不再直接搜评论：之前拿评论 id 当链接，点开是「单条评论+回复框」那页，
    不是完整讨论；而且评论散落在无关的帖子里，标题对不上。搜讨论帖能同时解决这两个问题。
    """
    cutoff = int(time.time()) - RECENT_DAYS * 86400
    results: list[dict] = []
    seen_stories: set[str] = set()
    for product, keywords in PRODUCTS.items():
        query = keywords[0]
        try:
            response = client.get(
                "https://hn.algolia.com/api/v1/search_by_date",
                params={
                    "query": query,
                    "tags": "story",
                    "numericFilters": f"created_at_i>{cutoff},num_comments>{HN_MIN_COMMENTS - 1}",
                    "hitsPerPage": 20,
                },
            )
            hits = (response.json() or {}).get("hits") or []
        except Exception:
            continue
        taken = 0
        for hit in hits:
            title = _clean(hit.get("title") or "")
            story_id = str(hit.get("story_id") or hit.get("objectID") or "")
            # 标题必须真的谈到这个产品，避免搜「豆包」却混进无关帖
            if not title or not story_id or story_id in seen_stories:
                continue
            if query.lower() not in (title or "").lower():
                continue
            comments = _fetch_hn_comments(client, story_id)
            if not comments:
                continue
            seen_stories.add(story_id)
            results.append(
                {
                    "kind": "网友评价",
                    "product": product,
                    "title": title,
                    "date": datetime.fromtimestamp(
                        int(hit.get("created_at_i") or 0), tz=timezone.utc
                    ).strftime("%Y-%m-%d"),
                    "hn_link": f"https://news.ycombinator.com/item?id={story_id}",
                    "num_comments": int(hit.get("num_comments") or 0),
                    "comments": comments,
                    "source": "Hacker News",
                }
            )
            taken += 1
            if taken >= HN_MAX_STORIES_PER_PRODUCT:
                break
    return results


def _fetch_hn_comments(client: httpx.Client, story_id: str) -> list[str]:
    """取一个讨论帖的顶层评论正文，作为「网友评价」。"""
    try:
        item = client.get(f"https://hn.algolia.com/api/v1/items/{story_id}").json() or {}
    except Exception:
        return []
    texts: list[str] = []
    for child in item.get("children") or []:
        text = _clean(child.get("text") or "", 200)
        if len(text) >= 20:
            texts.append(text)
        if len(texts) >= HN_MAX_COMMENTS:
            break
    return texts


def collect_v2ex_reactions(client: httpx.Client) -> list[dict]:
    """V2EX 上的 AI 相关热帖及回复，补充中文社区的声音。"""
    results: list[dict] = []
    ai_keywords = (
        "AI", "GPT", "模型", "DeepSeek", "大模型", "Claude", "豆包", "Qwen",
        "通义", "文心", "OpenAI", "LLM", "智能体", "Agent",
    )
    try:
        topics = client.get("https://www.v2ex.com/api/topics/hot.json").json()
    except Exception:
        return []
    if not isinstance(topics, list):
        return []
    matched = [
        t for t in topics
        if any(k.lower() in (t.get("title") or "").lower() for k in ai_keywords)
    ]
    for topic in matched[:V2EX_MAX_TOPICS]:
        tid = topic.get("id")
        title = _clean(topic.get("title") or "", 100)
        if not title:
            continue
        products = match_products(title)
        # 只收命中关注产品的帖子；不命中的（如泛谈 GPT/Claude 的闲聊）跳过，
        # 否则日报里会混进和追踪目标无关的内容，形成含糊的「AI 综合」噪音。
        if not products:
            continue
        replies: list[str] = []
        if tid:
            try:
                raw = client.get(
                    "https://www.v2ex.com/api/replies/show.json", params={"topic_id": tid}
                ).json()
                for r in (raw if isinstance(raw, list) else [])[:V2EX_MAX_REPLIES]:
                    text = _clean(r.get("content") or "", 120)
                    if len(text) >= 12:
                        replies.append(text)
            except Exception:
                pass
        results.append(
            {
                "kind": "网友评价",
                "product": ", ".join(products) or "AI 综合",
                "title": title,
                "date": datetime.fromtimestamp(
                    int(topic.get("created") or 0), tz=timezone.utc
                ).strftime("%Y-%m-%d"),
                "hn_link": topic.get("url") or f"https://www.v2ex.com/t/{tid}",
                "num_comments": len(replies),
                "comments": replies,
                "source": "V2EX",
            }
        )
    return results


def collect_all() -> dict:
    """一次采集：产品动态 + 媒体文章 + 网友讨论（HN + V2EX）。"""
    with _client() as client:
        news = collect_product_news(client)
        articles = collect_articles(client)
        # 只给前几篇相关文章抓正文，控制耗时
        for article in articles[:MAX_ARTICLES_TO_FETCH_BODY]:
            body = _fetch_article_body(client, article.get("link", ""))
            if body:
                article["body"] = body
        reactions = collect_hn_reactions(client) + collect_v2ex_reactions(client)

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
        "你是 AI 行业分析师。下面是今天从官方动态、科技媒体、Hacker News 和 V2EX 讨论中",
        "采集到的 AI 产品相关内容。请写一段中文导读，要求：",
        "1) 分成 2-3 个自然段，每段之间空一行；每段聚焦一个角度（如「今日重点」「社区态度」「值得留意」）；",
        "2) 第一段点出今天最值得注意的 1-2 条动态，后续段落归纳网友/媒体评价倾向（看好、质疑、观望分别是什么原因）；",
        "3) 用平实的陈述句，别堆形容词，不要编造没给出的信息；只输出导读正文，不要标题、不要小标题编号。",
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
            comments = "；".join(item.get("comments", [])[:2])
            lines.append(f"- 网友评价（关于「{item.get('title','')}」）：{comments[:180]}")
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
    # 表头只写有内容的分类，避免出现「官方动态 0」「媒体文章 0」这种难看的空项
    parts = []
    if stats["news"]:
        parts.append(f"官方动态 {stats['news']}")
    if stats["articles"]:
        parts.append(f"媒体文章 {stats['articles']}")
    if stats["reactions"]:
        parts.append(f"网友讨论 {stats['reactions']}")
    lines: list[str] = [
        "# AI 产品动态 · 文章与评价日报",
        "",
        f"_{_now_text()} · {' · '.join(parts)}_",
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
            lines.append("### 网友评价")
            for item in buckets["讨论"]:
                n = item.get("num_comments", len(item.get("comments", [])))
                lines.append(
                    f"- **{item.get('title','')}**（{item.get('source','')} · "
                    f"{item.get('date','')} · {n} 条讨论）"
                    f"[查看讨论]({item.get('hn_link','')})"
                )
                for comment in item.get("comments", []):
                    lines.append(f"  > {comment}")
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
            # 用「标题 + 链接」而不是裸 URL：新智元等源的 URL 是长串编码，直接贴很难看
            entry = f"- {item.get('source','')}｜[{item.get('title','')[:36]}]({item.get('link','')})"
            if entry not in seen_sources:
                seen_sources.add(entry)
                lines.append(entry)
        for item in buckets["讨论"]:
            entry = f"- {item.get('source','')}｜[{item.get('title','')[:36]}]({item.get('hn_link','')})"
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
            first = (item.get("comments") or [""])[0]
            lines.append(f"· 网友说：{first[:70]}")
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
