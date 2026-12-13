"""采集 AI 产品动态：从官方新闻列表页抽出结构化条目。

只保留官方新闻页的「标题 + 日期 + 分类」抽取（邻近块规则）。
采集编排在 media.py（官方动态 + 科技媒体 RSS + HN 评论），本模块只负责
「从一段 HTML 文本块里认出新闻条目」这一步，职责单一、好测试。
"""

from __future__ import annotations

import re

DATE_RE = re.compile(r"(20\d{2}[-/年]\s?\d{1,2}[-/月]\s?\d{1,2})")

# 新闻页的分类标签，用来判断这条是功能更新还是别的
NEWS_CATEGORY_WORDS = ("新功能", "产品迭代", "新产品", "升级", "发布", "上线", "更新", "新版")


def _sig(text: str) -> str:
    return re.sub(r"\s+", "", (text or "").lower())[:200]


def _normalize_date(raw: str) -> str:
    """把 2025-10-16 / 2025年10月15 / 2025/10/15 统一成 2025-10-15。"""
    nums = re.findall(r"\d+", raw or "")
    if len(nums) >= 3:
        return f"{int(nums[0]):04d}-{int(nums[1]):02d}-{int(nums[2]):02d}"
    return (raw or "").strip()


def extract_news_items(blocks: list[str]) -> list[dict]:
    """从新闻列表页的文本块抽 (标题, 日期, 分类)。

    规则：某块含日期 → 它前一块是标题，它本身含分类词。
    同一批内按标题去重：新闻页会把同一条动态在「全部」和「分类」区块里重复渲染。
    """
    items: list[dict] = []
    seen_titles: set[str] = set()
    for i, block in enumerate(blocks):
        match = DATE_RE.search(block)
        if not match or i == 0:
            continue
        title = blocks[i - 1].strip()
        if len(title) < 6 or DATE_RE.search(title):
            continue
        sig = _sig(title)
        if sig in seen_titles:
            continue
        seen_titles.add(sig)
        category = next((w for w in NEWS_CATEGORY_WORDS if w in block), "")
        items.append(
            {
                "title": title,
                "date": _normalize_date(match.group(1)),
                "category": category,
            }
        )
    return items


__all__ = ["DATE_RE", "NEWS_CATEGORY_WORDS", "extract_news_items"]
