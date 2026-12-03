"""商品报告的一句话总结：数字和原话都来自 summary.json，数据不全时不报错。

运行：uv run --with pytest pytest cdt503/tests/test_report_summary.py -q
"""
import copy
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for sub in ("cdt503", "scripts", "cdt503/scripts"):
    sys.path.insert(0, os.path.join(ROOT, sub))

from report_summary import summarize, summary_html  # noqa: E402

REPORTS = {name: os.path.join(ROOT, "cdt503/results/product_report", key, "summary.json")
           for name, key in (("Hotel", "hotel"), ("Tablet", "tablet"), ("Fruit", "fruit"))}


def _load(name):
    return json.load(open(REPORTS[name], encoding="utf-8"))


def test_hotel_summary_matches_data():
    s = summarize(_load("Hotel"), "Hotel")
    assert s["n"] == 150 and s["pos_pct"] == 53
    assert s["praised"]["aspect_en"] == "Location" and s["praised"]["pct"] == 83
    assert [c["aspect_en"] for c in s["complaints"]] == ["Room & facilities", "Service"]
    assert [c["neg"] for c in s["complaints"]] == [71, 35]
    assert s["complaints"][0]["quote"] == "阴气十足"
    assert "Location" in s["headline"] and "71" in s["headline"]


def _numbers_in(rep):
    """报告里能合法出现的数字：所有整数字段，以及各比例换算成的百分数。"""
    ok = {rep["n"], rep["pos"], rep["neg"], round(100 * rep["pos_rate"])}
    for a in rep["aspects"]:
        ok |= {a["mentions"], a["pos"], a["neg"], round(100 * a["pos_rate"])}
    return ok


def test_every_number_in_html_comes_from_data():
    for name in REPORTS:
        rep = _load(name)
        text = re.sub(r"<[^>]+>", " ", summary_html(rep, name))
        found = {int(x) for x in re.findall(r"\d+", text)}
        assert found <= _numbers_in(rep), (name, found - _numbers_in(rep))


def test_sparse_reports_do_not_crash():
    rep = _load("Hotel")
    few = copy.deepcopy(rep)  # 所有方面都不满 10 次提及，而且某个方面没有差评例子
    for a in few["aspects"]:
        a["mentions"] = min(a["mentions"], 5)
    few["aspects"][0]["neg_examples"] = []
    s = summarize(few, "Hotel")
    assert s["praised"] is not None
    assert summary_html(few, "Hotel")

    happy = copy.deepcopy(rep)  # 全是好评
    happy["neg"] = 0
    for a in happy["aspects"]:
        a["pos"], a["neg"], a["pos_rate"], a["neg_examples"] = a["mentions"], 0, 1.0, []
    s = summarize(happy, "Hotel")
    assert s["complaints"] == [] and "complaint" not in s["headline"]
    assert summary_html(happy, "Hotel")


def test_no_dashes_or_semicolons():
    for name in REPORTS:
        text = html.unescape(re.sub(r"<[^>]+>", " ", summary_html(_load(name), name)))  # 看页面上显示的文字
        for bad in ("—", "--", ";", "；"):
            assert bad not in text, (name, bad)


def test_labels_do_not_clash_with_report():
    """报告卡片里的 "Most praised" 按好评次数排；总结按好评率排，所以换个说法，避免同一页上两个 "Most praised" 不一致。"""
    for name in REPORTS:
        h = summary_html(_load(name), name)
        assert "Most praised" not in h and "Best rated" in h
        assert "like the" not in summarize(_load(name), name)["headline"]
