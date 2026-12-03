"""离线演示页：录制的真实输出完整、页面自包含、卡片都来自录制。

运行：uv run --with pytest pytest cdt503/tests/test_offline_demo.py -q
"""
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for sub in ("cdt503", "scripts", "cdt503/scripts"):
    sys.path.insert(0, os.path.join(ROOT, sub))

from app_gradio import EXAMPLES  # noqa: E402
from common import parse_output  # noqa: E402

RECORDED = os.path.join(ROOT, "cdt503/offline_demo/recorded.json")


def _recorded():
    if not os.path.exists(RECORDED):
        pytest.fail("recorded.json missing: run cdt503/scripts/record_offline_demo.py")
    return json.load(open(RECORDED, encoding="utf-8"))["records"]


def test_recorded_outputs_complete():
    rec = _recorded()
    assert [r["text"] for r in rec] == EXAMPLES
    for r in rec:
        for side in ("base", "lora"):
            assert r[side]["raw"].strip() and r[side]["ms"] > 0
        assert parse_output(r["lora"]["raw"]) is not None  # 微调后 8 条都应是合格输出


def _page_data(html):
    """取出页面里内嵌的数据（<script type="application/json" id="rl-data">）。"""
    start = html.index('<script type="application/json" id="rl-data">') + len('<script type="application/json" id="rl-data">')
    return json.loads(html[start:html.index("</script>", start)])


def test_page_is_self_contained():
    from build_offline_demo import build_data, build_page
    html = build_page(build_data())
    for bad in ('src="http', "src='http", "url(http", "@import", "fonts.googleapis", 'rel="stylesheet"'):
        assert bad not in html, bad


def test_page_has_all_examples_and_reports():
    from build_offline_demo import build_data, build_page
    html = build_page(build_data())
    assert html.count("data-example=") == 8 and html.count("data-report=") == 3
    assert "Offline version" in html


def test_cards_come_from_recording():
    from build_offline_demo import build_data, build_page
    from demo_render import result_card
    data = build_data()
    assert _page_data(build_page(data)) == data
    for ex, rec in zip(data["examples"], _recorded()):
        assert ex["base_html"] == result_card(rec["base"], rec["text"])[0]
        assert ex["lora_html"] == result_card(rec["lora"], rec["text"])[0]


def test_demo_box_says_recorded():
    """点开头按钮会直接跳到演示区，所以演示区里也要写明是录制回放。"""
    from build_offline_demo import build_data, build_page
    html = build_page(build_data())
    box = html[html.index('id="try"'):html.index('id="od-review"')]
    assert "Recorded" in box


def test_css_variables_all_defined():
    """离线页没有 Gradio 主题：CSS 里用到的每个 var(--x) 都要在页面自己的样式里定义。"""
    import re
    from build_offline_demo import PAGE_CSS
    from demo_render import CSS
    used = set(re.findall(r"var\((--[\w-]+)", CSS + PAGE_CSS))
    defined = set(re.findall(r"(--[\w-]+)\s*:", CSS + PAGE_CSS))
    defined.add("--i")  # --i 是 review_html 在每个高亮元素的 style 属性里设的
    assert used <= defined, used - defined


# ---------- 字体子集（运行要加 --with fonttools --with brotli） ----------
FONTS = os.path.join(ROOT, "cdt503/offline_demo/fonts")


def _cmap(name):
    from fontTools.ttLib import TTFont
    return set(chr(c) for c in TTFont(os.path.join(FONTS, name)).getBestCmap())


def test_fonts_cover_every_char_on_page():
    """页面上的字都要在两个字体子集里；源字体本来就没有的字记在 uncovered.txt（只能是符号或少见汉字，会退回系统字体）。"""
    import unicodedata
    from build_offline_demo import build_data, build_page
    from make_offline_fonts import page_chars
    have = _cmap("RLRoundLatin.woff2") | _cmap("RLRoundCJK.woff2")
    uncovered = set(open(os.path.join(FONTS, "uncovered.txt"), encoding="utf-8").read())
    missing = {c for c in page_chars(build_page(build_data())) if not c.isspace()} - have - uncovered
    assert not missing, "页面上有字体子集里没有的字，重跑 make_offline_fonts.py：" + "".join(sorted(missing))
    for c in uncovered - {"\n"}:
        assert unicodedata.category(c).startswith("S") or ord(c) >= 0x2E80, repr(c)


def test_fonts_renamed_and_small():
    import base64
    from fontTools.ttLib import TTFont
    total = 0
    for name, family in (("RLRoundLatin.woff2", "RLRoundLatin"), ("RLRoundCJK.woff2", "RLRoundCJK")):
        f = TTFont(os.path.join(FONTS, name))
        assert f["name"].getDebugName(1) == family
        names = [str(r) for r in f["name"].names if r.nameID in (1, 3, 4, 6, 16, 17, 21)]  # 名字类字段；版权行（ID 0）要保留
        assert names and not any(rfn in n for n in names for rfn in ("ChillRound", "Nunito")), names
        total += len(base64.b64encode(open(os.path.join(FONTS, name), "rb").read()))
    assert total <= 500_000, total


def test_license_files_present():
    for name in ("OFL-Nunito.txt", "OFL-ChillRound.txt"):
        assert "SIL Open Font License" in open(os.path.join(FONTS, name), encoding="utf-8").read()


# ---------- 讲解员和总结拼进页面 ----------
def test_reports_have_summary():
    from build_offline_demo import build_data, build_page
    data = build_data()
    assert all('class="od-summary"' in r["summary_html"] for r in data["reports"])
    assert "r.summary_html" in build_page(data)  # 切换报告时把总结放在报告上方


def test_examples_carry_base_validity():
    from build_offline_demo import build_data
    flags = [e["base_valid"] for e in build_data()["examples"]]
    assert flags == [parse_output(r["base"]["raw"]) is not None for r in _recorded()]
    assert [i for i, ok in enumerate(flags) if not ok] == [0, 1, 2, 3, 5]  # 示例 1、2、3、4、6 原始模型输出不合格


def test_sections_wired_to_guide():
    from build_offline_demo import build_data, build_page
    html = build_page(build_data())
    for key in ("hero", "how", "results", "try", "report", "bye"):
        assert f'data-guide="{key}"' in html, key
    assert '<canvas id="rl-dot"' in html and "window.rlGuide" in html


def test_footer_credits_fonts():
    from build_offline_demo import build_data, build_page
    html = build_page(build_data())
    foot = html[html.index('class="rl-foot"'):]
    assert "SIL Open Font License" in foot and "Nunito" in foot and "ChillRoundM" in foot


def test_page_chars_sees_css_content_and_guide_lines(monkeypatch):
    """CSS 的 content 里和讲解员台词里的字也要算进字体子集（以前会被漏掉，改文案后静默退回系统字体）。"""
    import offline_guide
    from build_offline_demo import build_data, build_page
    from make_offline_fonts import page_chars
    css = '<style>q::before { content: "é"; } @font-face { src: url(data:font/woff2;base64,QUJD) }</style>'
    assert "é" in page_chars(css)
    monkeypatch.setitem(offline_guide.LINES, "bye", "Café’s closing")
    chars = page_chars(build_page(build_data()))
    assert "é" in chars and "’" in chars


def test_examples_carry_lora_aspect_count():
    from build_offline_demo import build_data
    counts = [e["lora_aspects"] for e in build_data()["examples"]]
    assert counts == [len(parse_output(r["lora"]["raw"])["方面"]) for r in _recorded()]
    assert counts[5] == 0  # 示例 6 "还没用，用了再来评价"：没有具体方面
