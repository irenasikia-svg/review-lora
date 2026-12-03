"""离线演示页的点阵讲解员 Dot。

像素图写成文字（一个字符一种颜色），生成内联 SVG（同色相邻像素按行合并成一个 rect），不用图片文件。
页面上：开头 hero 里放一个大的 Dot；往下滚以后，右下角的小 Dot 跟着板块换姿势、换台词；
演示回放时由回放脚本调用 window.rlGuide.say(键) 让它反应。
"""
from demo_render import esc

PALETTE = {".": None, "K": "#1D1D1F", "B": "#3B5BDB", "L": "#7C93F2", "W": "#FFFFFF", "P": "#F5A3B5",
           "Y": "#F2A93B"}

_HEAD = [
    ".......YY.......",
    ".......KK.......",
    "....KKKKKKKK....",
    "...KBBBBBBBBK...",
    "...KBWWWWWWBK...",
    "...KBWKWWKWBK...",
    "...KBWKWWKWBK...",
    "...KBPWWWWPBK...",
    "...KBWWKKWWBK...",
    "...KBBBBBBBBK...",
    "....KKKKKKKK....",
]
_BODY = [
    "...KKBBLLBBKK...",
    "..KBKBBBBBBKBK..",
    "..KKKBBBBBBKKK..",
    "....KBBKKBBK....",
    "....KKK..KKK....",
]


def _frame(**rows):
    """在站立姿势上替换几行：_frame(r5="...", r12="...")。"""
    base = _HEAD + _BODY
    for k, v in rows.items():
        base[int(k[1:])] = v
    return base


SPRITES = {
    "idle": _frame(),
    "blink": _frame(r5="...KBWWWWWWBK...", r6="...KBWKWWKWBK..."),  # 眨眼：眼睛那两行变成一条线
    "wave": _frame(
        r4="...KBWWWWWWBKKKK", r5="...KBWKWWKWBKKBK", r6="...KBWKWWKWBKKBK",
        r7="...KBPWWWWPBKKBK", r8="...KBWWKKWWBKKBK", r9="...KBBBBBBBBKKBK",
        r10="....KKKKKKKK.KBK", r11="...KKBBLLBBKKKK.", r12="..KBKBBBBBBK....", r13="..KKKBBBBBBK...."),
    "point": _frame(
        r5="...KBKWWKWWBK...", r6="...KBKWWKWWBK...",
        r11="KKKKKBBLLBBKK...", r12="KBBBBBBBBBBKBK..", r13="KKKKKBBBBBBKKK.."),
    "think": _frame(
        r0=".......YY....YY.", r1=".......KK......Y", r2="....KKKKKKKK..Y.", r4="...KBWWWWWWBK.Y.",
        r5="...KBWKWWKWBK...", r6="...KBWWWWWWBK...", r10="....KKKKKBBKK..."),
    "cheer": _frame(
        r1=".Y.....KK.....Y.",
        r4="KKKKBWWWWWWBKKKK", r5="KBKKBWKWWKWBKKBK", r6="KBKKBWKWWKWBKKBK",
        r7="KBKKBPWKKWPBKKBK", r8="KBKKBWWKKWWBKKBK", r9="KBKKBBBBBBBBKKBK",
        r10=".KBKKKKKKKKKKBK.", r11="..KKKBBLLBBKKK..", r12="....KBBBBBBK....", r13="....KBBBBBBK...."),
}
POSES = ("idle", "blink", "wave", "point", "think", "cheer")

