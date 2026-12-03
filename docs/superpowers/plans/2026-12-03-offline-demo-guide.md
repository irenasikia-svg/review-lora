# 离线演示页改版 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 离线演示页换成嵌入式圆体、加一个跟随滚动的点阵讲解员、每份商品报告顶部加数据生成的 Summary。

**Architecture:** 仍由 `build_offline_demo.py` 生成单个自包含 HTML。新逻辑拆成三个小模块：报告总结（纯数据 → 文字/HTML）、讲解员（像素图 → SVG，台词，CSS/JS）、字体子集（页面用到的字 → woff2）。构建时把三者拼进页面；现场 Gradio 页不动。

**Tech Stack:** Python 3（uv）、fontTools + brotli（子集化，woff2）、原生 JS（IntersectionObserver）、pytest + Playwright（Chromium）。

**Spec:** `docs/superpowers/specs/2026-12-03-offline-demo-guide-design.md`

## Global Constraints

- 只改离线页：`cdt503/app_gradio.py`、`cdt503/demo_render.py` 不改（离线页可以在自己的 CSS 里覆盖它们的样式）。
- 页面不加载任何外部资源；现有 `test_page_is_self_contained` 必须继续通过。
- 字体：Nunito（OFL-1.1）、寒蝉半圆体 ChillRoundM（OFL-1.1，保留字体名）。子集改名为 `RLRoundLatin`、`RLRoundCJK`；`cdt503/offline_demo/fonts/` 里放两份 OFL 许可原文；页脚写明 "Fonts: Nunito (The Nunito Project Authors) and ChillRoundM (ChillType), SIL Open Font License 1.1, subsetted and renamed."
- 两个字体子集 base64 后合计 ≤ 500 KB。
- 总结只用 `summary.json` 里的数字和原话。
- 页面文字不用破折号（— 和 --）、不用分号，和报告文风一致。
- 讲解员名字：Dot。

## Review Focus

1. 手机宽度 375 px：讲解员和气泡不能造成横向滚动，也不能挡住示例按钮 → Task 4 Playwright 测试。
2. 回放中途点另一个示例：讲解员状态要跟着最后一次点击，不能卡在 think → Task 4 测试。
3. 系统"减少动态效果"开着：台词照常切换，只是没有动画 → Task 4 测试。
4. 页面上出现字体子集里没有的字（比如以后改了文案）→ Task 3 覆盖测试。
5. 报告数据不全（某方面没有差评例子、没有满 10 次提及的方面、只有好评）→ Task 1 单元测试，不能报错。

---

### Task 1: 报告总结 `report_summary.py`

**Files:**
- Create: `cdt503/scripts/report_summary.py`
- Test: `cdt503/tests/test_report_summary.py`

**Interfaces:**
- Produces: `summarize(rep: dict, product: str) -> dict`，键：`headline: str`、`praised: dict | None`（`aspect_en, pos, mentions, pct, quote`）、`complaints: list[dict]`（最多 2 个，`aspect_en, neg, quote`）、`pos_pct: int`、`n: int`；`summary_html(rep: dict, product: str) -> str`（`<div class="od-summary">…</div>`）。

规则：
- praised = `mentions >= 10` 的方面里 `pos_rate` 最高的（同分取 mentions 多的）；没有满 10 次的就在全部方面里选；没有任何 pos 时为 None。
- complaints = 按 `neg` 降序、`neg > 0` 的前 2 个。
- quote = 对应 `pos_examples[0][0]` / `neg_examples[0][0]`（观点短语，中文原文），没有例子时为 None。
- headline 模板：`"{product}: {pct}% of {n} reviews are positive. Customers like the {praised} most ({p}% positive), and complain most about {c1} ({k} negative mentions)."`；缺 praised 或 complaints 时去掉对应半句。

- [ ] **Step 1: 写失败测试**

```python
def test_hotel_summary_matches_data():
    rep = json.load(open(HOTEL))  # cdt503/results/product_report/hotel/summary.json
    s = summarize(rep, "Hotel")
    assert s["n"] == 150 and s["pos_pct"] == 53
    assert s["praised"]["aspect_en"] == "Location" and s["praised"]["pct"] == 83
    assert [c["aspect_en"] for c in s["complaints"]] == ["Room & facilities", "Service"]
    assert [c["neg"] for c in s["complaints"]] == [71, 35]
    assert s["complaints"][0]["quote"] == "阴气十足"
    assert "Location" in s["headline"] and "71" in s["headline"]

def test_every_number_in_html_comes_from_data():  # 三份报告
    # summary_html 里出现的每个整数都能在 rep 的数字或 round(100*rate) 里找到

def test_sparse_reports_do_not_crash():
    # 构造：所有方面 mentions < 10；某方面 neg_examples 为空；全是好评（neg=0）
    # 断言：summarize 不报错；全好评时 complaints == [] 且 headline 不含 "complain"

def test_no_dashes_or_semicolons():
    # 三份报告的 summary_html 去掉标签后不含 "—"、"--"、";"、"；"
```

