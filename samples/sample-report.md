# AI 产品动态 · 文章与评价日报

_2026-12-13 · 官方动态 9 · 媒体文章 1 · 网友讨论 8_

## 今日导读

今天最值得注意的，是豆包/火山引擎一口气放出三项能力更新：语音模型从文本朗读升级到情感演绎，方舟平台上线智能模型路由，豆包大模型1.6 还成为国内首个原生支持"分档调节思考长度"的模型，说明竞争重心正从"能不能做"转向"按场景调成本与效果"。另一条是量子位报道的 Qwen-SVG，用纯代码 Coding 直接生成带声音的视频，把多模态生成又往前推了一步。整体评价上，看好的一方主要被性价比打动，有网友直言 DeepSeek Flash 4.1"花几分钱就有惊人效果"，并借此对比 OpenAI 收入放缓的传闻；质疑则集中在实际体验，有人吐槽 qwen-3.8-flash 幻觉严重、指令遵循差，"像一年前的模型"，也有人指出本地跑 Qwen 3.6 35b 只有 40-60t/s，受并行卡拖累明显。观望情绪主要围绕商业逻辑，面对 DeepSeek 传闻中的 2500 亿美元 IPO，网友追问"免费放出权重"的模式该如何支撑一家公开公司。可以看到，厂商在能力与成本控制上持续加码，而社区对落地质量和商业可持续性的审视同步变严。

## 豆包 / 火山引擎

### 官方动态
- **2025-10-16** 从文本朗读到情感演绎，豆包语音模型重磅升级（来源：豆包 / 火山引擎）
- **2025-10-16** 火山引擎方舟模型服务平台发布智能模型路由功能（来源：豆包 / 火山引擎）
- **2025-10-16** 豆包大模型1.6升级：国内首个原生支持“分档调节思考长度”的大模型（来源：豆包 / 火山引擎）
- **2025-10-15** 向量库支持全模态Doubao-Seed-1.6-Rerank模型，实现VectorDB+Embedding+Rerank全环节融合（来源：豆包 / 火山引擎）
- **2025-10-15** Viking 长期记忆控制台上线火山引擎（来源：豆包 / 火山引擎）
- **2025-10-15** 知识库首发视频 RAG 端到端能力，已覆盖全模态！（来源：豆包 / 火山引擎）
- **2025-10-15** Data Agent再推新能力：用户研究Agent解锁行为奥义（来源：豆包 / 火山引擎）
- **2025-10-15** HiAgent产品迭代：HiAgent v2.2.0版本发布（来源：豆包 / 火山引擎）
- **2025-10-15** AI 搜索引擎全面升级：豆包大模型 1.6 驱动、更灵活业务配置（来源：豆包 / 火山引擎）

## 通义千问 Qwen

### 相关文章
- [Qwen-SVG离大谱，连声音都能Coding了](https://www.qbitai.com/2026/12/516721.html) — 量子位
  纯代码Coding出有声视频

### 网友评价（Hacker News）
- 关于「Ask HN: What are you optimistic about?」（2026-12-13）[原讨论](https://news.ycombinator.com/item?id=50878734)
  > I'd love to know how. I have a pair of MI25s and I'm seeing 40-60t/s on Qwen 3.6 35b. I know it's a lot slower because of parallel cards but it's less than half of what you're suggesting. Any tips greatly appreciated!
- 关于「Ask HN: What do you feel when token reach limit?」（2026-12-13）[原讨论](https://news.ycombinator.com/item?id=50878538)
  > I'm close to going back to qwen-3.8-flash A3B hallucinates like a model from a year ago and doesn't follow instructions well at all waiting on the dense version
- 关于「Ask HN: What are you optimistic about?」（2026-12-13）[原讨论](https://news.ycombinator.com/item?id=50878532)
  > Yeah, qwen 3.8 on rtx5090 is very usable. I hope all the closed source ones will be left behind soon.
- 关于「Ask HN: What are you optimistic about?」（2026-12-13）[原讨论](https://news.ycombinator.com/item?id=50878249)
  > Which Qwen model do you use?

## DeepSeek

### 网友评价（Hacker News）
- 关于「DeepSeek weighs $250B IPO, filing by February」（2026-12-13）[原讨论](https://news.ycombinator.com/item?id=50872490)
  > > how does a public business run with the model of releasing the weights for free Because Deepseek is not their business. They are an investment fund. Deepseek was developed from the AI that they use in their investment…
- 关于「OpenAI reportedly sees major revenue slowdown」（2026-12-13）[原讨论](https://news.ycombinator.com/item?id=50872414)
  > Do yourself a favor and try Deepseek Flash 4.1 - incredible results for pennies
- 关于「A 1.1T-parameter Frontier model on a $499 laptop offline」（2026-12-13）[原讨论](https://news.ycombinator.com/item?id=50872103)
  > Worth noting that Qwen4 adopted QSA (Qwen spare attention) that shares a lot of the idea as deepseek flash which drastically reduced the memory load from the kv cache
- 关于「Search smuggling: AI rigs its research to prove its point」（2026-12-13）[原讨论](https://news.ycombinator.com/item?id=50872059)
  > Deepseek is definitely stupid compared to Claude but i really appreciate how it actually cites the pages it finds. In general i wouldn't ask a model this kind of question, but if i had to pick one to ask, it absolutely…

---

## 来源清单

- 豆包 / 火山引擎（官方动态）
- [量子位] https://www.qbitai.com/2026/12/516721.html
- [Hacker News] https://news.ycombinator.com/item?id=50878734
- [Hacker News] https://news.ycombinator.com/item?id=50878538
- [Hacker News] https://news.ycombinator.com/item?id=50878532
- [Hacker News] https://news.ycombinator.com/item?id=50878249
- [Hacker News] https://news.ycombinator.com/item?id=50872490
- [Hacker News] https://news.ycombinator.com/item?id=50872414
- [Hacker News] https://news.ycombinator.com/item?id=50872103
- [Hacker News] https://news.ycombinator.com/item?id=50872059
