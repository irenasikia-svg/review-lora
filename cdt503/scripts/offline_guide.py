"""离线演示页的点阵讲解员 Dot。

像素图写成文字（一个字符一种颜色）。页面上 Dot 画在一张盖住整个视口、点击穿透的画布上，由一颗颗粒子组成：
开头在 hero 的占位框里自我介绍，往下滚时散开飞到各板块旁边讲解；演示回放时由回放脚本调用
window.rlGuide.say(键) 让它反应。sprite_svg 生成的静态 SVG 是脚本没运行时 hero 里的后备图。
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


# 讲话时循环的帧（手臂动作）；张嘴时额外画成描边色的格子（所有姿势的嘴都在第 7–8 行第 7–8 列）
GESTURES = {"wave": ["wave", "idle"], "point": ["point", "idle"], "cheer": ["cheer", "wave"],
            "think": ["think"], "idle": ["idle", "point"]}
MOUTH_OPEN = [(7, 7), (7, 8)]


def sprite_data():
    """画布脚本要的全部数据。"""
    return {"sprites": SPRITES, "palette": PALETTE, "gestures": GESTURES, "mouth": MOUTH_OPEN,
            "lines": LINES, "pose_for": POSE_FOR}


def guide_html():
    """覆盖整个视口的画布（Dot 画在上面）+ 讲话气泡。覆盖层上没有任何可点的东西，点击全部穿透到页面。"""
    return ('<canvas id="rl-dot" aria-hidden="true"></canvas>'
            f'<div id="rl-guide-say" class="rl-guide-say faded" aria-live="polite">{esc(LINES["hero"])}</div>')


GUIDE_CSS = """
#rl-dot { position: fixed; left: 0; top: 0; pointer-events: none; z-index: 2147483000; }
.rl-guide-say { position: fixed; left: 0; top: 0; z-index: 2147483001; pointer-events: none;
  max-width: 270px; background: #fff; color: #1D1D1F; border: 2px solid #1D1D1F; border-radius: 16px;
  padding: 10px 14px; font-size: 14.5px; line-height: 1.5; box-shadow: 4px 4px 0 rgba(29,29,31,.13);
  transition: opacity .3s, visibility .3s; }
