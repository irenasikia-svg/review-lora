# 演示脚本：离线演示页（PPT 第 6 页，6 分钟版约 1 分 10 秒，8 分钟版约 1 分 40 秒）

Han Daiyuan 一个人操作电脑并讲解，Li Mingtai 不插话。演示放在 LoRA 那页之后，讲完交给 Li Mingtai 讲调参和结果。
演示用的是**离线演示页**：真实模型事先录下的回答，在网页里回放，不用开模型、不怕网络出问题。
下面的英文就是要说的话，和讲稿第 6 页一致（这里写的是 6 分钟版；8 分钟版多两句，见讲稿）。

网页：https://irenasikia-svg.github.io/review-lora/ （PPT 第 6 页有链接）；没网时双击 `503 pre/离线演示_Offline_Demo.html`。

---

## 上台前

- [ ] 浏览器打开离线演示页，**停在页面最上面**，等左下角的讲解员 Dot 出现、说完第一句话
- [ ] 浏览器放大到投影上看得清（⌘ + 加号），确认 Dot 还在左下角、没有挡住示例按钮
- [ ] 第二个标签页也打开同一个网页备用（万一第一个页面被不小心滚乱）
- [ ] PPT 停在第 6 页，用 ⌘ + Tab 在 PPT 和浏览器之间切换

## 讲解步骤

### 0:00 — 介绍网页和 Dot（10 秒）

切到浏览器（页面最上面，Dot 在左下角挥手）。

> "This is our demo page, with Dot as our guide. Every answer was recorded from the real model, so it works anywhere, even offline."

### 0:10 — 一条评论：原始模型 vs 微调（35 秒）

点页面上的 **Try the demo** 按钮，跳到演示区；点第一个示例 *果子特别棒没有伤比超市便宜又好吃*。

预期：左边先显示"Base model is reading…"，Dot 手托下巴；约 2 秒后左边出 **✗ Invalid output — Aspect "味道" is not in the allowed list**；
再约 2 秒右边出 ✓ Taste +、Price +，原文里的观点被标出来，Dot 举起双手。左边出结果后讲左边，右边出结果后再讲右边。

> "I click a fruit review. The same model answers twice. Without our adapter, it invents an aspect, flavour, that is not on our list. With it, we get Taste and Price, both positive."

### 0:45 — 一整个商品的报告（15 秒）

往下滚到 **A whole product, in one report**（默认显示 Hotel）。指一下最上面的 Summary 卡片。

预期：Summary 写着 *Hotel: 53% of 150 reviews are positive. Location gets the best ratings (83% positive), and Room & facilities draws the most complaints (71 negative mentions).*

> "Below is a whole product: 150 hotel reviews in one report. Location gets the best ratings, and rooms draw the most complaints."

### 1:00 — 交接（10 秒）

切回 PPT 第 6 页（链接在左下角），翻到第 7 页。

> "The link is on the slide. Li Mingtai will now explain the tuning and the results."

**备用（时间够或被问到时）**：
- 示例 6 *还没用，用了再来评价* → 右边 "No specific aspect mentioned."，Dot 会说模型没有乱编方面。
  > "And when a review says nothing concrete, it doesn't make anything up."
- 报告区点 **Tablet** 或 **Fruit**，换一个商品看总结。

---

## 出问题时怎么办（不要现场调试）

| 情况 | 做法 | 说法 |
|---|---|---|
| 网页打不开（没网） | 双击 `503 pre/离线演示_Offline_Demo.html`，内容完全一样 | 不用解释，直接继续 |
| Dot 没出现（个别电脑不支持 WebGL） | 不影响演示：示例回放和报告照常，照讲稿讲，跳过介绍 Dot 的半句 | "This is our demo page. Every answer was recorded from the real model…" |
| 页面被滚乱 / 点错 | 切到第二个标签页，或刷新（⌘ + R）后点 Try the demo | 不用解释 |
| 被问"是不是实时的" | 照实说是录的；见问答准备 Q4 | "It replays answers the real model gave on my laptop…" |

## 彩排检查

- [ ] 点击和讲话的节奏：一句话说完再点下一步，等结果出来再讲（回放一条示例约 4 秒）
- [ ] 6 分钟版整段控制在 1 分 10 秒内（8 分钟版 1 分 40 秒）
- [ ] 投影分辨率下 Dot 的气泡不挡住示例按钮和 Summary（气泡 5 秒后会自己让开）
- [ ] 实时版（`503/汇报/启动演示.command`，用真实模型现场跑）只在课后有人想看时再开，不放进正式演示
