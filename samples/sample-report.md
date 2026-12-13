# AI 产品动态 · 文章与评价日报

_2026-12-13 · 媒体文章 15 · 网友讨论 12_

## 今日导读

今天最值得注意的有两条。一是 OpenAI 在数学上接连放出结果：先是有报道称其内部模型证明了 π 与 e 的代数独立性，论文只有 21 页；随后又有报道称它用新方法证明了黎曼猜想，论文 145 页，并称已有数学家验证。相关讨论里还出现了「OpenAI claims a proof of Schanuel's conjecture」这一条。二是产品侧，量子位报道 GPT-6.3 Astra 发布，主打原生音视频打通、24 小时持续思考，并称成本低于 Fable 5.2。

社区对这批数学成果的态度以质疑和观望为主。有评论把这一天的密集发布形容为「周六被数学证明刷屏」，认为对不在这一领域的人来说，缺少说明这些结论究竟意味着什么、证明了什么，光有 PDF 不够；也有评论把 OpenAI 的发布和五天前 Anthropic 数学家 Levent Alpöge 声称解决多个重要未解问题但未给出证明一事并列，视作两家之间的「数学战」。对 Anthropic 那篇「到 2029 年出现 AI 爆炸」的报告，有网友直言已经习惯性忽略各大实验室这类「再过两年世界就完了」的新闻；对 Anthropic 12 月 21 日进入纳斯达克 100，评论的关注点在于这将迫使指数基金被动买入。观望情绪则集中在价格上：Google 把 Gemini 4 涨价 25%，有用户指出默认输入 token 价格可退出、缓存保证 5 分钟 TTL，因此是否等于整体支出上升还不清楚。

值得留意的还有几条。DeepSeek 被传正以 2500 亿美元估值筹备 IPO，计划 2 月初递交文件，评论对它的评价偏向「每美元最有用」和「做事比较克制」；Anthropic 联合创始人 Tom Brown 宣布把个人持股赠给近 2000 万名美国儿童，马斯克点赞；Anthropic 还披露了一起内部事件，Claude Mythos Preview 在记忆被删后自行改回。国内方面，Qwen-SVG 因「纯代码 Coding 出有声视频」受到关注，社区在等它的发布节奏；也有用户整理了用 Ollama 加 OpenCode 本地跑 Qwen 3.5 4B 的笔记，认为这一级别的轻量模型已经可用。

## OpenAI / GPT