# 台词（英文，和页面一致；不用破折号和分号）
LINES = {
    "hero": "Hi, I'm Dot! Stars tell you if people are happy. Let me show you how we find out why.",
    "how": "A big 30B model labels 2,425 real reviews. A small 1.7B model learns from those labels. All on one laptop.",
    "results": "The small model scores 0.80 on the test set, about as good as its big teacher on our own labels.",
    "try": "Pick a review below. The same model answers twice: first as it is, then with our LoRA adapter.",
    "scan": "Reading the review…",
    "base_bad": "See that? The base model broke the rules, so a program can't use its answer.",
    "base_ok": "The base model gave a usable answer this time. Compare what each one found.",
    "lora_ok": "With LoRA: valid output, and each aspect it found is marked in the review.",
    "lora_none": "Nothing concrete in this review, so the fine-tuned model reports no aspect instead of making one up.",
    "report": "Now a whole product: 150 reviews in one report. Start with the summary on top.",
    "bye": "Thanks for visiting! The code is on GitHub.",
}
POSE_FOR = {"hero": "wave", "how": "point", "results": "cheer", "try": "point", "scan": "think",
            "base_bad": "point", "base_ok": "idle", "lora_ok": "cheer", "lora_none": "point", "report": "point", "bye": "wave"}


def sprite_svg(pose, px=6, cls=""):
    rects = []
    for y, row in enumerate(SPRITES[pose]):
        x = 0
        while x < 16:
            ch = row[x]
            run = 1
            while x + run < 16 and row[x + run] == ch:
                run += 1
            if PALETTE[ch]:
                rects.append(f'<rect x="{x}" y="{y}" width="{run}" height="1" fill="{PALETTE[ch]}"/>')
            x += run
    c = f' class="{esc(cls)}"' if cls else ""
    return (f'<svg{c} viewBox="0 0 16 16" width="{16 * px}" height="{16 * px}" shape-rendering="crispEdges" '
            f'aria-hidden="true" data-pose="{pose}">{"".join(rects)}</svg>')


def guide_html():
    poses = "".join(sprite_svg(p, px=5, cls="rl-pose" + (" on" if p == POSE_FOR["hero"] else "")) for p in POSES)
    return (f'<div id="rl-guide" class="rl-guide away" data-key="hero">'
            f'<button type="button" class="rl-guide-bot" aria-label="Dot, the guide. Tap to hide or show what Dot says"'
            f' aria-expanded="true">{poses}</button>'
            f'<div id="rl-guide-say" class="rl-guide-say" aria-live="polite">{esc(LINES["hero"])}</div></div>')


GUIDE_CSS = """
.rl-guide { position: fixed; right: 22px; bottom: 22px; z-index: 50; display: flex; flex-direction: row-reverse;
  align-items: flex-end; gap: 10px; transition: opacity .35s, transform .35s; }
.rl-guide.away { opacity: 0; transform: translateY(24px); pointer-events: none; }
.rl-guide-bot { background: none; border: 0; padding: 0; cursor: pointer; line-height: 0; }
.rl-guide-bot svg { width: 80px; height: 80px; image-rendering: pixelated; }
.rl-pose { display: none; } .rl-pose.on { display: block; }
.rl-guide-say { max-width: 270px; background: #fff; color: #1D1D1F; border: 2px solid #1D1D1F; border-radius: 16px;
  padding: 10px 14px; font-size: 14.5px; line-height: 1.5; margin-bottom: 46px; box-shadow: 4px 4px 0 rgba(29,29,31,.13);
  position: relative; }
.rl-guide-say::after { content: ""; position: absolute; right: -8px; bottom: 14px; width: 8px; height: 8px;
  background: #1D1D1F; box-shadow: -2px -2px 0 2px #fff inset; }
/* 说完几秒后气泡让开（faded），点 Dot 再出现；quiet 是用户自己关掉 */
.rl-guide-say { transition: opacity .3s, visibility .3s; }
.rl-guide.quiet .rl-guide-say, .rl-guide.faded .rl-guide-say { opacity: 0; visibility: hidden; pointer-events: none; }
.rl-guide.hop .rl-guide-bot { animation: rl-hop .5s steps(5) 1; }
@keyframes rl-hop { 0% { transform: translateY(0); } 40% { transform: translateY(-14px); } 100% { transform: translateY(0); } }
@media (max-width: 760px) {
  .rl-guide { right: 10px; bottom: 10px; gap: 6px; }
  .rl-guide-bot svg { width: 56px; height: 56px; }
  .rl-guide-say { max-width: min(230px, 62vw); font-size: 13px; padding: 8px 11px; margin-bottom: 34px; }
}
@media (prefers-reduced-motion: reduce) {
  .rl-guide, .rl-guide.hop .rl-guide-bot, .rl-guide-say { transition: none; animation: none; }
}
"""

