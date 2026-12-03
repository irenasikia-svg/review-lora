"""离线页的点阵讲解员 Dot：每帧 16×16、只用调色板里的颜色、SVG 像素精确、每句台词都有姿势。

运行：uv run --with pytest pytest cdt503/tests/test_offline_guide.py -q
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for sub in ("cdt503", "scripts", "cdt503/scripts"):
    sys.path.insert(0, os.path.join(ROOT, sub))

from offline_guide import LINES, PALETTE, POSE_FOR, POSES, SPRITES, guide_html, sprite_svg  # noqa: E402

KEYS = {"hero", "how", "results", "try", "scan", "base_bad", "base_ok", "lora_ok", "lora_none", "report", "bye"}


def test_all_frames_are_16x16_and_use_palette():
    assert set(SPRITES) == set(POSES)
    for pose in POSES:
        rows = SPRITES[pose]
        assert len(rows) == 16 and all(len(r) == 16 for r in rows), pose
        assert set("".join(rows)) <= set(PALETTE), pose


def test_sprite_svg_is_pixel_exact():
    for pose in POSES:
        svg = sprite_svg(pose, px=4)
        assert 'viewBox="0 0 16 16"' in svg and 'width="64"' in svg and "crispEdges" in svg
        covered = sum(int(w) for w in re.findall(r'<rect x="\d+" y="\d+" width="(\d+)" height="1"', svg))
        assert covered == sum(ch != "." for ch in "".join(SPRITES[pose])), pose


def test_every_line_has_a_pose_and_no_dashes():
    assert set(LINES) == KEYS and set(POSE_FOR) == KEYS
    for k, v in LINES.items():
        assert POSE_FOR[k] in POSES
        assert not any(x in v for x in ("—", "--", ";", "；")), k


def test_guide_html_has_every_pose_once():
    h = guide_html()
    assert all(h.count(f'data-pose="{p}"') == 1 for p in POSES)
    assert 'id="rl-guide-say"' in h and 'aria-live="polite"' in h


def test_replay_lines_do_not_overclaim():
    """原始模型输出合格不等于答对；LoRA 的台词只说卡片上看得到的事。"""
    assert "got this" not in LINES["base_ok"] and "right" not in LINES["base_ok"]
    assert "every opinion" not in LINES["lora_ok"]
