"""生成离线演示页：一个自包含的 HTML（样式、脚本、数据、字体、图片都内联，不加载外部资源）。

- 讲解员 Dot（offline_guide.py）：hero 里出场自我介绍，往下滚后在右下角跟着板块和回放讲解
- 试用区：8 个内置示例，回放 record_offline_demo.py 录下的真实输出（左边原始模型先出、右边 LoRA 后出）
- 报告区：Hotel / Tablet / Fruit 三份真实生成的商品报告（cdt503/results/product_report/），顶部加数据生成的总结
- 字体：圆体子集（make_offline_fonts.py 生成，页面文案改了要重跑）
结果卡片用 demo_render.py 渲染，和现场演示页一模一样；现场页的代码不改，离线页的样式都写在 PAGE_CSS 里覆盖。

用法：uv run python cdt503/scripts/build_offline_demo.py
输出：cdt503/offline_demo/index.html（发布到 GitHub Pages，也复制一份给本地双击打开）
"""
import base64
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for sub in ("cdt503", "scripts", "cdt503/scripts"):
    sys.path.insert(0, os.path.join(ROOT, sub))

import product_report  # noqa: E402
from aspects_en import ASPECT_EN  # noqa: E402
from common import ASPECTS  # noqa: E402
from demo_render import (CSS, HEAD_JS, esc, intro_html, result_card, scanning_card,  # noqa: E402
                         section_head, waiting_card)
from make_offline_fonts import font_face_css  # noqa: E402
from offline_guide import GUIDE_CSS, LINES, guide_html, guide_js, sprite_svg  # noqa: E402
from report_summary import summary_html  # noqa: E402

RECORDED = os.path.join(ROOT, "cdt503/offline_demo/recorded.json")
REPORTS = [("Hotel", "hotel"), ("Tablet", "tablet"), ("Fruit", "fruit")]
OUT = os.path.join(ROOT, "cdt503/offline_demo/index.html")
REPO = "github.com/irenasikia-svg/review-lora"


def _label(text, n=14):
    return text if len(text) <= n else text[:n] + "…"


def build_data():
    """页面用到的全部数据：每个示例的扫描卡片和结果卡片（HTML）、录到的用时、原始模型输出是否合格；
    三份报告的 HTML、总结和图。"""
    records = json.load(open(RECORDED, encoding="utf-8"))["records"]
    examples = []
    for r in records:
        t = r["text"]
        base_html, base_parsed = result_card(r["base"], t)
        examples.append({
            "text": t, "label": _label(t),
            "base_ms": r["base"]["ms"], "lora_ms": r["lora"]["ms"],
            "base_scan": scanning_card(t, "Base model"), "lora_scan": scanning_card(t, "LoRA model"),
            "wait": waiting_card("Waiting for the base model…"),
            "base_html": base_html, "lora_html": result_card(r["lora"], t)[0],
            "base_valid": base_parsed is not None,
            "lora_aspects": len((result_card(r["lora"], t)[1] or {}).get("方面", [])),
        })
    reports = []
    for name, key in REPORTS:
        d = os.path.join(ROOT, "cdt503/results/product_report", key)
        rep = json.load(open(os.path.join(d, "summary.json"), encoding="utf-8"))
        png = base64.b64encode(open(os.path.join(d, "aspects.png"), "rb").read()).decode()
        reports.append({"name": name, "html": product_report.render_html(rep), "summary_html": summary_html(rep, name),
                        "img": "data:image/png;base64," + png})
    return {"examples": examples, "reports": reports}


FONT_STACK = ('"RLRoundLatin", "RLRoundCJK", ui-rounded, -apple-system, BlinkMacSystemFont, "PingFang SC", '
              '"Hiragino Sans GB", "Microsoft YaHei", "Noto Sans SC", sans-serif')