- [ ] **Step 2: 运行，确认失败**：`uv run --with pytest pytest cdt503/tests/test_report_summary.py -q` → ImportError
- [ ] **Step 3: 实现 `summarize` 和 `summary_html`**（HTML 用 `demo_render.esc` 转义；结构：标题行 "Summary"、headline 段落、两行要点：👍 Most praised / 👎 Top complaints，各带中文原话 `<q>`）
- [ ] **Step 4: 运行，确认通过**
- [ ] **Step 5: 提交**

### Task 2: 点阵讲解员 `offline_guide.py`

**Files:**
- Create: `cdt503/scripts/offline_guide.py`
- Test: `cdt503/tests/test_offline_guide.py`

**Interfaces:**
- Produces:
  - `POSES = ("idle", "blink", "wave", "point", "think", "cheer")`，`SPRITES: dict[str, list[str]]`（每帧 16 行 × 16 字符），`PALETTE: dict[str, str]`（`"."` 透明）
  - `sprite_svg(pose: str, px: int = 6, cls: str = "") -> str`：`<svg viewBox="0 0 16 16" width=16*px … shape-rendering="crispEdges">`，同色相邻像素按行合并成一个 `<rect>`
  - `LINES: dict[str, str]`：键 `hero, how, results, try, scan, base_bad, base_ok, lora_ok, report, bye`（英文，一两句）
  - `guide_html() -> str`：固定定位容器 `#rl-guide`（全部姿势各一个 svg，`data-pose`，同时只显示一个）+ 气泡 `#rl-guide-say`（`aria-live="polite"`）+ 收起按钮
  - `GUIDE_CSS: str`、`GUIDE_JS: str`：JS 暴露 `window.rlGuide.say(key)`（换台词 + 对应姿势 + 跳一下）；IntersectionObserver 观察带 `data-guide="<key>"` 的板块
  - 姿势对应：hero→wave，how→point，results→cheer，try→point，scan→think，base_bad→point，base_ok→idle，lora_ok→cheer，report→point，bye→wave；空闲时每 4 s 眨眼一次

- [ ] **Step 1: 写失败测试**

```python
def test_all_frames_are_16x16_and_use_palette():
    for pose in POSES:
        rows = SPRITES[pose]; assert len(rows) == 16 and all(len(r) == 16 for r in rows)
        assert set("".join(rows)) <= set(PALETTE)

def test_sprite_svg_is_pixel_exact():
    svg = sprite_svg("wave", px=4)
    assert 'viewBox="0 0 16 16"' in svg and 'width="64"' in svg and "crispEdges" in svg
    # 所有 rect 覆盖的格子数 == 该帧非 "." 的格子数

def test_every_line_has_a_pose_and_no_dashes():
    for k, v in LINES.items(): assert POSE_FOR[k] in POSES and not any(x in v for x in ("—", "--", ";"))

def test_guide_html_has_every_pose_once():
    h = guide_html(); assert all(h.count(f'data-pose="{p}"') == 1 for p in POSES)
```

- [ ] **Step 2: 运行，确认失败**
- [ ] **Step 3: 实现**。像素小人：圆脑袋的小机器人，蓝身体（#3B5BDB）、白脸、深色描边（#1D1D1F）、黄色天线灯（#F2A93B）、粉色脸颊；wave 抬右手、point 伸手指向左侧、think 手托下巴加问号像素、cheer 双手举起。手机（≤ 760 px）缩到右下角 px=4，气泡最大宽 min(260px, 70vw)；`prefers-reduced-motion` 下不跳不眨眼但照常换台词；点小人切换气泡显示。
- [ ] **Step 4: 运行，确认通过**
- [ ] **Step 5: 提交**

### Task 3: 字体子集 `make_offline_fonts.py`

**Files:**
- Create: `cdt503/scripts/make_offline_fonts.py`、`cdt503/offline_demo/fonts/RLRoundLatin.woff2`、`RLRoundCJK.woff2`、`OFL-Nunito.txt`、`OFL-ChillRound.txt`
- Test: 加到 `cdt503/tests/test_offline_demo.py`

**Interfaces:**
- Consumes: `build_offline_demo.build_page(data)`（Task 4 改过之后的页面）
- Produces: `page_chars(html: str) -> set[str]`（去掉 `<script>`/`<style>` 内容和标签后的可见字符，加上 JSON 数据里的全部字符串字符）；`font_face_css() -> str`（读取两个 woff2，返回两段 `@font-face`，`font-family: "RLRoundLatin"` 用 `font-weight: 400 800`，`"RLRoundCJK"` 单字重）
- 用法：`uv run --with fonttools --with brotli python cdt503/scripts/make_offline_fonts.py --nunito <ttf> --chill <ttf>`；拉丁子集 = 基本拉丁 + 页面用到的符号，保留 `wght` 轴；中文子集 = 页面上的全部 CJK 字和全角标点；name 表改成新名字