/* 说完几秒后气泡让开（faded）；桌面上鼠标移到 Dot 身上会再出现 */
.rl-guide-say.faded { opacity: 0; visibility: hidden; }
html:not(.rl-dot-on) #rl-dot, html:not(.rl-dot-on) .rl-guide-say { display: none; }
/* 脚本在跑时 hero 里静态的 Dot 和那句话交给画布和气泡（避免读屏软件读两遍） */
html.rl-dot-on .od-hello-bot > svg { visibility: hidden; }
html.rl-dot-on .od-hello-say { display: none; }
@media (max-width: 760px) { .rl-guide-say { max-width: min(240px, 64vw); font-size: 13px; padding: 8px 11px; } }
@media (prefers-reduced-motion: reduce) { .rl-guide-say { transition: none; } }
"""

# 画布脚本：Dot 由 16×16 颗粒子组成（每格一颗小圆角方块，之间留缝）。
# - 位置：hero 占位框在视野里时画在框里（大号）；否则桌面按板块在左下 / 右下，手机一直在右下角
# - 换板块：粒子散开、错开时间飞到新位置重新拼好；滚动造成的位移直接跟随（不散）
# - 讲话：气泡显示时循环手臂动作、嘴一张一合、轻微上下浮动；气泡收起后站着，偶尔眨眼
# - 回放：读评论时头顶 "?" 粒子绕圈；LoRA 答对时粒子像彩纸炸开
# - 减少动态效果：不散、不飞、不浮动、不闪烁、不循环动作，直接换位置和姿势
# - 整段包在 try 里；出错时 html 上没有 rl-dot-on，hero 里的静态 Dot 照常显示
GUIDE_JS = r"""<script>
(function () {
  try {
    var D = __DATA__;
    var cv = document.getElementById("rl-dot"), ctx = cv.getContext("2d"), say = document.getElementById("rl-guide-say");
    var slot = document.querySelector(".od-hello-bot");
    var calm = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var REPLAY = { scan: 1, base_bad: 1, base_ok: 1, lora_ok: 1, lora_none: 1 };
    var CONFETTI = ["#3B5BDB", "#F2A93B", "#2E9E6A", "#E0603F", "#7C93F2"];
    var FADE_MS = 5000, TRAVEL_MS = 950, FACE = "#E3E8FA";  // 脸用浅蓝：纯白粒子在暖白底上看不见
    var mode = null;  // hero / left / right：换了就让粒子飞过去
    var W = 0, H = 0, dpr = 1, key = "hero", pose = D.pose_for.hero, frame = pose;
    var talking = false, fadeTimer = null, travelT0 = -1e9, settled = true, sparks = [], last = 0, raf = 0;
    var mouthOpen = false, gestureI = 0, lastGesture = 0, lastMouth = 0, lastBlink = 0, blinkUntil = 0;
    var box = { x: 0, y: 0, size: 0 };
    document.documentElement.classList.add("rl-dot-on");

    // 256 颗粒子，一格一颗；from 是这次飞行的起点，delay / arc 让每颗走不同的时间和弧线
    var P = [];
    for (var r = 0; r < 16; r++) for (var c = 0; c < 16; c++)
      P.push({ r: r, c: c, x: 0, y: 0, fx: 0, fy: 0, delay: Math.random() * 0.35, arc: (Math.random() - 0.5) * 2,
               ph: Math.random() * 6.283 });

    // 窄屏或矮屏（横屏手机）都按手机处理：小号 Dot、一直在右下角（评审 Important 1）
    var phone = function () { return W < 760 || H < 520; };
    var fit16 = function (want, frac) { return Math.min(want, Math.max(64, Math.floor(H * frac / 16) * 16)); };
    var trySec = document.querySelector('[data-guide="try"]');
    function tryActive() {
      if (!trySec) return false;
      var b = trySec.getBoundingClientRect();
      return b.top < H * 0.65 && b.bottom > H * 0.35;
    }
    function resize() {
      dpr = Math.min(2, window.devicePixelRatio || 1);
      W = document.documentElement.clientWidth; H = window.innerHeight;
      cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
      cv.style.width = W + "px"; cv.style.height = H + "px";
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
    function heroBox() {
      // 只有整个 Dot 放得进屏幕时才待在 hero 的框里，否则去角落（评审 Minor 5：框只露一条边时 Dot 会飞到屏幕外）
      if (!slot) return null;
      var b = slot.getBoundingClientRect(), hs = fit16(phone() ? 144 : 208, 0.4);  // 16 的整数倍，粒子落在整像素上才不糊
      var x = b.left + b.width / 2 - hs / 2, y = b.top + b.height / 2 - hs / 2;
      return (y >= 0 && y + hs <= H && x >= 0 && x + hs <= W) ? { x: x, y: y, size: hs } : null;
    }
    function target() {
      var hb = key === "hero" ? heroBox() : null;
      if (hb) return hb;
      var s = fit16(phone() ? 96 : 176, 0.28);
      var left = !phone() && (key === "how" || key === "report");
      return { x: left ? 16 : W - s - (phone() ? 8 : 16), y: H - s - (phone() ? 12 : 20), size: s };
    }
    function cellPos(p, b) { var k = b.size / 16; return { x: b.x + p.c * k, y: b.y + p.r * k }; }

    function startTravel(now) {
      if (calm) return;
      P.forEach(function (p) { p.fx = p.x; p.fy = p.y; });
      travelT0 = now; settled = false;
    }
    function burst() {
      if (calm) return;
      for (var i = 0; i < 30; i++)
        sparks.push({ x: box.x + box.size / 2, y: box.y + box.size * 0.2, vx: (Math.random() - 0.5) * 420,
                      vy: -160 - Math.random() * 320, life: 1, col: CONFETTI[i % CONFETTI.length] });
    }
    function speak() {
      say.classList.remove("faded"); talking = true;
      clearTimeout(fadeTimer);
      fadeTimer = setTimeout(function () { say.classList.add("faded"); talking = false; frame = "idle"; }, FADE_MS);
    }
    var api = {
      say: function (k) {
        if (!D.lines[k]) return;
        // 回放的台词只在演示区说；用户已经滚到别处时不打断（评审 Minor 5）。
        // 点示例时页面会先滚动，板块观察器稍后才报 "try"，所以也看演示区是否正在屏幕中间
        if (REPLAY[k] && !(key === "try" || REPLAY[key] || tryActive())) return;
        key = k; pose = D.pose_for[k]; frame = pose; gestureI = 0;
        say.textContent = D.lines[k];
        speak();
        if (k === "lora_ok" || k === "results") burst();
        draw(performance.now());
        wake();
      },
      state: function () {
        return { key: key, pose: frame, x: box.x, y: box.y, size: box.size, settled: settled };
      }
    };
    window.rlGuide = api;

    function placeBubble() {
      var bw = say.offsetWidth, bh = say.offsetHeight, x, y;
      if (phone()) {
        if (key === "hero") { x = W / 2 - bw / 2; y = box.y + box.size + 6; }
        else { x = box.x + box.size - bw; y = box.y - bh + box.size * 0.12; }
      } else if (box.x > W / 2) { x = box.x - bw - 4; y = box.y + box.size * 0.3 - bh / 2; }
      else { x = box.x + box.size + 4; y = box.y + box.size * 0.3 - bh / 2; }
      x = Math.max(8, Math.min(W - bw - 8, x)); y = Math.max(8, Math.min(H - bh - 8, y));
      say.style.transform = "translate(" + Math.round(x) + "px," + Math.round(y) + "px)";
    }

    function draw(now) {
      var dt = Math.min(0.05, (now - (last || now)) / 1000); last = now;
      var t = now / 1000;
      var tb = target(); box = tb;
      var m = (key === "hero" && heroBox()) ? "hero" : (tb.x > W / 2 ? "right" : "left");
      if (mode !== null && m !== mode) startTravel(now);
      mode = m;
      // 讲话动作：手臂循环、嘴一张一合；不讲话时偶尔眨眼
      if (!calm && talking && now - lastGesture > 650) {
        var g = D.gestures[pose] || [pose]; gestureI = (gestureI + 1) % g.length; frame = g[gestureI]; lastGesture = now;
      }
      if (!calm && talking && now - lastMouth > 170) { mouthOpen = !mouthOpen; lastMouth = now; }
      if (!talking) mouthOpen = false;
      var shown = frame;
      if (!calm && !talking && now - lastBlink > 3800) { blinkUntil = now + 150; lastBlink = now; }
      if (!talking && now < blinkUntil && frame === "idle") shown = "blink";
      var bob = calm ? 0 : Math.round(Math.sin(t * (talking ? 7 : 2)) * tb.size / 16 * (talking ? 0.45 : 0.2));
      var tt = tb; if (bob) tt = { x: tb.x, y: tb.y + bob, size: tb.size };

      var k = tb.size / 16, travel = Math.min(1, (now - travelT0) / TRAVEL_MS), done = true;
      ctx.clearRect(0, 0, W, H);
      // 影子
      ctx.fillStyle = "rgba(29,29,31," + (0.13 * (calm ? 1 : Math.min(1, Math.max(0, travel)))).toFixed(3) + ")";
      ctx.beginPath(); ctx.ellipse(tb.x + tb.size / 2, tb.y + tb.size + k * 0.6, tb.size * 0.28, k * 0.7, 0, 0, 6.283); ctx.fill();
      var rows = D.sprites[shown], mouth = {};
      if (mouthOpen) D.mouth.forEach(function (m) { mouth[m[0] * 16 + m[1]] = 1; });
      for (var i = 0; i < P.length; i++) {
        var p = P[i], ch = mouth[p.r * 16 + p.c] ? "K" : rows[p.r][p.c], col = ch === "W" ? FACE : D.palette[ch];
        var to = cellPos(p, tt);
        if (calm || travel >= 1) { p.x = to.x; p.y = to.y; }
        else {
          var u = Math.max(0, Math.min(1, (travel - p.delay * 0.6) / (1 - p.delay * 0.6))), e = u * u * (3 - 2 * u);
          var dx = to.x - p.fx, dy = to.y - p.fy, len = Math.sqrt(dx * dx + dy * dy) || 1;
          var bend = Math.sin(Math.PI * u) * p.arc * Math.min(160, len * 0.35);
          p.x = p.fx + dx * e - dy / len * bend; p.y = p.fy + dy * e + dx / len * bend;
          if (u < 1) done = false;
        }
        if (!col) continue;  // 像素画换帧是瞬间的，不做淡入淡出（半透明的格子会显得花）
        // LED 一样的轻微闪烁，只给彩色粒子；黑色描边保持实心
        ctx.globalAlpha = (calm || ch === "K") ? 1 : 0.94 + 0.06 * Math.sin(t * 3 + p.ph);
        ctx.fillStyle = col;
        var s = Math.max(2, Math.round(k * 0.78)), o = Math.round((k - s) / 2), px = Math.round(p.x) + o, py = Math.round(p.y) + o;
        ctx.beginPath();
        if (ctx.roundRect) ctx.roundRect(px, py, s, s, Math.max(1, s * 0.25)); else ctx.rect(px, py, s, s);
        ctx.fill();
      }
      ctx.globalAlpha = 1;
      if (travel >= 1 || calm) settled = true; else settled = done;
      // "?" 粒子绕头转（读评论时）
      if (key === "scan") {
        for (var q = 0; q < 3; q++) {
          var ang = (calm ? 0 : t * 2.4) + q * 2.094, cx = tb.x + tb.size / 2 + Math.cos(ang) * tb.size * 0.46,
              cy = tb.y + tb.size * 0.28 + Math.sin(ang) * tb.size * 0.16;
          ctx.fillStyle = "#F2A93B"; ctx.fillRect(cx - k * 0.35, cy - k * 0.35, k * 0.7, k * 0.7);
        }
      }
      // 彩纸
      sparks = sparks.filter(function (s) { return s.life > 0; });
      sparks.forEach(function (s) {
        s.vy += 620 * dt; s.x += s.vx * dt; s.y += s.vy * dt; s.life -= dt * 0.9;
        ctx.globalAlpha = Math.max(0, s.life); ctx.fillStyle = s.col; ctx.fillRect(s.x, s.y, k * 0.6, k * 0.6);
      });
      ctx.globalAlpha = 1;
      placeBubble();
    }
    // 动画调度：讲话、飞行、彩纸、读评论、刚滚动过时每帧画；Dot 站定又不说话时降到约 8 帧/秒（手机省电）；
    // 标签页在后台时全停；减少动态效果时从不启动循环，只在有变化时画
    var sleepTimer = 0, awakeUntil = 0;
    function idleNow(now) { return settled && !talking && !sparks.length && key !== "scan" && now > awakeUntil; }
    function loop(now) {
      raf = 0; draw(now);
      if (document.hidden) return;
      if (idleNow(now)) sleepTimer = setTimeout(function () { sleepTimer = 0; raf = requestAnimationFrame(loop); }, 120);
      else raf = requestAnimationFrame(loop);
    }
    function wake() {
      if (calm || document.hidden) return;
      awakeUntil = performance.now() + 500;
      if (sleepTimer) { clearTimeout(sleepTimer); sleepTimer = 0; }
      if (!raf) raf = requestAnimationFrame(loop);
    }

    resize();
    window.addEventListener("resize", function () { resize(); draw(performance.now()); wake(); });
    window.addEventListener("scroll", function () { if (calm) draw(performance.now()); else wake(); }, { passive: true });
    document.addEventListener("visibilitychange", function () {
      if (document.hidden) { cancelAnimationFrame(raf); raf = 0; clearTimeout(sleepTimer); sleepTimer = 0; }
      else { last = 0; wake(); }
    });
    if (calm) setInterval(function () { draw(performance.now()); }, 500);
    else raf = requestAnimationFrame(loop);
    // 桌面：鼠标移到 Dot 身上时气泡重新出现（覆盖层不接收点击，所以用坐标判断）
    document.addEventListener("mousemove", function (e) {
      if (e.clientX >= box.x && e.clientX <= box.x + box.size && e.clientY >= box.y && e.clientY <= box.y + box.size &&
          say.classList.contains("faded")) speak();
    }, { passive: true });

    // 板块进入视野中间时换台词；页面滚到底时说再见
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        var k2 = e.target.dataset.guide;
        if (e.isIntersecting && k2 !== key && !(k2 === "try" && REPLAY[key])) api.say(k2);
      });
    }, { rootMargin: "-35% 0px -35% 0px" });
    document.querySelectorAll("[data-guide]").forEach(function (el) { io.observe(el); });
    window.addEventListener("scroll", function () {
      var de = document.documentElement;
      if (window.innerHeight + window.scrollY >= de.scrollHeight - 4 && key !== "bye") api.say("bye");
    }, { passive: true });
    api.say("hero");
  } catch (e) { document.documentElement.classList.remove("rl-dot-on"); }
})();
</script>"""


def guide_js():
    import json
    import re
    # 去掉脚本里的注释再写进页面（中文注释会被算进字体子集，也白占体积）
    js = re.sub(r"(?m)^\s*//[^\n]*\n|(?<=[;{}),])\s*//[^\n]*", "", GUIDE_JS)
    dump = json.dumps(sprite_data(), ensure_ascii=False).replace("</", "<\\/")  # 原样写出非 ASCII 字，字体子集才看得到
    return js.replace("__DATA__", dump)