# 离线页的视觉：暖白底 + 很淡的点阵底纹、圆体、黑色细描边加错位阴影（和 Dot 的像素风呼应），沿用原来的蓝 / 绿 / 红
PAGE_CSS = """
/* 现场页这两个变量来自 Gradio 主题（Soft 浅色），离线页没有主题，要自己定义，否则虚线框和分隔线都不显示 */
:root { --border-color-primary: #e5e7eb; --body-text-color-subdued: #9ca3af; --ink: #1D1D1F; --blue: #3B5BDB;
  --paper: #FBFAF7; --line: #E9E5DC; --pop: 5px 5px 0 rgba(59,91,219,.16); }
html, body { background: var(--paper) !important; }
body { margin: 0; font: 16px/1.6 __FONT__; color: var(--ink);
  background-image: radial-gradient(rgba(29,29,31,.08) 1px, transparent 1.3px) !important; background-size: 22px 22px !important; }
.gradio-container { padding: 0 20px 120px; box-sizing: border-box; background: transparent !important; }
button { font-family: inherit; }
h1, h2, h3, .rl-kpi .big, .rl-eyebrow { font-weight: 800 !important; letter-spacing: -.01em !important; }
.rl-hero { padding-top: 72px; }
.rl-hero h1 { letter-spacing: -.02em !important; }
.rl-eyebrow { display: inline-block; background: #fff; border: 2px solid var(--ink); border-radius: 999px; padding: 4px 14px;
  font-size: 13px; color: var(--blue); }
.rl-cta .pri { border: 2px solid var(--ink); box-shadow: 3px 3px 0 var(--ink); }
.rl-cta .pri:active { transform: translate(2px, 2px); box-shadow: 1px 1px 0 var(--ink); }
.od-hello { display: flex; align-items: center; justify-content: center; gap: 18px; margin: 40px auto 0; max-width: 620px; }
.od-hello-bot { position: relative; width: 128px; height: 128px; flex: none; }
.od-hello-bot svg { position: absolute; inset: 0; width: 128px; height: 128px; }
.od-hello-bot svg + svg { animation: od-swap 1.2s steps(1) infinite; }
@keyframes od-swap { 0% { opacity: 0; } 50% { opacity: 1; } }
.od-hello-say { background: #fff; border: 2px solid var(--ink); border-radius: 18px; padding: 14px 18px; text-align: left;
  font-size: 17px; line-height: 1.5; box-shadow: var(--pop); position: relative; }
.od-hello-say::before { content: ""; position: absolute; left: -10px; top: 50%; width: 10px; height: 10px;
  background: var(--ink); transform: translateY(-50%); }
.rl-hero-card { border: 2px solid var(--ink); box-shadow: var(--pop) !important; border-radius: 24px; }
.rl-band { background: #fff; border: 2px solid var(--line); }
.rl-feature { background: var(--paper); border: 2px solid var(--line); border-radius: 20px; }
.rl-kpi { background: #fff; border: 2px solid var(--line); border-radius: 20px; }
.rl-kpi .big { color: var(--blue); }
.od-divider { height: 8px; width: 104px; margin: 8px auto 0; background:
  linear-gradient(90deg, #3B5BDB 0 8px, transparent 8px 24px, #F2A93B 24px 32px, transparent 32px 48px,
  #2E9E6A 48px 56px, transparent 56px 72px, #E0603F 72px 80px, transparent 80px 96px, #3B5BDB 96px 104px); }
.rl-window { border: 2px solid var(--ink); box-shadow: var(--pop) !important; border-radius: 24px !important; }
.rl-window::before { background: #F2A93B; box-shadow: 20px 0 0 #2E9E6A, 40px 0 0 #E0603F; border-radius: 2px; }
.od-note { max-width: 760px; margin: 28px auto 0; background: #fff; border: 2px dashed var(--line); border-radius: 16px;
  padding: 14px 20px; color: #6E6E73; font-size: 14px; text-align: center; }
.od-pills { display: flex; flex-wrap: wrap; gap: 8px; margin: 4px 0 18px; }
.od-pills button { font: inherit; font-size: 14px; border: 2px solid var(--ink); background: #fff; color: var(--ink);
  border-radius: 999px; padding: 6px 14px; cursor: pointer; transition: transform .12s, box-shadow .12s; }
.od-pills button:hover { transform: translate(-1px, -1px); box-shadow: 3px 3px 0 var(--ink); }
.od-pills button.on { background: var(--blue); color: #fff; box-shadow: 3px 3px 0 var(--ink); }
.od-two { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
.od-col h3 { font-size: 17px; margin: 0 0 12px; }
.od-col.rl-lora { padding: 14px 16px !important; }
.od-hint { color: #6E6E73; font-size: 14px; margin: 0 0 10px; }
.od-summary { background: #F3F6FF; border: 2px solid var(--ink); border-radius: 18px; padding: 16px 20px; margin: 0 0 22px;
  box-shadow: 4px 4px 0 rgba(29,29,31,.1); }
.od-summary-k { display: flex; align-items: center; gap: 8px; font-size: 12px; font-weight: 800; letter-spacing: .08em;
  text-transform: uppercase; color: var(--blue); }
.od-summary-k::before { content: ""; width: 10px; height: 10px; background: var(--blue); }
.od-summary p { font-size: 18px; line-height: 1.5; margin: 6px 0 10px; font-weight: 700; }
.od-summary ul { list-style: none; padding: 0; margin: 0; display: grid; gap: 6px; font-size: 15px; }
.od-summary li { display: flex; gap: 8px; align-items: baseline; flex-wrap: wrap; }
.od-summary li::before { content: ""; flex: none; width: 9px; height: 9px; transform: translateY(-1px); }
.od-summary li.pos::before { background: #2E9E6A; } .od-summary li.neg::before { background: #E0603F; }
.od-summary li b { font-weight: 800; }
.od-summary q { color: #6E6E73; } .od-summary q::before { content: "“"; } .od-summary q::after { content: "”"; }
.od-report img { max-width: 560px; width: 100%; display: block; margin: 18px auto 0; }
details.od-aspects { margin-top: 22px; font-size: 14px; }
details.od-aspects table { border-collapse: collapse; width: 100%; margin-top: 8px; }
details.od-aspects td, details.od-aspects th { text-align: left; padding: 4px 8px; border-top: 1px solid #E3E5EC; vertical-align: top; }
.rl-foot small { display: block; margin-top: 10px; font-size: 11.5px; color: #9A9AA0; }
@media (max-width: 760px) {
  .od-two { grid-template-columns: 1fr; }
  .od-hello { flex-direction: column; gap: 10px; }
  .od-hello-bot, .od-hello-bot svg { width: 96px; height: 96px; }
  .od-hello-say { font-size: 15px; }
  .od-hello-say::before { left: 50%; top: -10px; transform: translateX(-50%); }
  .od-summary p { font-size: 16px; }
}
@media (prefers-reduced-motion: reduce) { .od-hello-bot svg + svg { animation: none; opacity: 0; } }
""".replace("__FONT__", FONT_STACK)

