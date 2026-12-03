"""离线演示页的讲解员 Dot：一个 3D 半调半身卡通人。

整个人是一个 3D 模型（头、卷发、身体、手臂由球体和胶囊平滑相连），在 WebGL 里用距离场光线步进渲染，
同一盏光照亮，再整体转成墨色半调点（越暗点越大），画在一张盖住整个视口、点击穿透的画布上。
开头在 hero 的占位框里挥手自我介绍；往下滚时点先消散、再在左下 / 右下长出来，指着正在讲的板块；
演示回放时由回放脚本调用 window.rlGuide.say(键) 让它反应。没有 WebGL 时只显示 hero 里的自我介绍文字。
"""
import json
import re

from demo_render import esc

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
            "base_bad": "point", "base_ok": "talk", "lora_ok": "cheer", "lora_none": "point", "report": "point",
            "bye": "wave"}

# 姿势：左右手臂的肩、肘、手（x 向右，y 向上，z 朝向观众；人物宽约 1，头顶约 y = 0.95）。
# "point" 用左手指向左边；页面上人在左边时整幅画左右镜像，手就指向右边的内容
_DOWN_L = [[-.36, 0, 0], [-.5, -.3, .03], [-.5, -.66, .06]]
_DOWN_R = [[.36, 0, 0], [.5, -.3, .03], [.5, -.66, .06]]
POSES = {
    "rest":  {"L": _DOWN_L, "R": _DOWN_R, "tilt": 0.0, "mouth": 0.0},
    "talk":  {"L": _DOWN_L, "R": _DOWN_R, "tilt": 0.04, "mouth": 0.0},
    "wave":  {"L": _DOWN_L, "R": [[.36, .02, 0], [.6, .2, .06], [.6, .58, .1]], "tilt": -0.08, "mouth": 0.0},
    "point": {"L": [[-.36, .02, 0], [-.62, .06, .14], [-.88, .16, .2]], "R": _DOWN_R, "tilt": 0.06, "mouth": 0.0},
    "think": {"L": _DOWN_L, "R": [[.36, 0, 0], [.3, -.26, .26], [.1, .24, .32]], "tilt": 0.12, "mouth": 0.0},
    "cheer": {"L": [[-.36, .02, 0], [-.6, .24, .05], [-.58, .62, .08]],
              "R": [[.36, .02, 0], [.6, .24, .05], [.58, .62, .08]], "tilt": 0.0, "mouth": 1.0},
}

