"""网页正文提取：HTML 转文本块。

从 app/watch 里抽出来的独立工具，避免日报功能依赖不相关的竞品雷达包。
只需保证「可比对的行」，不需要 DOM 精度，所以用正则而不是浏览器引擎。
"""

from __future__ import annotations

import html as html_lib
import re

# 噪声词：导航、页脚、法务条款这类不算有效内容
NOISE_PATTERNS = (
    "版权所有", "版权", "隐私政策", "服务条款", "cookie", "订阅我们", "关注我们",
    "all rights reserved", "privacy policy", "terms of service", "follow us",
    "subscribe", "newsletter", "此页面", "网站地图", "sitemap",
    "skip to content", "main navigation", "return to top", "appearance",
    "product documentation", "developer documentation", "toggle theme",
    "search k", "change language", "back to top", "was this helpful",
    "contact sales", "book a demo", "view demo", "free trial", "request a demo",
    "talk to sales", "预约演示", "免费试用", "联系销售", "立即咨询",
)

MIN_BLOCK_LEN = 8
MAX_BLOCK_LEN = 600
WHITESPACE_RE = re.compile(r"\s+")

DROP_TAG_RES = (
    re.compile(r"<script[\s\S]*?</script>", re.I),
    re.compile(r"<style[\s\S]*?</style>", re.I),
    re.compile(r"<noscript[\s\S]*?</noscript>", re.I),
    re.compile(r"<!--[\s\S]*?-->"),
)

BLOCK_BREAK_RE = re.compile(
    r"</?(?:p|div|li|h[1-6]|section|article|br|tr|td|th|ul|ol|table|blockquote|header|footer)[^>]*>",
    re.I,
)
ANY_TAG_RE = re.compile(r"<[^>]+>")


def _normalize_block(text: str) -> str:
    cleaned = WHITESPACE_RE.sub(" ", text).strip()
    if len(cleaned) > MAX_BLOCK_LEN:
        cleaned = cleaned[:MAX_BLOCK_LEN].rstrip() + "…"
    return cleaned


def _is_noise(text: str) -> bool:
    lowered = text.lower()
    return any(pattern in lowered for pattern in NOISE_PATTERNS)


def html_to_blocks(body: str) -> list[str]:
    """HTML → 文本块列表。"""
    for pattern in DROP_TAG_RES:
        body = pattern.sub(" ", body)
    body = BLOCK_BREAK_RE.sub("\n", body)
    body = ANY_TAG_RE.sub(" ", body)
    text = html_lib.unescape(body)

    blocks: list[str] = []
    for line in text.split("\n"):
        block = _normalize_block(line)
        if len(block) < MIN_BLOCK_LEN:
            continue
        if _is_noise(block):
            continue
        blocks.append(block)
    return blocks


__all__ = ["html_to_blocks", "NOISE_PATTERNS"]