# 回放：左边扫描 → 左边结果 → 右边扫描 → 右边结果。用时取录到的毫秒数，限制在 0.8–2.2 秒之间（看得清又不拖）；
# 点别的示例时取消上一次还没走完的回放。每一步告诉讲解员（window.rlGuide，没有就跳过）
PAGE_JS = """<script>
(function () {
  var data = JSON.parse(document.getElementById("rl-data").textContent);
  var left = document.getElementById("od-left"), right = document.getElementById("od-right");
  var review = document.getElementById("od-review"), timers = [];
  var clamp = function (ms) { return Math.max(800, Math.min(2200, ms)); };
  var guide = function (k) { try { if (window.rlGuide) window.rlGuide.say(k); } catch (e) {} };
  function play(i) {
    timers.forEach(clearTimeout); timers = [];
    var ex = data.examples[i];
    document.querySelectorAll("[data-example]").forEach(function (b) { b.classList.toggle("on", +b.dataset.example === i); });
    review.textContent = ex.text;
    left.innerHTML = ex.base_scan; right.innerHTML = ex.wait;
    guide("scan");
    var t1 = clamp(ex.base_ms), t2 = t1 + clamp(ex.lora_ms);
    timers.push(setTimeout(function () {
      left.innerHTML = ex.base_html; right.innerHTML = ex.lora_scan; guide(ex.base_valid ? "base_ok" : "base_bad");
    }, t1));
    timers.push(setTimeout(function () { right.innerHTML = ex.lora_html; guide(ex.lora_aspects ? "lora_ok" : "lora_none"); }, t2));
  }
  function showReport(i) {
    var r = data.reports[i];
    document.querySelectorAll("[data-report]").forEach(function (b) { b.classList.toggle("on", +b.dataset.report === i); });
    document.getElementById("od-report").innerHTML = r.summary_html + r.html +
      '<img alt="Aspects mentioned, by sentiment" src="' + r.img + '">';
  }
  document.querySelectorAll("[data-example]").forEach(function (b) { b.addEventListener("click", function () { play(+b.dataset.example); }); });
  document.querySelectorAll("[data-report]").forEach(function (b) { b.addEventListener("click", function () { showReport(+b.dataset.report); }); });
  showReport(0);
})();
</script>"""

DIVIDER = '<div class="od-divider" aria-hidden="true"></div>'