# 片元着色器：距离场画 3D 人，输出每个点的亮度（没打到人时 alpha = 0）。五官画在头的正面，不画轮廓线
FRAG = """
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
uniform vec2 uRes, uMin, uMax;
uniform vec3 uLS, uLE, uLH, uRS, uRE, uRH, uLF;
uniform float uTilt, uMouth, uBlink;
float smin(float a, float b, float k){ float h = clamp(.5 + .5 * (b - a) / k, 0., 1.); return mix(b, a, h) - k * h * (1. - h); }
float sph(vec3 p, vec3 c, float r){ return length(p - c) - r; }
float cap(vec3 p, vec3 a, vec3 b, float r){ vec3 pa = p - a, ba = b - a; float h = clamp(dot(pa, ba) / dot(ba, ba), 0., 1.); return length(pa - ba * h) - r; }
float ell(vec3 p, vec3 c, vec3 r){ vec3 q = (p - c) / r; float k0 = length(q), k1 = length(q / r); return k0 * (k0 - 1.) / k1; }
vec3 hs(vec3 p){ vec3 q = p - vec3(0., .16, 0.); float c = cos(uTilt), s = sin(uTilt); q.xy = mat2(c, -s, s, c) * q.xy; return q + vec3(0., .22, 0.); }
float hair(vec3 h){
  float d = ell(h, vec3(0., .66, -.04), vec3(.31, .22, .29));
  d = smin(d, sph(h, vec3(-.17, .73, .19), .1), .05);  d = smin(d, sph(h, vec3(0., .77, .21), .1), .05);
  d = smin(d, sph(h, vec3(.17, .73, .19), .1), .05);   d = smin(d, sph(h, vec3(-.09, .78, .17), .09), .05);
  d = smin(d, sph(h, vec3(.09, .78, .17), .09), .05);  d = smin(d, sph(h, vec3(-.27, .66, .03), .1), .05);
  d = smin(d, sph(h, vec3(.27, .66, .03), .1), .05);   d = smin(d, sph(h, vec3(-.14, .86, .02), .11), .05);
  d = smin(d, sph(h, vec3(.14, .86, .02), .11), .05);  d = smin(d, sph(h, vec3(0., .89, -.02), .11), .05);
  return d;
}
vec2 map(vec3 p){
  vec3 h = hs(p);
  float head = ell(h, vec3(0., .55, 0.), vec3(.30, .285, .28));
  head = smin(head, min(sph(h, vec3(-.29, .52, 0.), .06), sph(h, vec3(.29, .52, 0.), .06)), .04);
  head = smin(head, cap(p, vec3(0., .1, 0.), vec3(0., .3, 0.), .1), .06);
  float hr = hair(h);
  float body = ell(p, vec3(0., -.34, -.02), vec3(.48, .5, .29));
  body = smin(body, cap(p, vec3(-.3, 0., 0.), vec3(.3, 0., 0.), .13), .14);
  body = smin(body, cap(p, uLS, uLE, .078), .07); body = smin(body, cap(p, uLE, uLH, .072), .03);
  body = smin(body, cap(p, uRS, uRE, .078), .07); body = smin(body, cap(p, uRE, uRH, .072), .03);
  body = smin(body, length(vec2(length(p.xz - vec2(0., .02)) - .14, p.y - .1)) - .045, .03);
  float hand = min(sph(p, uLH, .074), sph(p, uRH, .074));
  if (length(uLF) > 0.) hand = smin(hand, cap(p, uLH, uLH + uLF, .028), .02);
  vec2 r = vec2(body, 3.);
  if (head < r.x) r = vec2(head, 1.);
  if (hand < r.x) r = vec2(hand, 1.);
  if (hr < r.x) r = vec2(hr, 2.);
  return r;
}
vec3 nrm(vec3 p){ vec2 e = vec2(.002, 0.); return normalize(vec3(map(p + e.xyy).x - map(p - e.xyy).x, map(p + e.yxy).x - map(p - e.yxy).x, map(p + e.yyx).x - map(p - e.yyx).x)); }
float ao(vec3 p, vec3 n){ float o = 0., w = 1.; for (int i = 1; i <= 4; i++){ float t = .04 * float(i); o += w * (t - map(p + n * t).x); w *= .6; } return clamp(1. - 2.2 * o, 0., 1.); }
void main(){
  vec2 uv = gl_FragCoord.xy / uRes;
  vec3 ro = vec3(mix(uMin, uMax, uv), 2.), rd = vec3(0., 0., -1.);
  float t = 0.; vec2 m = vec2(1e9, 0.);
  for (int i = 0; i < 90; i++){ m = map(ro + rd * t); if (m.x < .001 || t > 4.) break; t += m.x; }
  if (m.x > .002){ gl_FragColor = vec4(0.); return; }
  vec3 p = ro + rd * t, n = nrm(p), L = normalize(vec3(-.45, .62, .64));
  float alb = m.y == 1. ? .98 : (m.y == 2. ? .3 : .74);
  if (m.y == 1.) {
    vec3 h = hs(p);
    if (h.z > .12 && h.y > .3) {
      for (int k = 0; k < 2; k++){
        vec2 c = vec2(k == 0 ? -.105 : .105, .56);
        if (length((h.xy - c) / vec2(.043, .056 * (1. - .85 * uBlink))) < 1.) alb = .16;
        if (uBlink < .5 && length(h.xy - c - vec2(-.016, .024)) < .0085) alb = 1.;
        if (length((h.xy - vec2(k == 0 ? -.185 : .185, .465)) / vec2(.05, .032)) < 1.) alb *= .9;
      }
      vec2 mq = h.xy - vec2(0., .445);
      if (uMouth > .1) { if (length(mq / vec2(.05, .036 * uMouth)) < 1. && mq.y < .012) alb = .32; }
      else { float r = length(h.xy - vec2(0., .49)); if (r > .052 && r < .064 && h.y < .465) alb = .5; }
    }
  }
  float dif = clamp(dot(n, L), 0., 1.), amb = .62 + .12 * n.y;
  float rim = pow(1. - clamp(n.z, 0., 1.), 2.2);
  float tone = alb * (.48 * dif + amb) * ao(p, n) * (1. - .42 * rim);
  gl_FragColor = vec4(vec3(clamp(tone, 0., 1.)), 1.);
}
"""