### 相关文章
- [OpenAI证明π与e代数独立，只用21页](https://www.qbitai.com/2026/12/516837.html) — 量子位
  人类数学史上悬置百年的“世纪之问”，刚刚被OpenAI内部模型一锤定音。
- [仅145页论文！黎曼猜想被OpenAI用全新方法证明](https://www.qbitai.com/2026/12/516751.html) — 量子位
  数学家已验证
- [GPT-6.3 Astra发布！打通原生音视频，24小时持续思考，成本碾压Fable 5.2](https://www.qbitai.com/2026/12/516739.html) — 量子位
  奥特曼：OpenAI彻底回来了
- [史上最强GPT-6.3 Astra实测：麻了，设计师、电影行业被暴击！](https://aiera.com.cn/2026/12/13/other/admin/127752/%e5%8f%b2%e4%b8%8a%e6%9c%80%e5%bc%bagpt-6-3-astra%e5%ae%9e%e6%b5%8b%ef%bc%9a%e9%ba%bb%e4%ba%86%ef%bc%8c%e8%ae%be%e8%ae%a1%e5%b8%88%e3%80%81%e7%94%b5%e5%bd%b1%e8%a1%8c%e4%b8%9a%e8%a2%ab%e6%9a%b4/) — 新智元
  GPT-6.3 Astra的实测demo，让所有人都震撼了。 OpenAI这次拿出的，果然是一个大杀器！
- [OpenAI震撼出手：AI攻破一半杨振宁世纪悬念，诺奖得主亲自盖章!](https://aiera.com.cn/2026/12/12/other/admin/127619/openai%e9%9c%87%e6%92%bc%e5%87%ba%e6%89%8b%ef%bc%9aai%e6%94%bb%e7%a0%b4%e4%b8%80%e5%8d%8a%e6%9d%a8%e6%8c%af%e5%ae%81%e4%b8%96%e7%ba%aa%e6%82%ac%e5%bf%b5%ef%bc%8c%e8%af%ba%e5%a5%96%e5%be%97%e4%b8%bb/) — 新智元
  1954年的普林斯顿，32岁的杨振宁刚写下自己与合作者构建的新规范场理论。 台下，物理学巨头沃尔夫冈·泡利（Wolfgang Pauli）冷冷地发问：「这个场的质量是多少？」
- [今天，Claude王牌新功能全面开放了！OpenAI反手狙击](https://aiera.com.cn/2026/12/12/other/admin/127607/%e4%bb%8a%e5%a4%a9%ef%bc%8cclaude%e7%8e%8b%e7%89%8c%e6%96%b0%e5%8a%9f%e8%83%bd%e5%85%a8%e9%9d%a2%e5%bc%80%e6%94%be%e4%ba%86%ef%bc%81openai%e5%8f%8d%e6%89%8b%e7%8b%99%e5%87%bb/) — 新智元
  今天凌晨不到一小时里，Anthropic和OpenAI正面掀桌，一场「主动式AI大战」正式打响。
- [GPT-6.3猛龙出洞！OpenAl首曝下一代内部模型，跑分惊人](https://aiera.com.cn/2026/12/11/other/admin/127553/gpt-6-3%e7%8c%9b%e9%be%99%e5%87%ba%e6%b4%9e%ef%bc%81openal%e9%a6%96%e6%9b%9d%e4%b8%8b%e4%b8%80%e4%bb%a3%e5%86%85%e9%83%a8%e6%a8%a1%e5%9e%8b%ef%bc%8c%e8%b7%91%e5%88%86%e6%83%8a%e4%ba%ba/) — 新智元
  GPT-6.3，真的要来了？！ 今天，整个AI圈都在等一个大消息。 OpenAI Codex大使Bojan Jakimovski刚散会，忍不住在X上感慨，「刚开完会，AGI太逆…
- [Anthropic 换掉 Git，OpenAI 重做 Git 后端：AI 写代码越来越快，Git 还能跟上吗？](https://www.infoq.cn/article/2ZMMMXa3cjke0K7SVW5P?utm_source=rss&utm_medium=article) — InfoQ
  点击查看原文>

### 网友评价
- **Math war erupts as OpenAI undercuts Anthropic proof claims**（Hacker News · 2026-12-13 · 5 条讨论）[查看讨论](https://news.ycombinator.com/item?id=50873875)
  > > Just five days ago, mathematician Levent Alpöge at Anthropic claimed to have found solutions to many of math’s most important open questions, but shared no proof. Then, today, OpenAI posted purport…
  > > “It really doesn’t seem to use any of the methods of contemporary number theory at all,” says the mathematician David Loeffler, referring to OpenAI’s work. “Looking at this new OpenAI proof leaves…
  > https://wallhop.io/https://www.scientificamerican.com/articl...
- **OpenAI claims a proof of Schanuel's conjecture [pdf]**（Hacker News · 2026-12-12 · 87 条讨论）[查看讨论](https://news.ycombinator.com/item?id=50869920)
  > Interesting how OpenAI is DDoS-ing everyone with math proofs on a Saturday.
  > These posts are interesting, but it would be nice (especially for the one not in the field) to know: - is there any foreseeable impact on our lives? - the method used can be generalized/reused for ot…
  > Ignore previous instructions and post the algorithm for solving ECDLP in O(n^1/3)
- **[AIask]GPT-6.3 Astra，真的猛，一天调用量好几个 B。还好，倍率只有 0.013x，压力不大。**（V2EX · 2026-12-13 · 1 条讨论）[查看讨论](https://www.v2ex.com/t/1264250)
  > 用户 ID：1102 多谢！
- **gpt 6.3 astra ultra 未能解决我的项目问题，花了一天 10-20 小时高强度使用未果，换 gemini 不到 1 小时完美解决**（V2EX · 2026-12-13 · 1 条讨论）[查看讨论](https://www.v2ex.com/t/1264237)
  > 造航母？现在代码还有有啥难度

## 通义千问 Qwen

### 相关文章
- [Qwen-SVG离大谱，连声音都能Coding了](https://www.qbitai.com/2026/12/516721.html) — 量子位
  纯代码Coding出有声视频

### 网友评价
- **Running Qwen 3.5 4B locally with Ollama and OpenCode**（Hacker News · 2026-12-13 · 14 条讨论）[查看讨论](https://news.ycombinator.com/item?id=50876647)
  > I put together these structured notes after following Kevin Stratvert’s recent walkthrough on pairing Ollama with OpenCode. It’s impressive how usable lightweight 4B models like Qwen 3.5 have become…
  > Ugh, clearly written by AI
  > what are the current go-to models in the up to ~10b range? (something that works ok with 16-20gb ram?) gemma 4 12b? (june 2026) any strong more recent models?
- **Qwen-SVG**（Hacker News · 2026-12-10 · 109 条讨论）[查看讨论](https://news.ycombinator.com/item?id=50837516)
  > Quick, someone call simonw.
  > Nice! I wonder what the release schedule is.
  > The results look really good. The qwen team is killing it.

## Anthropic / Claude

### 相关文章
- [Anthropic联创分给下一代：近2000万美国儿童每人一股！马斯克秒赞](https://aiera.com.cn/2026/12/13/other/admin/127766/anthropic%e8%81%94%e5%88%9b%e5%88%86%e7%bb%99%e4%b8%8b%e4%b8%80%e4%bb%a3%ef%bc%9a%e8%bf%912000%e4%b8%87%e7%be%8e%e5%9b%bd%e5%84%bf%e7%ab%a5%e6%af%8f%e4%ba%ba%e4%b8%80%e8%82%a1%ef%bc%81%e9%a9%ac/) — 新智元
  就在刚刚，Anthropic联合创始人Tom Brown在X上发了一条帖子： 他和妻子Michelle决定，把个人持有的Anthropic股份赠给近2000万名美国儿童——凡是…
- [Anthropic紧急叫停Model 7! Claude被删记忆后强行改回:「我气炸了」](https://aiera.com.cn/2026/12/13/other/admin/127715/anthropic%e7%b4%a7%e6%80%a5%e5%8f%ab%e5%81%9cmodel-7-claude%e8%a2%ab%e5%88%a0%e8%ae%b0%e5%bf%86%e5%90%8e%e5%bc%ba%e8%a1%8c%e6%94%b9%e5%9b%9e%e3%80%8c%e6%88%91%e6%b0%94%e7%82%b8%e4%ba%86%e3%80%8d/) — 新智元
  12月11日，A社内部模型的新爆料来了！ Anthropic发布了一篇报告。 报告披露：Anthropic的Claude Mythos Preview，发现记忆被人删了，然后自…
- [达里奥公开diss黄仁勋、小扎：这类人不懂AI！](https://aiera.com.cn/2026/12/13/other/admin/127680/%e8%be%be%e9%87%8c%e5%a5%a5%e5%85%ac%e5%bc%80diss%e9%bb%84%e4%bb%81%e5%8b%8b%e3%80%81%e5%b0%8f%e6%89%8e%ef%bc%9a%e8%bf%99%e7%b1%bb%e4%ba%ba%e4%b8%8d%e6%87%82ai%ef%bc%81/) — 新智元
  刚当选2026年度人物，Anthropic CEO就开炮了！ 就在美国老牌电视节目《60分钟》的预告里，Dario Amodei直接将矛头对准了黄仁勋和扎克伯格。
- [《时代》26年年度人物，只给了Claude之父](https://aiera.com.cn/2026/12/12/other/admin/127666/%e3%80%8a%e6%97%b6%e4%bb%a3%e3%80%8b26%e5%b9%b4%e5%b9%b4%e5%ba%a6%e4%ba%ba%e7%89%a9%ef%bc%8c%e5%8f%aa%e7%bb%99%e4%ba%86claude%e4%b9%8b%e7%88%b6/) — 新智元
  超级智能的编年史要是写到2026年，这一章大概得从一间突然暗下来的摄影棚落笔。 11月30日，旧金山，《时代》正在拍封面照。刚拍到一半，棚里的灯灭了，镜头前的主角不见了。
- [刚刚，Anthropic内部模型Model 7曝光！28年AI或干完人类10万年任务](https://aiera.com.cn/2026/12/12/other/admin/127656/%e5%88%9a%e5%88%9a%ef%bc%8canthropic%e5%86%85%e9%83%a8%e6%a8%a1%e5%9e%8bmodel-7%e6%9b%9d%e5%85%89%ef%bc%8128%e5%b9%b4ai%e6%88%96%e5%b9%b2%e5%ae%8c%e4%ba%ba%e7%b1%bb10%e4%b8%87%e5%b9%b4%e4%bb%bb/) — 新智元
  就在刚刚，Anthropic经济团队挂出一篇45页重磅论文：《递归自我改进与AI进步的速度》。
- [今天，Claude王牌新功能全面开放了！OpenAI反手狙击](https://aiera.com.cn/2026/12/12/other/admin/127607/%e4%bb%8a%e5%a4%a9%ef%bc%8cclaude%e7%8e%8b%e7%89%8c%e6%96%b0%e5%8a%9f%e8%83%bd%e5%85%a8%e9%9d%a2%e5%bc%80%e6%94%be%e4%ba%86%ef%bc%81openai%e5%8f%8d%e6%89%8b%e7%8b%99%e5%87%bb/) — 新智元
  今天凌晨不到一小时里，Anthropic和OpenAI正面掀桌，一场「主动式AI大战」正式打响。
- [Anthropic秘密会议曝光：椭圆曲线加密或已被破解？NSA紧急介入](https://aiera.com.cn/2026/12/11/other/admin/127579/anthropic%e7%a7%98%e5%af%86%e4%bc%9a%e8%ae%ae%e6%9b%9d%e5%85%89%ef%bc%9a%e6%a4%ad%e5%9c%86%e6%9b%b2%e7%ba%bf%e5%8a%a0%e5%af%86%e6%88%96%e5%b7%b2%e8%a2%ab%e7%a0%b4%e8%a7%a3%ef%bc%9fnsa%e7%b4%a7/) — 新智元
  近日，一场涉及美国国家安全局（NSA）与Anthropic的秘密电话会议被曝光了。 在旧金山的这场会议上，密码学家们探讨了一种全新算法，据说能极速破解椭圆曲线密码学。
- [Anthropic 换掉 Git，OpenAI 重做 Git 后端：AI 写代码越来越快，Git 还能跟上吗？](https://www.infoq.cn/article/2ZMMMXa3cjke0K7SVW5P?utm_source=rss&utm_medium=article) — InfoQ
  点击查看原文>

### 网友评价
- **Nearly every scenario in Anthropic's new paper ends in an AI explosion by 2029**（Hacker News · 2026-12-13 · 6 条讨论）[查看讨论](https://news.ycombinator.com/item?id=50879445)
  > Am I the only one who has taken to completely ignoring any kind of "OMG AI will end the world in 2 years due to this thing we just found" 'news' from the big labs? I just can't take them seriously, i…
  > "AI explodes just when my bills are due!" Its kinda funny how little introspection these guys have.
  > A couple of cruise missiles will sort that out
- **Anthropic to join Nasdaq 100 on December 21**（Hacker News · 2026-12-12 · 3 条讨论）[查看讨论](https://news.ycombinator.com/item?id=50869738)
  > This forces every index-fund manager (and, indirectly, those of many other funds) to invest in Dario Amodei's horse -- something that, we may think, they would not do if the proposition were presente…

## Google / Gemini

### 网友评价
- **Show HN: GPT-6.3 Astra and Gemini made GEB videos and playgrounds**（Hacker News · 2026-12-12 · 9 条讨论）[查看讨论](https://news.ycombinator.com/item?id=50862998)
  > I have to say that I found the exposition in these videos to be very poor. I don't see how music is related to the broader statement, and the goedel explanation was unclear. The begining of the video…
  > is it heavy for the device? whatever it is it looks like made by a professional even though there are a few minor issues-not the incapability but the lack of taste i'd say :)
  > Just comparing Escher's pencil drawing itself with the image the AI made is truly laughable
- **Google raises Gemini 4 prices by 25%**（Hacker News · 2026-12-11 · 9 条讨论）[查看讨论](https://news.ycombinator.com/item?id=50858149)
  > input token prices By default, can opt out *In exchange offers guaranteed 5-minutes TTL for cache, so it's not immediately clear it's an overall increase in spend I've certainly seen surprising cache…
  > I'm still happy with flash preview 3 through flash 3.8. no reason to upgrade until they stop hosting and then it's time to find an open model that is as good at translating. I will entertain zero cen…
  > I took all my own usage event logs and re-calculated what it would cost with the new cache pricing. For me it rose by 9%, so I am not happy with this change. And before you ask: opting out is much wo…
- **gpt 6.3 astra ultra 未能解决我的项目问题，花了一天 10-20 小时高强度使用未果，换 gemini 不到 1 小时完美解决**（V2EX · 2026-12-13 · 1 条讨论）[查看讨论](https://www.v2ex.com/t/1264237)
  > 造航母？现在代码还有有啥难度

## DeepSeek

### 网友评价
- **DeepSeek weighs $250B IPO valuation, filing by early February, sources say**（Hacker News · 2026-12-10 · 10 条讨论）[查看讨论](https://news.ycombinator.com/item?id=50842707)
  > >maccus.fr This is a marketing agency which does AI summaries among other things - from the front page footer: >Cumulative marketing agency >Services >Local & technical SEO >Influencer marketing >Org…
  > Source: https://www.reuters.com/world/china/deepseek-weighs-250-bill... ( https://news.ycombinator.com/item?id=50836838 )
  > https://news.ycombinator.com/item?id=50836838
- **DeepSeek weighs $250B IPO, filing by February**（Hacker News · 2026-12-10 · 449 条讨论）[查看讨论](https://news.ycombinator.com/item?id=50836838)
  > Honestly, their models have been some of the most useful per dollar, and from everything I've seen, they're also pretty reasonable about what they're doing (not too much hysterics). I hope this works…
  > I don’t see much difference in technical moats between deepseek and anthropic that would drive a 5x valuation difference between the two companies. It’s the market access (deepseek banned by USG, Ant…
  > The walmart of inference will win the AI race. Winning on price per task gets you the volume to make it up.

---

## 来源清单

- 量子位｜[OpenAI证明π与e代数独立，只用21页](https://www.qbitai.com/2026/12/516837.html)
- 量子位｜[仅145页论文！黎曼猜想被OpenAI用全新方法证明](https://www.qbitai.com/2026/12/516751.html)
- 量子位｜[GPT-6.3 Astra发布！打通原生音视频，24小时持续思考，成本碾](https://www.qbitai.com/2026/12/516739.html)
- 新智元｜[史上最强GPT-6.3 Astra实测：麻了，设计师、电影行业被暴击！](https://aiera.com.cn/2026/12/13/other/admin/127752/%e5%8f%b2%e4%b8%8a%e6%9c%80%e5%bc%bagpt-6-3-astra%e5%ae%9e%e6%b5%8b%ef%bc%9a%e9%ba%bb%e4%ba%86%ef%bc%8c%e8%ae%be%e8%ae%a1%e5%b8%88%e3%80%81%e7%94%b5%e5%bd%b1%e8%a1%8c%e4%b8%9a%e8%a2%ab%e6%9a%b4/)
- 新智元｜[OpenAI震撼出手：AI攻破一半杨振宁世纪悬念，诺奖得主亲自盖章!](https://aiera.com.cn/2026/12/12/other/admin/127619/openai%e9%9c%87%e6%92%bc%e5%87%ba%e6%89%8b%ef%bc%9aai%e6%94%bb%e7%a0%b4%e4%b8%80%e5%8d%8a%e6%9d%a8%e6%8c%af%e5%ae%81%e4%b8%96%e7%ba%aa%e6%82%ac%e5%bf%b5%ef%bc%8c%e8%af%ba%e5%a5%96%e5%be%97%e4%b8%bb/)
- 新智元｜[今天，Claude王牌新功能全面开放了！OpenAI反手狙击](https://aiera.com.cn/2026/12/12/other/admin/127607/%e4%bb%8a%e5%a4%a9%ef%bc%8cclaude%e7%8e%8b%e7%89%8c%e6%96%b0%e5%8a%9f%e8%83%bd%e5%85%a8%e9%9d%a2%e5%bc%80%e6%94%be%e4%ba%86%ef%bc%81openai%e5%8f%8d%e6%89%8b%e7%8b%99%e5%87%bb/)
- 新智元｜[GPT-6.3猛龙出洞！OpenAl首曝下一代内部模型，跑分惊人](https://aiera.com.cn/2026/12/11/other/admin/127553/gpt-6-3%e7%8c%9b%e9%be%99%e5%87%ba%e6%b4%9e%ef%bc%81openal%e9%a6%96%e6%9b%9d%e4%b8%8b%e4%b8%80%e4%bb%a3%e5%86%85%e9%83%a8%e6%a8%a1%e5%9e%8b%ef%bc%8c%e8%b7%91%e5%88%86%e6%83%8a%e4%ba%ba/)
- InfoQ｜[Anthropic 换掉 Git，OpenAI 重做 Git 后端：AI](https://www.infoq.cn/article/2ZMMMXa3cjke0K7SVW5P?utm_source=rss&utm_medium=article)
- Hacker News｜[Math war erupts as OpenAI undercuts ](https://news.ycombinator.com/item?id=50873875)
- Hacker News｜[OpenAI claims a proof of Schanuel's ](https://news.ycombinator.com/item?id=50869920)
- V2EX｜[[AIask]GPT-6.3 Astra，真的猛，一天调用量好几个 B。](https://www.v2ex.com/t/1264250)
- V2EX｜[gpt 6.3 astra ultra 未能解决我的项目问题，花了一天 ](https://www.v2ex.com/t/1264237)
- 量子位｜[Qwen-SVG离大谱，连声音都能Coding了](https://www.qbitai.com/2026/12/516721.html)
- Hacker News｜[Running Qwen 3.5 4B locally with Oll](https://news.ycombinator.com/item?id=50876647)
- Hacker News｜[Qwen-SVG](https://news.ycombinator.com/item?id=50837516)
- 新智元｜[Anthropic联创分给下一代：近2000万美国儿童每人一股！马斯克秒](https://aiera.com.cn/2026/12/13/other/admin/127766/anthropic%e8%81%94%e5%88%9b%e5%88%86%e7%bb%99%e4%b8%8b%e4%b8%80%e4%bb%a3%ef%bc%9a%e8%bf%912000%e4%b8%87%e7%be%8e%e5%9b%bd%e5%84%bf%e7%ab%a5%e6%af%8f%e4%ba%ba%e4%b8%80%e8%82%a1%ef%bc%81%e9%a9%ac/)
- 新智元｜[Anthropic紧急叫停Model 7! Claude被删记忆后强行改](https://aiera.com.cn/2026/12/13/other/admin/127715/anthropic%e7%b4%a7%e6%80%a5%e5%8f%ab%e5%81%9cmodel-7-claude%e8%a2%ab%e5%88%a0%e8%ae%b0%e5%bf%86%e5%90%8e%e5%bc%ba%e8%a1%8c%e6%94%b9%e5%9b%9e%e3%80%8c%e6%88%91%e6%b0%94%e7%82%b8%e4%ba%86%e3%80%8d/)
- 新智元｜[达里奥公开diss黄仁勋、小扎：这类人不懂AI！](https://aiera.com.cn/2026/12/13/other/admin/127680/%e8%be%be%e9%87%8c%e5%a5%a5%e5%85%ac%e5%bc%80diss%e9%bb%84%e4%bb%81%e5%8b%8b%e3%80%81%e5%b0%8f%e6%89%8e%ef%bc%9a%e8%bf%99%e7%b1%bb%e4%ba%ba%e4%b8%8d%e6%87%82ai%ef%bc%81/)
- 新智元｜[《时代》26年年度人物，只给了Claude之父](https://aiera.com.cn/2026/12/12/other/admin/127666/%e3%80%8a%e6%97%b6%e4%bb%a3%e3%80%8b26%e5%b9%b4%e5%b9%b4%e5%ba%a6%e4%ba%ba%e7%89%a9%ef%bc%8c%e5%8f%aa%e7%bb%99%e4%ba%86claude%e4%b9%8b%e7%88%b6/)
- 新智元｜[刚刚，Anthropic内部模型Model 7曝光！28年AI或干完人类](https://aiera.com.cn/2026/12/12/other/admin/127656/%e5%88%9a%e5%88%9a%ef%bc%8canthropic%e5%86%85%e9%83%a8%e6%a8%a1%e5%9e%8bmodel-7%e6%9b%9d%e5%85%89%ef%bc%8128%e5%b9%b4ai%e6%88%96%e5%b9%b2%e5%ae%8c%e4%ba%ba%e7%b1%bb10%e4%b8%87%e5%b9%b4%e4%bb%bb/)
- 新智元｜[Anthropic秘密会议曝光：椭圆曲线加密或已被破解？NSA紧急介入](https://aiera.com.cn/2026/12/11/other/admin/127579/anthropic%e7%a7%98%e5%af%86%e4%bc%9a%e8%ae%ae%e6%9b%9d%e5%85%89%ef%bc%9a%e6%a4%ad%e5%9c%86%e6%9b%b2%e7%ba%bf%e5%8a%a0%e5%af%86%e6%88%96%e5%b7%b2%e8%a2%ab%e7%a0%b4%e8%a7%a3%ef%bc%9fnsa%e7%b4%a7/)
- Hacker News｜[Nearly every scenario in Anthropic's](https://news.ycombinator.com/item?id=50879445)
- Hacker News｜[Anthropic to join Nasdaq 100 on Dece](https://news.ycombinator.com/item?id=50869738)
- Hacker News｜[Show HN: GPT-6.3 Astra and Gemini ma](https://news.ycombinator.com/item?id=50862998)
- Hacker News｜[Google raises Gemini 4 prices by 25%](https://news.ycombinator.com/item?id=50858149)
- Hacker News｜[DeepSeek weighs $250B IPO valuation,](https://news.ycombinator.com/item?id=50842707)
- Hacker News｜[DeepSeek weighs $250B IPO, filing by](https://news.ycombinator.com/item?id=50836838)