def _intro():
    """现场页的三段介绍（demo_render.intro_html）加上：hero 里的大 Dot 和自我介绍、各板块的讲解员标记。"""
    hello = (f'<div class="od-hello"><div class="od-hello-bot">{sprite_svg("idle", px=8)}{sprite_svg("wave", px=8)}</div>'
             f'<div class="od-hello-say">{esc(LINES["hero"])}</div></div>')
    h = intro_html().replace(">Try it live<", ">Try the demo<")
    swaps = [
        ('<section class="rl-hero reveal">', '<section class="rl-hero reveal" data-guide="hero">'),
        ('<div class="rl-hero-card">', hello + '<div class="rl-hero-card">'),
        ('<section id="how" class="rl-band">', '<section id="how" class="rl-band" data-guide="how">'),
        ('<section id="results" class="rl-results">', '<section id="results" class="rl-results" data-guide="results">'),
        ('<h2 class="reveal">How it works.</h2>', '<h2 class="reveal">How it works.</h2>' + DIVIDER),
        ('<h2 class="reveal">Small model. Near-teacher results.</h2>',
         '<h2 class="reveal">Small model. Near-teacher results.</h2>' + DIVIDER),
    ]
    for a, b in swaps:
        assert h.count(a) == 1, a  # 现场页的结构变了就在这里报错，而不是悄悄漏掉
        h = h.replace(a, b)
    return h


FONT_CREDIT = ("Fonts: Nunito (The Nunito Project Authors) and ChillRoundM (ChillType), "
               "SIL Open Font License 1.1, subsetted and renamed.")


def build_page(data):
    ex_buttons = "".join(f'<button type="button" data-example="{i}" title="{esc(e["text"])}">{esc(e["label"])}</button>'
                         for i, e in enumerate(data["examples"]))
    rep_buttons = "".join(f'<button type="button" data-report="{i}">{esc(r["name"])} · 150 reviews</button>'
                          for i, r in enumerate(data["reports"]))
    aspects = "".join(f"<tr><td>{esc(ASPECT_EN[k])}</td><td>{esc(k)}</td><td>{esc(v)}</td></tr>" for k, v in ASPECTS.items())
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")  # 防止数据里的 </ 提前结束 <script>
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Beyond Star Ratings · offline demo</title>
<style>{font_face_css()}{CSS}{PAGE_CSS}{GUIDE_CSS}</style>
{HEAD_JS}
</head>
<body>
<div class="gradio-container">
{_intro()}
<p class="od-note">Offline version: every result on this page was recorded from the real model (Qwen3-1.7B + our LoRA
adapter, on an Apple M5 with MLX) and is replayed here. You can click the examples, but not type your own review.</p>
<section data-guide="try">
{section_head("Try the demo.", "Recorded answers of the same 1.7B model: as-is, and with our LoRA adapter.", "try")}
{DIVIDER}
<div class="rl-window">
  <p class="od-hint">Recorded outputs from the real model, replayed here. Click an example: the base model answers
  first, then the fine-tuned one.</p>
  <div class="od-pills">{ex_buttons}</div>
  <div class="rl-review" id="od-review">Pick an example above.</div>
  <div class="od-two">
    <div class="od-col"><h3>Base model (no fine-tuning)</h3><div id="od-left">{waiting_card("Results appear here")}</div></div>
    <div class="od-col rl-lora"><h3>LoRA fine-tuned</h3><div id="od-right">{waiting_card("Results appear here")}</div></div>
  </div>
  <details class="od-aspects"><summary>The 16 aspects the model may choose from</summary>
    <table><tr><th>Aspect</th><th>中文</th><th>Covers</th></tr>{aspects}</table></details>
</div>
</section>
<section data-guide="report">
{section_head("A whole product, in one report.", "Reports generated by the real model on 150 unseen reviews each.", "report")}
{DIVIDER}
<div class="rl-window">
  <div class="od-pills">{rep_buttons}</div>
  <div id="od-report" class="od-report"></div>
  <p class="od-hint" style="margin-top:16px">The samples come from a dataset that mixes positive and negative reviews
  roughly 50/50 by design, so their positive share is not that of a real product.</p>
</div>
</section>
<div class="rl-foot" data-guide="bye">Han Daiyuan · Li Mingtai · Lingnan University · CDT503<br>Code: {REPO}
<small>{FONT_CREDIT}</small></div>
</div>
{guide_html()}
<script type="application/json" id="rl-data">{blob}</script>
{PAGE_JS}
{guide_js()}
</body>
</html>
"""


def main():
    html = build_page(build_data())
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"已生成 {OUT}（{len(html) // 1024} KB）")


if __name__ == "__main__":
    main()
