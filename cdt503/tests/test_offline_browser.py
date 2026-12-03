"""离线演示页在真实浏览器里：讲解员跟着滚动和回放说话、最后一次点击说了算、减少动态效果时照常说话、
手机宽度不横向滚动也不挡按钮、整个过程没有脚本错误。

需要本机装了 Google Chrome。运行：
  uv run --with pytest --with playwright --with fonttools --with brotli pytest cdt503/tests/test_offline_browser.py -q
"""
import os
import sys

import pytest

pw = pytest.importorskip("playwright.sync_api")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for sub in ("cdt503", "scripts", "cdt503/scripts"):
    sys.path.insert(0, os.path.join(ROOT, sub))

from build_offline_demo import build_data, build_page  # noqa: E402
from offline_guide import LINES  # noqa: E402


@pytest.fixture(scope="module")
def page_url(tmp_path_factory):
    path = tmp_path_factory.mktemp("od") / "index.html"
    path.write_text(build_page(build_data()), encoding="utf-8")
    return path.as_uri()


@pytest.fixture(scope="module")
def browser():
    with pw.sync_playwright() as p:
        try:
            b = p.chromium.launch(channel="chrome")
        except Exception as e:  # noqa: BLE001
            pytest.skip(f"没有 Chrome：{e}")
        yield b
        b.close()


def _open(browser, url, errors, **ctx):
    page = browser.new_context(**ctx).new_page()
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    return page


def _say(page):
    return page.locator("#rl-guide-say").inner_text()


def _wait_say(page, key, timeout=8000):
    page.wait_for_function("t => document.getElementById('rl-guide-say').textContent === t", arg=LINES[key],
                           timeout=timeout)


def test_guide_follows_scroll(browser, page_url):
    errors = []
    page = _open(browser, page_url, errors, viewport={"width": 1280, "height": 800})
    page.locator("#od-report").scroll_into_view_if_needed()
    _wait_say(page, "report")
    assert page.evaluate("rlGuide.state().key") == "report"
    assert not errors, errors


def test_guide_reacts_to_replay(browser, page_url):
    errors = []
    page = _open(browser, page_url, errors, viewport={"width": 1280, "height": 800})
    page.locator('[data-example="0"]').click()
    _wait_say(page, "scan", 2000)
    _wait_say(page, "base_bad")
    _wait_say(page, "lora_ok")
    assert not errors, errors


def test_last_click_wins(browser, page_url):
    errors = []
    page = _open(browser, page_url, errors, viewport={"width": 1280, "height": 800})
    page.locator('[data-example="0"]').click()
    page.wait_for_timeout(100)
    page.locator('[data-example="4"]').click()
    page.wait_for_function("""() => {
        const d = JSON.parse(document.getElementById('rl-data').textContent);
        const t = document.createElement('div'); t.innerHTML = d.examples[4].lora_html;  // 浏览器会重新排版 HTML，按它的版本比
        return document.getElementById('od-right').innerHTML === t.innerHTML; }""", timeout=8000)
    page.wait_for_timeout(300)
    assert _say(page) == LINES["lora_ok"]
    assert not errors, errors