- [ ] **Step 1: 写失败测试**

```python
def test_fonts_cover_every_char_on_page():
    # 用 fontTools 读两个 woff2 的 cmap 并集；page_chars(build_page(build_data())) 里除空白外都在并集里

def test_fonts_renamed_and_small():
    # 两个 woff2 的 name ID 1 分别是 RLRoundLatin / RLRoundCJK；base64 后合计 <= 500_000 字节

def test_license_files_present():
    # fonts/ 下两份 OFL 文本都存在且包含 "SIL Open Font License"
```

- [ ] **Step 2: 运行，确认失败**
- [ ] **Step 3: 实现脚本，跑一次生成 woff2**（字体源文件在 scratchpad，不进仓库）
- [ ] **Step 4: 运行，确认通过**
- [ ] **Step 5: 提交**

### Task 4: 拼进离线页 + 新视觉

**Files:**
- Modify: `cdt503/scripts/build_offline_demo.py`（`build_data`、`PAGE_CSS`、`PAGE_JS`、`build_page`）
- Test: `cdt503/tests/test_offline_demo.py`（更新）、新增 `cdt503/tests/test_offline_browser.py`（Playwright）

**Interfaces:**
- Consumes: Task 1 `summary_html`，Task 2 `guide_html/GUIDE_CSS/GUIDE_JS/sprite_svg/LINES`，Task 3 `font_face_css`
- Produces: `build_data()` 每个示例多 `base_valid: bool`（`result_card(...)[1] is not None`），每份报告多 `summary_html`；页面各板块带 `data-guide`（hero、how、results、try、report、页脚 bye）

视觉：`body` 字体 `"RLRoundLatin", "RLRoundCJK", <原系统字体栈>`；背景暖白 `#FBFAF7` 加很淡的点阵底纹（`radial-gradient` 2px 点，间距 22px）；卡片圆角 20px；板块之间用一行像素小方块做分隔；hero 里放大号小人（px=10）和自我介绍气泡；报告区 Summary 卡在报告卡片上方。回放时 `PAGE_JS` 调 `rlGuide.say`：开始 → scan，左边出结果 → base_bad / base_ok，右边出结果 → lora_ok。

- [ ] **Step 1: 写失败测试**

```python
# test_offline_demo.py
def test_reports_have_summary():          # 页面数据里 3 份报告都有 summary_html，且 build_page 里能找到 od-summary 渲染入口
def test_examples_carry_base_validity():  # base_valid 和 recorded.json 的 parse_output 结果一致（示例 1、2、3、4、6 为 False）
def test_sections_wired_to_guide():       # 页面里 data-guide 覆盖 hero/how/results/try/report/bye
def test_footer_credits_fonts():          # 页脚含 "SIL Open Font License"

# test_offline_browser.py（Playwright，file:// 打开生成的 index.html）
def test_guide_follows_scroll():          # 滚到 #report → #rl-guide-say 文本 == LINES["report"]
def test_guide_reacts_to_replay():        # 点示例 1 → 先出现 LINES["scan"]，最后是 LINES["lora_ok"]
def test_last_click_wins():               # 点示例 1，100 ms 后点示例 5 → 等回放结束，气泡是 LINES["lora_ok"]，右栏是示例 5 的结果
def test_reduced_motion_still_talks():    # reduced_motion="reduce" 下滚到 #report，台词照常更新
def test_phone_no_horizontal_scroll():    # 375×812：scrollWidth <= clientWidth；小人包围盒和 .od-pills 按钮不重叠
def test_no_console_errors():             # 整个流程控制台没有 error
```

- [ ] **Step 2: 运行，确认失败**：`uv run --with pytest --with playwright pytest cdt503/tests/test_offline_demo.py cdt503/tests/test_offline_browser.py -q`
- [ ] **Step 3: 实现**（改完后重跑 Task 3 的脚本，让字体子集覆盖新文案）
- [ ] **Step 4: 全部测试通过**：`uv run --with pytest --with playwright --with fonttools --with brotli pytest cdt503/tests -q`
- [ ] **Step 5: 截图自查**（桌面 1280 宽、手机 375 宽各一张；看字体是否是圆体、小人位置、Summary 卡）
- [ ] **Step 6: 生成正式页面并提交**：`uv run python cdt503/scripts/build_offline_demo.py`；复制到 `~/Documents/503/503 pre/离线演示_Offline_Demo.html`；推送 gh-pages 前先问用户
