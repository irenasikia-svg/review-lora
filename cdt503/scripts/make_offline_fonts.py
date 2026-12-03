"""给离线演示页做圆体字体子集（只保留页面上用到的字），并改名、附上许可。

字体：
- 英文 Nunito（The Nunito Project Authors，SIL OFL 1.1）→ RLRoundLatin.woff2（保留字重轴 200–1000）
- 中文 寒蝉半圆体 ChillRoundM（ChillType，SIL OFL 1.1，保留字体名）→ RLRoundCJK.woff2
OFL 规定修改后的版本不能沿用保留字体名，子集化也算修改，所以两个子集都改了名字（版权行保留）。
源字体没有的字记在 uncovered.txt，页面上这些字会退回系统字体。

用法（页面文案改了以后要重跑）：
  uv run --with fonttools --with brotli python cdt503/scripts/make_offline_fonts.py \\
      --nunito Nunito[wght].ttf --nunito-license OFL.txt --chill ChillRoundM.otf --chill-license LICENSE.txt
"""
import argparse
import base64
import html as htmllib
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for sub in ("cdt503", "scripts", "cdt503/scripts"):
    sys.path.insert(0, os.path.join(ROOT, sub))

FONTS = os.path.join(ROOT, "cdt503/offline_demo/fonts")
NAME_IDS = (1, 3, 4, 6, 16, 17, 21)  # 名字类字段；0（版权）和 13/14（许可）保留


def page_chars(html):
    """页面上可能显示的全部字符：去掉内联的 base64 数据（字体、图片）后，解码实体，取所有字符。
    样式里 content 用到的字、脚本里讲解员的台词、内嵌 JSON（回放才出现的示例和报告）都算上。"""
    text = re.sub(r"url\(data:[^)]*\)|data:image/[^\"']*", "", html)
    return set(htmllib.unescape(text))


def _is_cjk(c):
    o = ord(c)
    return o >= 0x2E80 and not (0xFE00 <= o <= 0xFE0F) and o < 0x1F000 or 0xFF00 <= o <= 0xFFEF


def _subset(src, chars, family, out):
    from fontTools import subset
    from fontTools.ttLib import TTFont
    font = TTFont(src)
    have = set(font.getBestCmap())
    want = {ord(c) for c in chars} & have
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["*"]
    opts.name_IDs = ["*"]
    opts.name_languages = ["*"]
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=sorted(want))
    sub.subset(font)
    for rec in font["name"].names:
        if rec.nameID in NAME_IDS:
            val = family.replace(" ", "") if rec.nameID == 6 else family
            if rec.nameID == 4:
                val = family
            rec.string = val
    font.flavor = "woff2"
    font.save(out)
    return {chr(c) for c in want}


def build(nunito, chill, nunito_license, chill_license):
    from build_offline_demo import build_data, build_page
    chars = {c for c in page_chars(build_page(build_data())) if not c.isspace()} | {" "}
    latin = {c for c in chars if not _is_cjk(c)}
    cjk = {c for c in chars if _is_cjk(c)}
    os.makedirs(FONTS, exist_ok=True)
    got = _subset(nunito, latin, "RLRoundLatin", os.path.join(FONTS, "RLRoundLatin.woff2"))
    got |= _subset(chill, cjk | {c for c in latin if c not in got}, "RLRoundCJK", os.path.join(FONTS, "RLRoundCJK.woff2"))
    missing = sorted(chars - got - {" "})
    with open(os.path.join(FONTS, "uncovered.txt"), "w", encoding="utf-8") as f:
        f.write("".join(missing))
    shutil.copyfile(nunito_license, os.path.join(FONTS, "OFL-Nunito.txt"))
    shutil.copyfile(chill_license, os.path.join(FONTS, "OFL-ChillRound.txt"))
    for n in ("RLRoundLatin.woff2", "RLRoundCJK.woff2"):
        print(n, os.path.getsize(os.path.join(FONTS, n)) // 1024, "KB")
    print("源字体没有的字：", "".join(missing) or "（无）")


def font_face_css():
    """两段 @font-face，字体以 base64 内联（页面不加载外部资源）。没有生成过字体时返回空字符串。"""
    css = []
    for name, weight in (("RLRoundLatin", "200 1000"), ("RLRoundCJK", "400")):
        path = os.path.join(FONTS, name + ".woff2")
        if not os.path.exists(path):
            return ""
        b64 = base64.b64encode(open(path, "rb").read()).decode()
        css.append(f'@font-face {{ font-family: "{name}"; font-weight: {weight}; font-display: swap; '
                   f'src: url(data:font/woff2;base64,{b64}) format("woff2"); }}')
    return "\n".join(css)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--nunito", required=True)
    ap.add_argument("--nunito-license", required=True)
    ap.add_argument("--chill", required=True)
    ap.add_argument("--chill-license", required=True)
    a = ap.parse_args()
    build(a.nunito, a.chill, a.nunito_license, a.chill_license)