def guide_data():
    """写进页面给脚本用的数据。"""
    return {"poses": POSES, "lines": LINES, "pose_for": POSE_FOR, "frag": FRAG}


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
.rl-guide-say.faded { opacity: 0; visibility: hidden; }
html:not(.rl-dot-on) #rl-dot, html:not(.rl-dot-on) .rl-guide-say, html:not(.rl-dot-on) .od-hello-bot { display: none; }
html.rl-dot-on .od-hello-say { display: none; }
@media (max-width: 760px) { .rl-guide-say { max-width: min(240px, 64vw); font-size: 13px; padding: 8px 11px; } }
@media (prefers-reduced-motion: reduce) { .rl-guide-say { transition: none; } }
"""
# CSS 说明（不写进页面，免得注释里的中文被算进字体子集）：
# - faded：说完 5 秒后气泡让开；桌面上鼠标移到 Dot 身上会再出现
# - 没有 rl-dot-on（没有 WebGL 或脚本出错）：画布、气泡、hero 空框都藏起来，只留 hero 里的自我介绍文字
# - 有 rl-dot-on：hero 里那句自我介绍交给气泡说（避免读屏软件读两遍）

# 渲染和调度脚本（写进页面前会去掉注释）：
# - 每帧：关节向目标姿势平滑过渡，加上讲话动作（张嘴、点头、手晃、挥手、眨眼），WebGL 在一张小画布上
#   渲染（一个点一格），读回亮度，在全屏画布上画墨色圆点；人在左边时左右镜像
# - 位置：hero 的占位框能整个放下人物框时在框里；否则桌面按板块左下 / 右下（讲哪张卡片就站在另一边指着它），
#   手机和矮屏一直在右下；讲话时整个半身露出来，不讲话时往下沉，只露头和肩膀，少挡内容
# - 换位置：点按各自的随机阈值先消散、再在新位置长出来
# - 讲话、换位置、彩点、读评论、刚滚动时每帧画；站定又不说话时约 8 帧/秒；标签页在后台时全停
# - 减少动态效果：不过渡、不消散、不做讲话动作，只在有变化时画
# - 没有 WebGL、没有高精度浮点、编译失败、上下文丢失、前几帧太慢（软件渲染）或任何报错：off() 去掉 rl-dot-on，
#   回到 hero 里的文字；off() 之后所有事件（滚动、缩放、鼠标、计时器、板块观察器）都不再唤醒任何东西
GUIDE_JS = r"""<script>
(function () {
  var root = document.documentElement, raf = 0, sleepTimer = 0, calmTimer = 0, fadeTimer = 0, io = null, dead = false;
  function off() {
    dead = true;
    root.classList.remove("rl-dot-on");
    cancelAnimationFrame(raf); raf = 0; clearTimeout(sleepTimer); clearInterval(calmTimer); clearTimeout(fadeTimer);
    if (io) io.disconnect();
    window.rlGuide = { say: function () {}, state: function () { return { key: "off", settled: true, x: 0, y: 0, w: 0, h: 0, size: 0 }; } };
  }
  try {
    var D = __DATA__;
    var cv = document.getElementById("rl-dot"), ctx = cv.getContext("2d"), say = document.getElementById("rl-guide-say");
    var slot = document.querySelector(".od-hello-bot");
    var glc = document.createElement("canvas");
    var opts = { antialias: false, premultipliedAlpha: false, failIfMajorPerformanceCaveat: true };
    var gl = glc.getContext("webgl", opts) || glc.getContext("experimental-webgl", opts);
    if (!gl || !ctx) throw new Error("no webgl");
    var hp = gl.getShaderPrecisionFormat && gl.getShaderPrecisionFormat(gl.FRAGMENT_SHADER, gl.HIGH_FLOAT);
    if (!hp || hp.precision === 0) throw new Error("no highp");
    function sh(type, src) {
      var s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error("shader"); return s;
    }
    var prog = gl.createProgram();
    gl.attachShader(prog, sh(gl.VERTEX_SHADER, "attribute vec2 a; void main(){ gl_Position = vec4(a, 0., 1.); }"));
    gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, D.frag));
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error("link");
    gl.useProgram(prog);
    var vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    var al = gl.getAttribLocation(prog, "a"); gl.enableVertexAttribArray(al); gl.vertexAttribPointer(al, 2, gl.FLOAT, false, 0, 0);
    var U = {};
    ["uRes", "uMin", "uMax", "uLS", "uLE", "uLH", "uRS", "uRE", "uRH", "uLF", "uTilt", "uMouth", "uBlink"].forEach(function (n) { U[n] = gl.getUniformLocation(prog, n); });
    glc.addEventListener("webglcontextlost", function (e) { e.preventDefault(); off(); });
    root.classList.add("rl-dot-on");

    var X0 = -1.12, X1 = 1.12, Y0 = -0.66, Y1 = 1.02, ASPECT = (X1 - X0) / (Y1 - Y0);
    var calm = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var REPLAY = { scan: 1, base_bad: 1, base_ok: 1, lora_ok: 1, lora_none: 1 };
    var FADE_MS = 5000, OUT_MS = 260, IN_MS = 360;
    var W = 0, H = 0, dpr = 1, cols = 0, rows = 0, px = null, hashes = null;
    var key = "hero", poseName = D.pose_for.hero, talking = false, last = 0, samples = [];
    var box = null, mode = null, mirror = false, trans = null, settled = true, sparks = [], awakeUntil = 0;
    var blinkUntil = 0, nextBlink = 2500, sink = 0;
    var cur = JSON.parse(JSON.stringify(D.poses[poseName]));

    var compact = function () { return W < 760 || H < 520; };
    var trySec = document.querySelector('[data-guide="try"]');
    function tryActive() {
      if (!trySec) return false;
      var b = trySec.getBoundingClientRect();
      return b.top < H * 0.65 && b.bottom > H * 0.35;
    }
    function resize() {
      dpr = Math.min(2, window.devicePixelRatio || 1);
      W = root.clientWidth; H = window.innerHeight;
      cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
      cv.style.width = W + "px"; cv.style.height = H + "px";
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
    function figH() { return compact() ? Math.min(150, Math.floor(H * 0.36)) : Math.min(300, Math.floor(H * 0.42)); }
    function heroBox() {
      if (!slot) return null;
      var b = slot.getBoundingClientRect(), h = figH() * (compact() ? 1.15 : 1), w = h * ASPECT;
      var x = b.left + b.width / 2 - w / 2, y = b.top + b.height / 2 - h / 2;
      return (y >= 0 && y + h <= H && x >= 0 && x + w <= W) ? { x: x, y: y, w: w, h: h } : null;
    }
    function target() {
      var hb = key === "hero" ? heroBox() : null;
      if (hb) return { box: hb, mode: "hero" };
      var h = figH(), w = h * ASPECT, pad = compact() ? 4 : 12;
      var left = !compact() && (key === "how" || key === "report" || key === "lora_ok" || key === "lora_none");
      return { box: { x: left ? pad : W - w - pad, y: H - h, w: w, h: h }, mode: left ? "left" : "right" };
    }

    function speak() {
      if (dead) return;
      say.classList.remove("faded"); talking = true;
      clearTimeout(fadeTimer);
      fadeTimer = setTimeout(function () { if (dead) return; say.classList.add("faded"); talking = false; poseName = "rest"; wake(); }, FADE_MS);
    }
    function safeFrame(now) { if (dead) return false; try { return frame(now); } catch (e) { off(); return false; } }
    var api = {
      say: function (k) {
        if (dead || !D.lines[k]) return;
        if (REPLAY[k] && !(key === "try" || REPLAY[key] || tryActive())) return;
        key = k; poseName = D.pose_for[k];
        say.textContent = D.lines[k];
        speak();
        if (k === "lora_ok" || k === "results") sparks.push({ t0: performance.now() });
        safeFrame(performance.now()); wake();
      },
      state: function () {
        var b = box || { x: 0, y: 0, w: 0, h: 0 };
        return { key: key, pose: poseName, x: b.x, y: b.y, w: b.w, h: b.h, size: b.h, settled: settled, mirror: mirror };
      }
    };
    window.rlGuide = api;

    function ease(a, b, k) { return a + (b - a) * k; }
    function stepPose(dt) {
      var tgt = D.poses[poseName], k = calm ? 1 : 1 - Math.exp(-dt * 9), done = true;
      ["L", "R"].forEach(function (s) {
        for (var j = 0; j < 3; j++) for (var c = 0; c < 3; c++) {
          cur[s][j][c] = ease(cur[s][j][c], tgt[s][j][c], k);
          if (Math.abs(cur[s][j][c] - tgt[s][j][c]) > 0.004) done = false;
        }
      });
      cur.tilt = ease(cur.tilt, tgt.tilt, k); cur.mouth = ease(cur.mouth, tgt.mouth, k);
      return done;
    }
    function uniforms(t, now) {
      var L = cur.L.map(function (v) { return v.slice(); }), R = cur.R.map(function (v) { return v.slice(); });
      var tilt = cur.tilt, mouth = cur.mouth;
      if (!calm) {
        if (talking) {
          mouth = Math.max(mouth, 0.3 + 0.45 * Math.abs(Math.sin(t * 9)));
          tilt += 0.05 * Math.sin(t * 2.3);
          if (poseName === "wave") { R[2][0] += 0.08 * Math.sin(t * 9); R[1][0] += 0.03 * Math.sin(t * 9); }
          if (poseName === "point") { L[2][1] += 0.03 * Math.sin(t * 4); L[1][1] += 0.015 * Math.sin(t * 4); }
        } else { tilt += 0.015 * Math.sin(t * 1.3); }
      }
      if (!calm && now > nextBlink) { blinkUntil = now + 140; nextBlink = now + 2600 + Math.random() * 2400; }
      gl.uniform3fv(U.uLS, L[0]); gl.uniform3fv(U.uLE, L[1]); gl.uniform3fv(U.uLH, L[2]);
      gl.uniform3fv(U.uRS, R[0]); gl.uniform3fv(U.uRE, R[1]); gl.uniform3fv(U.uRH, R[2]);
      gl.uniform3fv(U.uLF, poseName === "point" ? [-0.13, 0.02, 0.01] : [0, 0, 0]);
      gl.uniform1f(U.uTilt, tilt); gl.uniform1f(U.uMouth, mouth); gl.uniform1f(U.uBlink, now < blinkUntil ? 1 : 0);
    }
    function renderTones(b) {
      var t0 = performance.now(), cell = compact() ? 3.2 : 4, c = Math.max(24, Math.round(b.w / cell)), r = Math.max(18, Math.round(b.h / cell));
      if (c !== cols || r !== rows) {
        cols = c; rows = r; glc.width = c; glc.height = r; px = new Uint8Array(c * r * 4);
        hashes = new Float32Array(c * r);
        for (var i = 0; i < hashes.length; i++) { var s = Math.sin(i * 12.9898) * 43758.5453; hashes[i] = s - Math.floor(s); }
      }
      gl.viewport(0, 0, cols, rows);
      gl.uniform2f(U.uRes, cols, rows); gl.uniform2f(U.uMin, X0, Y0); gl.uniform2f(U.uMax, X1, Y1);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      gl.readPixels(0, 0, cols, rows, gl.RGBA, gl.UNSIGNED_BYTE, px);
      if (samples.length < 7) {
        samples.push(performance.now() - t0);
        if (samples.length === 7) {
          var m = samples.slice(1).sort(function (a, b) { return a - b; })[3];
          if (m > 16) throw new Error("slow");
        }
      }
    }
    function drawDots(b, flip, presence, lift) {
      var cw = b.w / cols, ch = b.h / rows, path = new Path2D();
      for (var y = 0; y < rows; y++) {
        var fade = Math.min(1, (rows - y) / (rows * 0.3));
        for (var x = 0; x < cols; x++) {
          var i = ((rows - 1 - y) * cols + x) * 4;
          if (px[i + 3] < 128) continue;
          var dark = Math.pow(Math.min(1, (1 - px[i] / 255) * 1.12), 1.5) * fade;
          if (presence < 1) dark *= Math.max(0, Math.min(1, (presence - 0.7 * hashes[y * cols + x]) / 0.3));
          if (dark < 0.04) continue;
          var rad = Math.min(cw, ch) * 0.5 * Math.sqrt(dark) * 1.08;
          var cx = b.x + ((flip ? cols - 1 - x : x) + 0.5) * cw, cy = b.y + lift + (y + 0.5) * ch;
          path.moveTo(cx + rad, cy); path.arc(cx, cy, rad, 0, 6.2832);
        }
      }
      ctx.fill(path);
    }
    function placeBubble() {
      if (!box) return;
      var bw = say.offsetWidth, bh = say.offsetHeight, x, y;
      if (compact() && mode !== "hero") { x = box.x + box.w * 0.62 - bw; y = box.y - bh + box.h * 0.06; }
      else if (mode === "hero") {
        if (box.x + box.w + 4 + bw <= W - 8) { x = box.x + box.w + 4; y = box.y + box.h * 0.04; }
        else if (box.x - 4 - bw >= 8) { x = box.x - 4 - bw; y = box.y + box.h * 0.04; }
        else { x = box.x + box.w / 2 - bw / 2; y = box.y + box.h + 6; }
      }
      else if (mode === "right") { x = box.x + box.w * 0.33 - bw; y = box.y + box.h * 0.02; }
      else { x = box.x + box.w * 0.67; y = box.y + box.h * 0.02; }
      x = Math.max(8, Math.min(W - bw - 8, x)); y = Math.max(8, Math.min(H - bh - 8, y));
      say.style.transform = "translate(" + Math.round(x) + "px," + Math.round(y) + "px)";
    }

    function frame(now) {
      var dt = Math.min(0.05, (now - (last || now)) / 1000); last = now;
      var t = now / 1000, tg = target();
      if (mode !== null && tg.mode !== mode && !calm) trans = { from: box, flip: mirror, t0: now };
      mode = tg.mode; mirror = mode === "left";
      var want = (mode === "hero" || talking) ? 0 : tg.box.h * (compact() ? 0.45 : 0.5);
      sink = calm ? want : sink + (want - sink) * (1 - Math.exp(-dt * 6));
      if (Math.abs(sink - want) < 0.5) sink = want;
      box = { x: tg.box.x, y: tg.box.y + sink, w: tg.box.w, h: tg.box.h };
      var posed = stepPose(dt) && sink === want;
      uniforms(t, now);
      ctx.clearRect(0, 0, W, H);
      ctx.fillStyle = "#1D1D1F";
      var lift = calm ? 0 : Math.round(Math.sin(t * (talking ? 3 : 1.6)) * (talking ? 2 : 1));
      if (trans && now - trans.t0 < OUT_MS + IN_MS) {
        var e = now - trans.t0;
        renderTones(e < OUT_MS ? trans.from : box);
        if (e < OUT_MS) drawDots(trans.from, trans.flip, 1 - e / OUT_MS, 0);
        else drawDots(box, mirror, (e - OUT_MS) / IN_MS, lift);
        settled = false;
      } else {
        trans = null;
        renderTones(box); drawDots(box, mirror, 1, lift);
        settled = posed || calm;
      }
      sparks = sparks.filter(function (s) { return now - s.t0 < 1100; });
      if (!calm) sparks.forEach(function (s) {
        var a = (now - s.t0) / 1100;
        for (var i = 0; i < 18; i++) {
          var ang = i * 0.349 + 0.2, sp = box.h * (0.25 + (i % 3) * 0.1) * a;
          var sx = box.x + box.w / 2 + Math.cos(ang) * sp, sy = box.y + box.h * 0.12 - Math.sin(ang) * sp * 0.8 + box.h * 0.5 * a * a;
          ctx.globalAlpha = 1 - a * a; ctx.beginPath(); ctx.arc(sx, sy, box.h * 0.006 * (1 + (i % 2)), 0, 6.2832); ctx.fill();
        }
        ctx.globalAlpha = 1;
      });
      placeBubble();
      return posed;
    }
    function idleNow(now, posed) { return posed && settled && !talking && !sparks.length && key !== "scan" && now > awakeUntil; }
    function loop(now) {
      raf = 0;
      var posed = safeFrame(now);
      if (dead || document.hidden) return;
      if (idleNow(now, posed)) sleepTimer = setTimeout(function () { sleepTimer = 0; raf = requestAnimationFrame(loop); }, 120);
      else raf = requestAnimationFrame(loop);
    }
    function wake() {
      if (dead || calm || document.hidden) return;
      awakeUntil = performance.now() + 500;
      if (sleepTimer) { clearTimeout(sleepTimer); sleepTimer = 0; }
      if (!raf) raf = requestAnimationFrame(loop);
    }

    resize();
    window.addEventListener("resize", function () { if (dead) return; resize(); safeFrame(performance.now()); wake(); });
    window.addEventListener("scroll", function () { if (calm) safeFrame(performance.now()); else wake(); }, { passive: true });
    document.addEventListener("visibilitychange", function () {
      if (dead) return;
      if (document.hidden) { cancelAnimationFrame(raf); raf = 0; clearTimeout(sleepTimer); sleepTimer = 0; }
      else { last = 0; wake(); }
    });
    document.addEventListener("mousemove", function (e) {
      if (dead || !box) return;
      var inX = e.clientX >= box.x + box.w * 0.28 && e.clientX <= box.x + box.w * 0.72, inY = e.clientY >= box.y && e.clientY <= H;
      if (inX && inY && say.classList.contains("faded")) speak();
    }, { passive: true });
    io = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        var k2 = e.target.dataset.guide;
        if (e.isIntersecting && k2 !== key && !(k2 === "try" && REPLAY[key])) api.say(k2);
      });
    }, { rootMargin: "-35% 0px -35% 0px" });
    document.querySelectorAll("[data-guide]").forEach(function (el) { io.observe(el); });
    window.addEventListener("scroll", function () {
      if (!dead && window.innerHeight + window.scrollY >= root.scrollHeight - 4 && key !== "bye") api.say("bye");
    }, { passive: true });
    api.say("hero");
    if (calm) calmTimer = setInterval(function () { safeFrame(performance.now()); }, 500);
  } catch (e) { off(); }
})();
</script>"""


def guide_js():
    # 去掉脚本里的注释再写进页面（中文注释会被算进字体子集，也白占体积）；数据在去注释之后再放进去
    js = re.sub(r"(?m)^\s*//[^\n]*\n|(?<=[;{}),])\s*//[^\n]*", "", GUIDE_JS)
    dump = json.dumps(guide_data(), ensure_ascii=False).replace("</", "<\\/")
    return js.replace("__DATA__", dump)
