"""离线页的讲解员 Dot：3D 半调半身人。姿势数据完整、台词都有姿势、页面上只有画布和气泡、写进页面的脚本干净。

运行：uv run --with pytest pytest cdt503/tests/test_offline_guide.py -q
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for sub in ("cdt503", "scripts", "cdt503/scripts"):
    sys.path.insert(0, os.path.join(ROOT, sub))

from offline_guide import FRAG, GUIDE_CSS, LINES, POSE_FOR, POSES, guide_data, guide_html, guide_js  # noqa: E402

KEYS = {"hero", "how", "results", "try", "scan", "base_bad", "base_ok", "lora_ok", "lora_none", "report", "bye"}
JOINTS = ("L", "R")


def test_every_line_has_a_pose_and_no_dashes():
    assert set(LINES) == KEYS and set(POSE_FOR) == KEYS
    for k, v in LINES.items():
        assert POSE_FOR[k] in POSES
        assert not any(x in v for x in ("—", "--", ";", "；")), k


def test_poses_have_both_arms_as_three_3d_joints():
    """每个姿势：左右手臂各 3 个关节（肩、肘、手），每个是 (x, y, z)。"""
    assert "rest" in POSES  # 不讲话时手放下
    for name, p in POSES.items():
        for side in JOINTS:
            assert len(p[side]) == 3 and all(len(j) == 3 for j in p[side]), (name, side)
        assert -0.4 <= p["tilt"] <= 0.4 and 0 <= p["mouth"] <= 1, name


def test_point_pose_reaches_toward_content():
    """指向的手要伸到身体外面（x < -0.6），页面上在左边时整个人左右镜像，手就朝向内容。"""
    assert POSES["point"]["L"][2][0] < -0.6


def test_shader_has_the_uniforms_the_script_sets():
    for u in ("uLS", "uLE", "uLH", "uRS", "uRE", "uRH", "uTilt", "uMouth", "uBlink", "uRes", "uMin", "uMax"):
        assert f"uniform" in FRAG and u in FRAG, u


def test_guide_html_is_canvas_and_bubble():
    h = guide_html()
    assert h.count('<canvas id="rl-dot"') == 1 and h.count('id="rl-guide-say"') == 1 and 'aria-live="polite"' in h
    assert "<button" not in h  # 覆盖层上不放任何可点的东西
    css = GUIDE_CSS.replace(" ", "")
    assert "#rl-dot{" in css and "pointer-events:none" in css.split("#rl-dot{")[1].split("}")[0]


def test_guide_data_is_what_the_script_needs():
    d = guide_data()
    assert set(d) == {"poses", "lines", "pose_for", "frag"}
    assert d["lines"] == LINES and d["poses"] == POSES


def test_shipped_script_has_no_comments_and_safe_json():
    js = guide_js()
    body = js.replace("<script>", "").replace("</script>", "")
    assert "</" not in body  # JSON 里的 </ 已转义，不会提前结束 <script>
    assert not re.search(r"(^|\s)//", body.replace("://", "")), "页面里的脚本不该带注释"
    assert not re.search(r"[一-鿿]", body.replace("".join(LINES.values()), "")), "注释里的中文会被算进字体子集"


def test_replay_lines_do_not_overclaim():
    """原始模型输出合格不等于答对；LoRA 的台词只说卡片上看得到的事。"""
    assert "got this" not in LINES["base_ok"] and "right" not in LINES["base_ok"]
    assert "every opinion" not in LINES["lora_ok"]