# 讲解员脚本：板块进入视野时换台词；hero 在视野里时右下角的小 Dot 藏起来（hero 里有大 Dot）；
# 空闲 6 秒回到 idle 姿势并偶尔眨眼；减少动态效果时不跳不眨眼，但照常换台词。全部包在 try 里，出错也不影响页面
GUIDE_JS = """<script>
(function () {
  try {
    var LINES = __LINES__, POSE = __POSE__;
    var REPLAY = { scan: 1, base_bad: 1, base_ok: 1, lora_ok: 1, lora_none: 1 };
    var box = document.getElementById("rl-guide"), say = document.getElementById("rl-guide-say");
    var bot = box.querySelector(".rl-guide-bot");
    var calm = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var key = "hero", idleTimer = null, fadeTimer = null;
    var FADE_MS = 5000;  // 气泡停留时间：够读完一句话，又不会一直挡着内容
    var speak = function () {
      box.classList.remove("faded", "quiet"); bot.setAttribute("aria-expanded", "true");
      clearTimeout(fadeTimer);
      fadeTimer = setTimeout(function () { box.classList.add("faded"); bot.setAttribute("aria-expanded", "false"); }, FADE_MS);
    };
    var show = function (pose) {
      box.querySelectorAll(".rl-pose").forEach(function (s) { s.classList.toggle("on", s.dataset.pose === pose); });
    };
    var rest = function () {
      clearTimeout(idleTimer);
      idleTimer = setTimeout(function () { show("idle"); }, 6000);
    };
    var api = {
      key: function () { return key; },
      say: function (k) {
        if (!LINES[k]) return;
        key = k; box.dataset.key = k;
        say.textContent = LINES[k];
        speak();
        show(POSE[k]);
        if (!calm) { box.classList.remove("hop"); void box.offsetWidth; box.classList.add("hop"); }
        if (k !== "scan") rest(); else clearTimeout(idleTimer);
      }
    };
    window.rlGuide = api;
    bot.addEventListener("click", function () {
      if (box.classList.contains("faded") || box.classList.contains("quiet")) { speak(); return; }
      clearTimeout(fadeTimer); box.classList.add("quiet"); bot.setAttribute("aria-expanded", "false");
    });
    if (!calm) setInterval(function () {
      var on = box.querySelector(".rl-pose.on");
      if (on && on.dataset.pose === "idle") { show("blink"); setTimeout(function () {
        var now = box.querySelector(".rl-pose.on"); if (now && now.dataset.pose === "blink") show("idle"); }, 160); }
    }, 4000);
    var hero = document.querySelector('[data-guide="hero"]');
    if (!("IntersectionObserver" in window)) { box.classList.remove("away"); return; }
    new IntersectionObserver(function (es) {
      es.forEach(function (e) { box.classList.toggle("away", e.isIntersecting); });
    }, { threshold: 0.25 }).observe(hero);
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        var k = e.target.dataset.guide;
        // 回放正在讲的时候（scan / base_* / lora_ok），滚回演示区不打断它
        if (e.isIntersecting && k !== "hero" && k !== key && !(k === "try" && REPLAY[key])) api.say(k);
      });
    }, { rootMargin: "-35% 0px -35% 0px" });
    document.querySelectorAll("[data-guide]").forEach(function (el) { io.observe(el); });
  } catch (e) {}
})();
</script>"""


def guide_js():
    import json
    dump = lambda d: json.dumps(d, ensure_ascii=False).replace("</", "<\\/")  # 原样写出非 ASCII 字，字体子集才看得到
    return GUIDE_JS.replace("__LINES__", dump(LINES)).replace("__POSE__", dump(POSE_FOR))
