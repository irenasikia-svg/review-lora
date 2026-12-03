# 粒子 Dot Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax.

**Goal:** 把离线页的讲解员 Dot 换成全屏画布上的粒子角色：更大、跨页面移动、讲解动作、回放反应。

**Architecture:** `offline_guide.py` 继续管像素图、台词、气泡 DOM；新增的画布渲染脚本也放在里面（`GUIDE_JS` 整体替换）。
画布 `#rl-dot` 固定铺满视口、点击穿透；透明按钮 `#rl-dot-hit` 跟着 Dot 走；气泡 `#rl-guide-say` 每帧定位到 Dot 旁边。
`window.rlGuide` 保留 `say(key)`，新增 `state()` 供测试读位置、大小、姿势。

**Tech Stack:** 原生 JS + Canvas 2D，pytest + Playwright。

**Spec:** `docs/superpowers/specs/2026-12-03-particle-dot-design.md`（上一版：`2026-12-03-offline-demo-guide-design.md`）

## Global Constraints

- 只改离线页（`app_gradio.py`、`demo_render.py` 不动），不加载外部资源。
- 画布 `pointer-events: none`、`z-index: 2147483000`（页面最上层），点击穿透。
- 尺寸：桌面 Dot 高 ≥ 150 px（目标 176 = 16 × 11），手机 ≈ 100 px（16 × 6.25），hero 里桌面 208 px、手机 144 px。
- 减少动态效果：位置和姿势直接切换（`state().settled` 立刻为 true），不散、不闪、不循环动作。
- 台词沿用 `LINES`，回放钩子沿用 `rlGuide.say`。

## Review Focus

1. 手机 375 px：Dot 和气泡不能造成横向滚动，Dot 的点击按钮不能盖住示例按钮 → Task 2 测试。
2. 画布盖住整页：页面上的按钮必须照样能点 → Task 2 测试（点击示例 + 回放照常）。
3. 回放中途点另一个示例：最后一次点击说了算 → 保留原测试。
4. 窗口大小改变（转屏、拖窗口）：Dot 要回到视口内 → Task 2 测试（resize 后 state 在视口内）。
5. 标签页切到后台：动画暂停，回来不跳乱 → 不单测，代码里用 `visibilitychange` 暂停。

---

### Task 1: 讲解动作需要的帧

**Files:** Modify `cdt503/scripts/offline_guide.py`；Test `cdt503/tests/test_offline_guide.py`

**Interfaces:** Produces `GESTURES: dict[str, list[str]]`（姿势 → 讲话时循环的帧，帧都在 `POSES` 里）、
`MOUTH_OPEN: list[tuple[int, int]]`（张嘴时额外画成描边色的格子 (行, 列)，所有姿势的嘴都在第 7–8 行第 7–8 列）、
`sprite_data() -> dict`（`{"sprites", "palette", "gestures", "mouth", "lines", "pose_for"}`，给 JS 用）。

- [ ] 测试：每个 `POSE_FOR` 里的姿势在 `GESTURES` 里有循环；循环里的帧都在 `POSES`；`MOUTH_OPEN` 的格子在每个姿势里原本都是脸（`W` 或 `K`）。
- [ ] 跑测试看失败 → 实现 → 跑测试通过 → 提交。

### Task 2: 画布粒子渲染、跨页面移动、讲解动作

**Files:** Modify `cdt503/scripts/offline_guide.py`（`GUIDE_CSS`、`GUIDE_JS`、`guide_html`）、`cdt503/scripts/build_offline_demo.py`（hero 里 `.od-hello-bot` 变成空的占位框，Dot 由画布画在那里）；
Test `cdt503/tests/test_offline_guide.py`、`cdt503/tests/test_offline_browser.py`

**Interfaces:** `guide_html()` 输出 `<canvas id="rl-dot" aria-hidden="true">`、`<button id="rl-dot-hit" aria-label=… aria-expanded>`、`<div id="rl-guide-say" aria-live="polite">`；
`window.rlGuide.state() -> {key, pose, x, y, size, settled}`（x、y 是 Dot 左上角在视口里的像素坐标，size 是高度）。

位置规则（桌面宽 ≥ 760）：hero 且占位框在视野里 → 占位框位置、hero 尺寸；否则 how / report → 左下（x = 16），
results / try / bye → 右下（x = 视口宽 − size − 16），y = 视口高 − size − 20。手机：hero 同上，其余一律右下（x = 宽 − size − 8，y = 高 − size − 12）。

- [ ] 测试（Python）：`guide_html` 有画布、点击按钮、气泡，各一次；`GUIDE_CSS` 里画布 `pointer-events: none`。
- [ ] 测试（浏览器）：
  - `test_canvas_is_top_layer_and_click_through`：画布 fixed、铺满视口、z-index ≥ 2147483000；点示例按钮后回放照常（右栏出现结果）。
  - `test_dot_lives_in_hero_then_moves`：页面顶部时 Dot 中心在 `.od-hello-bot` 框内、size ≥ 190；滚到 #how 后 x < 视口宽 / 2；滚到 #try 后 x > 视口宽 / 2；size ≥ 150。
  - `test_dot_settles_instantly_with_reduced_motion`：减少动态效果下滚到 #report，200 ms 内 `settled` 为 true，台词是 report。
  - `test_dot_back_in_view_after_resize`：滚到 #try 后把窗口从 1280 宽改成 700 宽，等 1.5 s，Dot 整个在视口内。
  - 改写：`test_phone_no_horizontal_scroll` 改成检查 `#rl-dot-hit` 不盖住示例按钮；`test_bubble_steps_aside_then_comes_back` 改成点 `#rl-dot-hit`。
- [ ] 跑测试看失败 → 实现 → 全部测试通过 → 重跑字体子集（台词没变也跑一次，覆盖测试兜底）→ 生成页面 → 提交。

### Task 3: 截图自查和收尾

- [ ] 桌面 1280 和手机 375 各截 hero、演示回放中、报告三张，看粒子质感、大小、位置、气泡不挡关键内容。
- [ ] 复制到 `~/Documents/503/503 pre/离线演示_Offline_Demo.html`，提交；推送 gh-pages 前问用户。
