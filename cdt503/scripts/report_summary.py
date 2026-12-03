"""商品报告的一句话总结（离线演示页用）。

只用 summary.json 里的真实数字和顾客原话拼句子，不让模型现编：
- 最受好评：提及 ≥ 10 次的方面里好评率最高的（同分取提及多的）；没有满 10 次的就在全部方面里挑
- 差评最多：按差评数排的前 2 个（差评数 > 0）
- 原话：对应方面的第一条例子里的观点短语（中文原文）
"""
from demo_render import esc

MIN_MENTIONS = 10


def _quote(examples):
    return examples[0][0] if examples else None


def summarize(rep, product):
    aspects = rep["aspects"]
    liked = [a for a in aspects if a["pos"] > 0]
    pool = [a for a in liked if a["mentions"] >= MIN_MENTIONS] or liked
    best = max(pool, key=lambda a: (a["pos_rate"], a["mentions"]), default=None)
    praised = None if best is None else {
        "aspect_en": best["aspect_en"], "pos": best["pos"], "mentions": best["mentions"],
        "pct": round(100 * best["pos_rate"]), "quote": _quote(best["pos_examples"])}
    worst = sorted((a for a in aspects if a["neg"] > 0), key=lambda a: -a["neg"])[:2]
    complaints = [{"aspect_en": a["aspect_en"], "neg": a["neg"], "quote": _quote(a["neg_examples"])} for a in worst]

    pos_pct, n = round(100 * rep["pos_rate"]), rep["n"]
    parts = [f"{product}: {pos_pct}% of {n} reviews are positive."]
    if praised and complaints:
        parts.append(f"Customers like the {praised['aspect_en']} most ({praised['pct']}% positive), and complain "
                     f"most about {complaints[0]['aspect_en']} ({complaints[0]['neg']} negative mentions).")
    elif praised:
        parts.append(f"Customers like the {praised['aspect_en']} most ({praised['pct']}% positive).")
    elif complaints:
        parts.append(f"Customers complain most about {complaints[0]['aspect_en']} "
                     f"({complaints[0]['neg']} negative mentions).")
    return {"headline": " ".join(parts), "praised": praised, "complaints": complaints, "pos_pct": pos_pct, "n": n}


def _q(text):
    return f' <q lang="zh">{esc(text)}</q>' if text else ""


def summary_html(rep, product):
    s = summarize(rep, product)
    rows = []
    if s["praised"]:
        p = s["praised"]
        rows.append(f'<li class="pos"><b>Most praised</b> {esc(p["aspect_en"])}: {p["pos"]} of {p["mentions"]} '
                    f'mentions positive{_q(p["quote"])}</li>')
    if s["complaints"]:
        items = ", ".join(f'{esc(c["aspect_en"])} ({c["neg"]})' for c in s["complaints"])
        rows.append(f'<li class="neg"><b>Top complaints</b> {items}{_q(s["complaints"][0]["quote"])}</li>')
    else:
        rows.append('<li class="pos"><b>Top complaints</b> none found in these reviews</li>')
    return (f'<div class="od-summary"><div class="od-summary-k">Summary</div>'
            f'<p>{esc(s["headline"])}</p><ul>{"".join(rows)}</ul></div>')
