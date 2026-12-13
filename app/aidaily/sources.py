"""AI 产品动态数据源登记表：唯一来源。

三类数据各司其职：
    官方动态   厂商新闻列表页，条目自带「标题 + 日期 + 分类」（火山引擎实测最好）
    媒体文章   科技媒体 RSS，按产品关键词筛出相关报道（量子位实测有效）
    网友评价   Hacker News 评论接口，抓真实用户讨论（直接搜评论，命中率最高）

抓不到的源记在 KNOWN_BLOCKED，避免以后重复踩坑。
"""

from __future__ import annotations

from dataclasses import dataclass

# 关注的产品 → 命中关键词。用于把泛 AI 新闻筛成「和这些产品相关」。
PRODUCTS: dict[str, tuple[str, ...]] = {
    "DeepSeek": ("deepseek", "深度求索", "deepinfer"),
    "豆包 Doubao": ("豆包", "doubao", "seedream", "seedance", "seed-audio", "火山引擎"),
    "通义千问 Qwen": ("qwen", "通义", "千问", "qoder"),
    "文心 ERNIE": ("文心", "ernie", "百度智能云", "千帆"),
    "阿里云": ("阿里云", "百炼"),
}


@dataclass(frozen=True)
class NewsSource:
    """官方新闻列表页。"""

    id: str
    vendor: str
    url: str


# 官方动态源：条目结构化最好（标题 + 分类 + 日期）
OFFICIAL_NEWS: tuple[NewsSource, ...] = (
    NewsSource(
        id="doubao-news",
        vendor="豆包 / 火山引擎",
        url="https://www.volcengine.com/news",
    ),
)

# 科技媒体 RSS。量子位实测有效；机器之心 rss 返回的是网页不是真 RSS，故不列。
ARTICLE_FEEDS: tuple[tuple[str, str], ...] = (
    ("量子位", "https://www.qbitai.com/feed"),
)

# 试过但抓不到的源，记下来避免重复踩坑
KNOWN_BLOCKED = (
    ("小红书 搜索", "https://www.xiaohongshu.com/search_result", "登录墙，只返回页脚版权，抓不到正文"),
    ("知乎 搜索", "https://www.zhihu.com/search", "403 反爬拦截"),
    ("搜狗微信", "https://weixin.sogou.com/weixin", "返回 0 字节（需验证码）"),
    ("机器之心 RSS", "https://www.jiqizhixin.com/rss", "非 RSS，返回 HTML"),
    ("阿里云 帮助中心公告", "https://help.aliyun.com/notice/", "404 错误页空壳"),
    ("百度智能云 首页", "https://cloud.baidu.com/", "首页多为营销，动态少"),
    ("文心一言 / 豆包官网", "https://yiyan.baidu.com/", "前端渲染，只抽出 1 块"),
)


def source_by_id(source_id: str) -> NewsSource | None:
    for source in OFFICIAL_NEWS:
        if source.id == source_id:
            return source
    return None


__all__ = [
    "PRODUCTS",
    "NewsSource",
    "OFFICIAL_NEWS",
    "ARTICLE_FEEDS",
    "KNOWN_BLOCKED",
    "source_by_id",
]