def test_reduced_motion_still_talks(browser, page_url):
    errors = []
    page = _open(browser, page_url, errors, viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
    page.locator("#od-report").scroll_into_view_if_needed()
    _wait_say(page, "report")
    assert not errors, errors


def test_phone_no_horizontal_scroll(browser, page_url):
    errors = []
    page = _open(browser, page_url, errors, viewport={"width": 375, "height": 812}, is_mobile=True)
    assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    page.evaluate("document.querySelector('.od-pills').scrollIntoView({block: 'center'})")
    page.wait_for_timeout(600)
    st = page.evaluate("rlGuide.state()")
    g = {"x": st["x"], "y": st["y"], "width": st["w"], "height": st["h"]}
    for b in page.locator(".od-pills button").all():
        r = b.bounding_box()
        overlap = not (r["x"] + r["width"] <= g["x"] or g["x"] + g["width"] <= r["x"] or
                       r["y"] + r["height"] <= g["y"] or g["y"] + g["height"] <= r["y"])
        assert not overlap, b.inner_text()
    assert not errors, errors


def test_bubble_steps_aside_then_comes_back(browser, page_url):
    """气泡说完几秒后自动让开（不挡内容），点 Dot 又出现。"""
    errors = []
    page = _open(browser, page_url, errors, viewport={"width": 375, "height": 812}, is_mobile=True)
    page.locator("#od-report").scroll_into_view_if_needed()
    _wait_say(page, "report")
    page.wait_for_function("getComputedStyle(document.getElementById('rl-guide-say')).visibility === 'hidden'",
                           timeout=9000)
    page.locator("#try").scroll_into_view_if_needed()  # 下一句台词时气泡重新出现
    page.wait_for_function("getComputedStyle(document.getElementById('rl-guide-say')).visibility === 'visible'",
                           timeout=4000)
    assert not errors, errors


def test_no_aspect_review_gets_honest_line(browser, page_url):
    """LoRA 没找到方面时，Dot 不能说"每个观点都高亮了"。"""
    errors = []
    page = _open(browser, page_url, errors, viewport={"width": 1280, "height": 800})
    page.locator('[data-example="5"]').click()
    _wait_say(page, "lora_none")
    assert not errors, errors


def test_faded_bubble_does_not_block_taps(browser, page_url):
    """示例按钮在屏幕底部、气泡已经让开时，点按钮要点到按钮本身，不能被讲解员的透明区域吃掉。"""
    errors = []
    page = _open(browser, page_url, errors, viewport={"width": 375, "height": 812}, is_mobile=True)
    page.evaluate("document.querySelector('.od-pills').scrollIntoView({block: 'end'})")
    page.wait_for_timeout(6500)  # 等气泡让开
    for b in page.locator(".od-pills").first.locator("button").all():  # 演示区的示例按钮（报告按钮这时在屏幕外）
        r = b.bounding_box()
        hit = page.evaluate("([x, y]) => { const e = document.elementFromPoint(x, y); return e && e.closest('.od-pills') !== null; }",
                            [r["x"] + r["width"] / 2, r["y"] + r["height"] / 2])
        assert hit, b.inner_text()
    assert not errors, errors


def _vw(page):
    return page.evaluate("document.documentElement.clientWidth")


def test_canvas_is_top_layer_and_click_through(browser, page_url):
    errors = []
    page = _open(browser, page_url, errors, viewport={"width": 1280, "height": 800})
    info = page.evaluate("""() => { const c = document.getElementById('rl-dot'), s = getComputedStyle(c);
        return [s.position, s.pointerEvents, +s.zIndex, c.getBoundingClientRect().width, c.getBoundingClientRect().height]; }""")
    assert info[0] == "fixed" and info[1] == "none" and info[2] >= 2147483000
    assert info[3] == _vw(page) and info[4] == 800
    page.locator('[data-example="0"]').click()
    page.wait_for_function("document.querySelector('#od-right .rl-done') !== null", timeout=8000)
    assert not errors, errors


def test_dot_lives_in_hero_then_moves(browser, page_url):
    errors = []
    page = _open(browser, page_url, errors, viewport={"width": 1280, "height": 800})
    page.wait_for_timeout(300)
    st = page.evaluate("rlGuide.state()")
    box = page.locator(".od-hello-bot").bounding_box()
    cx, cy = st["x"] + st["w"] / 2, st["y"] + st["h"] / 2
    assert box["x"] <= cx <= box["x"] + box["width"] and box["y"] <= cy <= box["y"] + box["height"]
    assert st["h"] >= 190
    page.locator("#how").scroll_into_view_if_needed()
    page.wait_for_function("rlGuide.state().key === 'how'", timeout=4000)
    st = page.evaluate("rlGuide.state()")
    assert st["x"] < _vw(page) / 2 and st["h"] >= 150
    page.locator("#try").scroll_into_view_if_needed()
    page.wait_for_function("rlGuide.state().key === 'try'", timeout=4000)
    assert page.evaluate("rlGuide.state().x") > _vw(page) / 2
    assert not errors, errors


def test_dot_settles_instantly_with_reduced_motion(browser, page_url):
    errors = []
    page = _open(browser, page_url, errors, viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
    page.locator("#od-report").scroll_into_view_if_needed()
    _wait_say(page, "report")
    page.wait_for_timeout(200)
    assert page.evaluate("rlGuide.state().settled")
    assert not errors, errors


def test_dot_back_in_view_after_resize(browser, page_url):
    errors = []
    page = _open(browser, page_url, errors, viewport={"width": 1280, "height": 800})
    page.locator("#try").scroll_into_view_if_needed()
    page.wait_for_function("rlGuide.state().key === 'try'", timeout=4000)
    page.set_viewport_size({"width": 700, "height": 700})
    page.wait_for_timeout(1500)
    st = page.evaluate("rlGuide.state()")
    assert st["x"] >= 0 and st["y"] >= 0 and st["x"] + st["w"] <= _vw(page) and st["y"] + st["h"] * 0.5 <= 700  # 头和肩膀在屏幕里
    assert not errors, errors


def test_hover_brings_bubble_back_on_desktop(browser, page_url):
    errors = []
    page = _open(browser, page_url, errors, viewport={"width": 1280, "height": 800})
    page.locator("#od-report").scroll_into_view_if_needed()
    _wait_say(page, "report")
    page.wait_for_function("getComputedStyle(document.getElementById('rl-guide-say')).visibility === 'hidden'",
                           timeout=9000)
    st = page.evaluate("rlGuide.state()")
    page.mouse.move(st["x"] + st["w"] / 2, st["y"] + st["h"] * 0.25)
    page.wait_for_function("getComputedStyle(document.getElementById('rl-guide-say')).visibility === 'visible'",
                           timeout=2000)
    assert not errors, errors


def test_replay_lines_do_not_interrupt_report(browser, page_url):
    """点了示例马上滚到报告区，回放后面的台词不能再跳出来盖住报告（评审 Minor 5）。"""
    errors = []
    page = _open(browser, page_url, errors, viewport={"width": 1280, "height": 800})
    page.locator('[data-example="0"]').click()
    page.locator("#od-report").scroll_into_view_if_needed()
    _wait_say(page, "report")
    page.wait_for_timeout(4500)
    assert page.evaluate("rlGuide.state().key") == "report"
    assert not errors, errors


def test_short_viewport_keeps_dot_small_and_in_view(browser, page_url):
    """横屏手机（844×390）：Dot 不能占半屏（人物框高不超过 38%），任何滚动位置人物框都整个在屏幕里。"""
    errors = []
    page = _open(browser, page_url, errors, viewport={"width": 844, "height": 390}, is_mobile=True)
    for y in (0, 120, 260, 420, 700):
        page.evaluate(f"window.scrollTo(0, {y})")
        page.wait_for_timeout(1400)
        st = page.evaluate("rlGuide.state()")
        assert st["x"] >= 0 and st["y"] >= 0 and st["x"] + st["w"] <= 844 and st["y"] + st["h"] * 0.5 <= 390, (y, st)
    page.locator("#try").scroll_into_view_if_needed()
    page.wait_for_function("rlGuide.state().key === 'try'", timeout=4000)
    assert page.evaluate("rlGuide.state().h") / 390 <= 0.38
    assert not errors, errors


_COUNT_RAF = """window.__raf = 0; const _r = window.requestAnimationFrame.bind(window);
window.requestAnimationFrame = function (f) { window.__raf++; return _r(f); };"""


def _frames_in(page, ms):
    page.evaluate("window.__raf = 0")
    page.wait_for_timeout(ms)
    return page.evaluate("window.__raf")


def test_animation_rests_when_dot_is_idle(browser, page_url):
    """Dot 站定、气泡收起、没有彩纸时，动画降到很低的帧率（手机省电，评审 Minor 4 升级）。"""
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    ctx.add_init_script(_COUNT_RAF)
    page = ctx.new_page()
    page.goto(page_url)
    assert _frames_in(page, 1000) > 30  # 刚打开在讲话：正常动画
    page.wait_for_timeout(6000)          # 气泡收起
    assert _frames_in(page, 1000) < 20
    page.evaluate("window.scrollBy(0, 40)")  # 有滚动马上醒来
    assert _frames_in(page, 300) >= 5
    ctx.close()


def test_reduced_motion_never_loops(browser, page_url):
    """减少动态效果：切回标签页后也不启动动画循环（评审 Minor 2）。"""
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
    ctx.add_init_script(_COUNT_RAF)
    page = ctx.new_page()
    page.goto(page_url)
    page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    assert _frames_in(page, 1000) <= 2
    ctx.close()


def test_no_webgl_falls_back_to_text(browser, page_url):
    """没有 WebGL（老设备或被禁用）：不画小人，hero 里显示那句自我介绍文字，页面没有报错。"""
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    ctx.add_init_script("""const _g = HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext = function (t, o) { return /webgl/.test(t) ? null : _g.call(this, t, o); };""")
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(page_url)
    page.wait_for_timeout(500)
    assert not page.evaluate("document.documentElement.classList.contains('rl-dot-on')")
    assert page.locator(".od-hello-say").is_visible()
    page.locator('[data-example="0"]').click()  # 回放照常
    page.wait_for_function("document.querySelector('#od-right .rl-done') !== null", timeout=8000)
    assert not errors, errors
    ctx.close()


def test_dot_sinks_when_quiet_and_rises_to_talk(browser, page_url):
    """气泡收起后 Dot 往下沉，只露头和肩膀（少挡内容）；鼠标移上去又升起来说话。"""
    errors = []
    page = _open(browser, page_url, errors, viewport={"width": 1280, "height": 800})
    page.locator("#od-report").scroll_into_view_if_needed()
    _wait_say(page, "report")
    page.wait_for_timeout(1500)
    up = page.evaluate("rlGuide.state()")
    page.wait_for_timeout(6000)
    down = page.evaluate("rlGuide.state()")
    assert down["y"] - up["y"] >= 0.4 * up["h"], (up, down)
    page.mouse.move(down["x"] + down["w"] / 2, down["y"] + down["h"] * 0.25)
    page.wait_for_timeout(1500)
    assert page.evaluate("rlGuide.state().y") <= up["y"] + 2
    assert not errors, errors


def test_dot_points_at_the_card_it_talks_about(browser, page_url):
    """讲原始模型的结果时站在右边指向左栏；讲 LoRA 的结果时换到左边（镜像）指向右栏。"""
    errors = []
    page = _open(browser, page_url, errors, viewport={"width": 1280, "height": 800})
    page.locator('[data-example="0"]').click()
    _wait_say(page, "base_bad")
    st = page.evaluate("rlGuide.state()")
    assert st["x"] > _vw(page) / 2 and not st["mirror"]
    _wait_say(page, "lora_ok")
    st = page.evaluate("rlGuide.state()")
    assert st["x"] < _vw(page) / 2 and st["mirror"]
    assert not errors, errors


def _ink(page, st):
    """Dot 所在区域里画了多少个不透明的像素（确认真的画出来了）。"""
    return page.evaluate("""(b) => { const c = document.getElementById('rl-dot'), r = c.width / c.clientWidth;
        const d = c.getContext('2d').getImageData(Math.max(0, b.x * r), Math.max(0, b.y * r), b.w * r, b.h * r).data;
        let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 0) n++; return n; }""", st)


def test_dot_is_actually_drawn(browser, page_url):
    """正常的机器上 Dot 真的画出来了（防止降级逻辑误伤，所有测试却照样通过）。"""
    errors = []
    page = _open(browser, page_url, errors, viewport={"width": 1280, "height": 800})
    page.wait_for_timeout(800)
    assert page.evaluate("document.documentElement.classList.contains('rl-dot-on')")
    assert _ink(page, page.evaluate("rlGuide.state()")) > 2000
    assert not errors, errors


def test_context_loss_stops_everything(browser, page_url):
    """WebGL 上下文丢失（手机后台常见）：Dot 关掉以后，滚动、缩放都不能再把动画循环叫醒，也不能报错（评审 Important 1）。"""
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    ctx.add_init_script(_COUNT_RAF + """
      const _g = HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext = function (t, o) { const c = _g.call(this, t, o); if (/webgl/.test(t) && c) window.__gl = c; return c; };""")
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(page_url)
    page.wait_for_timeout(500)
    page.evaluate("window.__gl.getExtension('WEBGL_lose_context').loseContext()")
    page.wait_for_timeout(300)
    page.evaluate("window.scrollBy(0, 600)")
    page.set_viewport_size({"width": 1100, "height": 760})
    page.mouse.move(600, 700)
    page.wait_for_timeout(300)
    assert not page.evaluate("document.documentElement.classList.contains('rl-dot-on')")
    assert _frames_in(page, 1000) == 0
    assert not errors, errors
    ctx.close()


def test_slow_gpu_turns_dot_off(browser, page_url):
    """软件渲染之类很慢的 WebGL：自动关掉 Dot，退回 hero 里的文字，不让页面卡顿（评审 Important 3）。"""
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    ctx.add_init_script("""const _rp = WebGLRenderingContext.prototype.readPixels;
      WebGLRenderingContext.prototype.readPixels = function () { const t = performance.now(); while (performance.now() - t < 25) {} return _rp.apply(this, arguments); };""")
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(page_url)
    page.wait_for_function("!document.documentElement.classList.contains('rl-dot-on')", timeout=4000)
    assert page.locator(".od-hello-say").is_visible()
    assert not errors, errors
    ctx.close()


def test_hero_bubble_leaves_face_clear(browser, page_url):
    """开头的自我介绍气泡不能盖住 Dot 的脸和挥着的手（评审 Important 2）。"""
    for vp in ({"width": 1280, "height": 800}, {"width": 375, "height": 812}):
        errors = []
        page = _open(browser, page_url, errors, viewport=vp, is_mobile=vp["width"] < 760)
        page.wait_for_timeout(600)
        st = page.evaluate("rlGuide.state()")
        assert st["key"] == "hero"
        b = page.evaluate("(() => { const r = document.getElementById('rl-guide-say').getBoundingClientRect(); return {x: r.x, y: r.y, w: r.width, h: r.height}; })()")
        top = {"x": st["x"], "y": st["y"], "w": st["w"], "h": st["h"] * 0.45}
        overlap = not (b["x"] + b["w"] <= top["x"] or top["x"] + top["w"] <= b["x"] or
                       b["y"] + b["h"] <= top["y"] or top["y"] + top["h"] <= b["y"])
        assert not overlap, (vp, b, top)
        assert not errors, errors
