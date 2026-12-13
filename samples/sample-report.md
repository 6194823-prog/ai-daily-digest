# AI 产品动态 · 文章与评价日报

_2026-12-09 · 网友讨论 4_

## 今日导读

今天最值得注意的有两条。一是《华尔街日报》报道称 OpenAI 和 Anthropic 正受到向廉价中国模型大规模迁移的威胁，这是对两家公司商业处境的一种判断；二是 Hacker News 的 Show HN 上出现一个项目，让 Qwen4-35B 借助从零自研的 C 引擎，在手机 NPU 上跑出 20tps，这是端侧部署上的工程进展。两条分别落在市场格局和本地推理能力上。

对 WSJ 这条，社区没有跟着标题的叙事走。有网友认为真正构成威胁的是 Neon，并提到 deepseek 此前有势头，但若近期拿不出大东西就会丢掉它，属于质疑媒体归因、把注意力拉回具体模型的一类反应。关于 Anthropic 试图阻止 Claude 被用于破解安全系统的报道，讨论集中在措辞上：有人批评 “crack security systems” 的说法过于幼稚简化，听起来像在防止入侵监控系统而不是防止密码分析，这是对媒体表达的质疑，并未针对 Anthropic 的做法本身。Qwen 那条下的态度则从观望转向想要试用，有人问项目是否已在某处发布、能否上手体验，并报出自己的机型配置（Nothing Phone 4a Pro，Snapdragon 7 Gen 4，带 NPU），想看在自己设备上的实际表现。

值得留意的是，今天这几条线索指向同一方向：模型能力和成本正在向端侧与低价区间移动，而围绕这件事的摩擦，主要来自媒体框架和工程现实之间的落差。后续可以关注 Qwen 这个项目是否放出可运行版本，以及 deepseek 等模型近期有没有新发布。

## OpenAI / GPT

### 网友评价
- **OpenAI and Anthropic Are Threatened by a Mass Shift to Cheap Chinese Models**（Hacker News · 2026-12-09 · 4 条讨论）[查看讨论](https://news.ycombinator.com/item?id=50829407)
  > https://www.wsj.com/tech/ai/openai-anthropic-china-ai-model-...
  > They are threatened by Neon. deepseek had momentum, but unless they drop something big soon, will lose it.
  > Personally? I think they are threatened by their own overdependence on secrecy and protection. I am in the process of transitioning away from frontier providers due to refusals on innocuous projects.

## Anthropic / Claude

### 网友评价
- **OpenAI and Anthropic Are Threatened by a Mass Shift to Cheap Chinese Models**（Hacker News · 2026-12-09 · 4 条讨论）[查看讨论](https://news.ycombinator.com/item?id=50829407)
  > https://www.wsj.com/tech/ai/openai-anthropic-china-ai-model-...
  > They are threatened by Neon. deepseek had momentum, but unless they drop something big soon, will lose it.
  > Personally? I think they are threatened by their own overdependence on secrecy and protection. I am in the process of transitioning away from frontier providers due to refusals on innocuous projects.
- **Anthropic tries to block Claude from being used to crack security systems**（Hacker News · 2026-12-09 · 205 条讨论）[查看讨论](https://news.ycombinator.com/item?id=50825328)
  > Urgh, "crack security systems" is so childishly dumbed-down. It makes it sound like it's preventing hacking of CCTV systems, not preventing cryptanalysis. Pick up a newspaper from even the 1980s and…
  > What's the best model for defense right now? Are we still stuck on GLM 5.3?
  > the real asymmetry is you can take a mythos generated bug report and you won’t even be able to get most models (except opus 4.8) to write a test case or patch it.
- **Anthropic announces Explore, a Claude artifacts app store**（Hacker News · 2026-12-09 · 124 条讨论）[查看讨论](https://news.ycombinator.com/item?id=50829443)
  > Sad to hear they started counting the $200 plan as a tier above the $100 and cutting new features off from the $100. I miss when both $100 and $200 were just Max 5–20x and new features came to both.
  > It amuses me how this all started with simple chat interfaces to an LLM. Now it seems everyone is racing to become the new Microsoft of the LLM world with their LLM Pro Max 365 for Enterprise Teams S…
  > so now you can build apps that you don't own and can't see the code of, but you pay for the tokens to create it? great.

## 通义千问 Qwen

### 网友评价
- **Show HN: Qwen4-35B running at 20tps a on phone NPU with a from-scratch C engine**（Hacker News · 2026-12-09 · 2 条讨论）[查看讨论](https://news.ycombinator.com/item?id=50820622)
  > Have you published this anywhere I can demo? I have a nothing phone 4a pro, with similar specs, although not as good of a CPU, it still has an NPU (Snapdragon 7, Gen 4). Should be able to run at reas…
  > Can you expand on your experience working with NPUs, what do you get? Better power efficiency ? What's the catch ?

---

## 来源清单

- Hacker News｜[OpenAI and Anthropic Are Threatened ](https://news.ycombinator.com/item?id=50829407)
- Hacker News｜[Anthropic tries to block Claude from](https://news.ycombinator.com/item?id=50825328)
- Hacker News｜[Anthropic announces Explore, a Claud](https://news.ycombinator.com/item?id=50829443)
- Hacker News｜[Show HN: Qwen4-35B running at 20tps ](https://news.ycombinator.com/item?id=50820622)
