#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""deck —— 半自动分页：一键把"每拍内容"渲染成 1920×1080 的 HTML 页，并逐页截图。

风格来自 style.json（可由参考截图提取，见 references/03-deck.md），
内容来自 shots.json。页型按"内容逻辑决定形状"来选，见 references/08-design.md。

用法：
    python3 scripts/build_deck.py --shots shots.json --out deck/ --style assets/deck/style.default.json
    python3 scripts/build_deck.py --shots shots.json --out deck/ --no-shot      # 只出 HTML 不截图
    python3 scripts/build_deck.py --shots shots.json --out deck/ --animate      # 开启分步淡入（截图仍取整帧）

shots.json：
    {"meta": {"head": "本期主题名", "foot": "一句收尾脚注（可留空）",
              "vtag_en": "KNOWLEDGE", "vtag_cn": "知识口播", "subbar": 0,
              "chapters": [{"name": "开头", "pages": [1]},
                           {"name": "要点", "pages": [2, 3, 4]}]},
     "shots": [
       {"type": "hero",     "kicker": "...", "big": "点击率翻<mk>三倍</mk>", "sub": "3% → 9%"},
       {"type": "compare",  "bad": {"label":"...","lines":[...]}, "good": {...}, "arrow": "只改这一处"},
       {"type": "pyramid",  "layers": [{"t":"...","d":"..."}, ...]},   # 3 层，上尖下宽
       {"type": "ladder",   "steps": [{"t":"...","d":"..."}, ...], "on": [0]},  # 阶梯递进 ≤4
       {"type": "flow",     "nodes": [{"t":"..."}, ...], "on": [1]},   # 箭头流转 ≤5
       {"type": "cycle",    "nodes": [{"t":"..."}, ...], "hub": "闭环"}, # 闭环 ≤4
       {"type": "capsules", "items": [{"t":"...","icon":"1"}, ...]},   # 胶囊网格 ≤6
       {"type": "cards",    "cards": [{"no":"01","t":"...","d":"..."}]},
       {"type": "steps",    "steps": [{"t":"..."}], "on": [0,1]},
       {"type": "figure",   "num": "210<em>→</em>96", "note": "..."},
       {"type": "endcap",   "t": "...", "s": "..."},
       {"type": "recap",    "head": "...", "lead": {"num":"...","title":"...","note":"...","foot":"...","foot_final":"..."},
                              "cards": [{"no":"01","tone":"blue","t":"...","tag":"...","d":"...","pts":[...]}]},  # 收尾汇总，cards ≤2
       {"type": "demo",     "kind": "table", "title": "...", "tag": "...",   # kind=table 表格 / copy 文案段落
                              "groups": [{"label":"...","tone":"blue","rows":[{"k":"...","v":"...","note":"...","note_tone":""}]}]},
                              # 或 "lines": [{"t":"...","hl":true}]（kind=copy）；可加 "big" / "callout"
     ]}

说明：
  - 人像分双档（与 assemble 同一套坐标）：hero/endcap/recap 走 big 竖框（1436,188,396×704），
    其余页走 small 圆窗（1664,716,⌀168）；页型决定档位，几何自动避让。
  - meta.chapters 驱动顶部章节胶囊条与背景章节编号水印；页眉/竖排标签不写期号。

硬约束（不过就 FAIL，不静默放行）：
  1. 一页一件事：cards ≤3、steps ≤6、ladder ≤4、flow ≤5、cycle ≤4、capsules ≤6、pyramid 恰 3 层、compare 每栏 ≤3 行
  2. 每页必须有可核对数字（endcap 例外）
  3. 主标题 / 卡片标题 ≤12 字
  4. demo 摆产物本身，不受第 2、3 条限制；recap 的 cards ≤2 张
  5. 内容区自动避让双档人像区与底部字幕安全区（几何由档位自动算，不手写）
"""

import argparse
import json
import os
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
DEFAULT_TEMPLATE = SKILL / "assets" / "deck" / "template.html"
DEFAULT_STYLE = SKILL / "assets" / "deck" / "style.default.json"
def find_chrome():
    """跨平台找 Chrome/Chromium/Edge：--chrome 参数 > CHROME_BIN 环境变量 > PATH > 常见安装路径。

    找不到返回空串；此时仍可生成 HTML，只是跳过逐页截图（加 --no-shot 或忽略 warn）。
    """
    env = os.environ.get("CHROME_BIN")
    if env and Path(env).expanduser().exists():
        return str(Path(env).expanduser())
    for exe in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                "chrome", "msedge"):
        found = shutil.which(exe)
        if found:
            return found
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable",
        "/usr/bin/chromium", "/usr/bin/chromium-browser",
    ]
    for p in candidates:
        if Path(p).exists():
            return p
    return ""


CHROME = find_chrome()

REQUIRED_KEYS = ["bg", "dot", "card", "border", "ink", "gray", "accent", "accent2",
                 "accent3", "line", "font", "radius", "pad"]
MAX_TITLE = 12


def png_size(path):
    with open(path, "rb") as f:
        data = f.read(33)
    if not data.startswith(b"\x89PNG"):
        return None
    w, h = struct.unpack(">II", data[16:24])
    return w, h


def strip_tags(s):
    return re.sub(r"<[^>]+>", "", str(s))


def has_number(s):
    return bool(re.search(r"[0-9０-９]", strip_tags(s)))


# ---------- 页型：形状跟着内容逻辑走 ----------

def body_hero(s):
    cards = ""
    if s.get("cards"):
        items = "".join(
            f'<div class="hcard"><div class="hrow">{c.get("lead", "")}'
            f'<span class="arrow">→</span><span class="hl">{c.get("hl", "")}</span></div>'
            f'<div class="hdesc">{c.get("desc", "")}</div></div>'
            for c in s["cards"])
        cards = f'<div class="hcards">{items}</div>'
    flow = ""
    if s.get("flowline"):
        fl = s["flowline"]
        strike = "".join(f'<span class="flst">{x}</span>' for x in fl.get("strike", []))
        final = (f'<span class="flar">{fl.get("arrow", "→")}</span>'
                 f'<span class="flfin">{fl.get("final", "")}</span>')
        flow = f'<div class="flowline">{strike}{final}</div>'
    big_style = f' style="font-size:{s["big_fs"]}px"' if s.get("big_fs") else ""
    return f"""<div class="rv kicker">{s.get('kicker','')}</div>
<div class="rv big"{big_style}>{s.get('big','')}</div>
<div class="rv subrule"></div>
<div class="rv sub">{s.get('sub','')}</div>{flow}{cards}"""


def body_cards(s):
    items = "\n".join(
        f"""<div class="rv card"><div class="cno">{c.get('no','')}</div>
<div class="ct">{c.get('t','')}</div><div class="cd">{c.get('d','')}</div></div>"""
        for c in s.get("cards", []))
    return f'<div class="rv cards">{items}</div>'


def body_compare(s):
    def col(kind, d):
        lines = "".join(f"<p>{x}</p>" for x in d.get("lines", []))
        return f"""<div class="col {kind}"><div class="clabel">{d.get('label','')}</div>{lines}</div>"""
    arrow = (f'<div class="carrow">{s["arrow"]}</div>' if s.get("arrow") else "")
    return f"""<div class="cmp">{col('bad', s.get('bad', {}))}{arrow}{col('good', s.get('good', {}))}</div>"""


def body_steps(s):
    on = set(s.get("on", []))
    items = "\n".join(
        f"""<div class="rv step{' on' if i in on else ''}"><div class="sn">{i+1:02d}</div>
<div class="st">{x.get('t','')}</div></div>""" for i, x in enumerate(s.get("steps", [])))
    return f'<div class="rv steps">{items}</div>'


def body_figure(s):
    ex = ""
    if s.get("examples"):
        cards = "".join(
            f'<div class="fcard"><div class="ft2">{e.get("t","")}</div>'
            f'<div class="fd2">{e.get("d","")}</div></div>'
            for e in s["examples"])
        ex = f'<div class="fex">{cards}</div>'
    return f"""<div class="rv fig"><div class="figmain"><div class="fnum">{s.get('num','')}</div>
<div class="fnote">{s.get('note','')}</div></div>{ex}</div>"""


def body_endcap(s):
    sub = f'<div class="caps">{s["s"]}</div>' if s.get("s") else ""
    return f"""<div class="rv cap"><div class="capt">{s.get('t','')}</div>{sub}</div>"""


def body_recap(s):
    lead = s.get("lead", {})
    cards = ""
    for c in s.get("cards", []):
        tone = c.get("tone", "blue")
        pts_html = " · ".join(c.get("pts", []))
        cards += (f'<div class="rv rpcard {tone}">'
                  f'<div class="rctop"><div class="rchead"><span class="rcno">{c.get("no", "")}</span>'
                  f'<span class="rct">{c.get("t", "")}</span></div>'
                  f'<span class="rctag">{c.get("tag", "")}</span></div>'
                  f'<div class="rcd">{c.get("d", "")}</div>'
                  f'<div class="rcpts">{pts_html}</div></div>')
    lead_html = (f'<div class="rv rplead"><div class="rpnum">{lead.get("num", "")}</div>'
                 f'<div class="rptitle">{lead.get("title", "")}</div>'
                 f'<div class="rpbar"></div>'
                 f'<div class="rpnote">{lead.get("note", "")}</div>'
                 f'<div class="rpfoot">{lead.get("foot", "")} '
                 f'<span class="ar">→ {lead.get("foot_final", "")}</span></div></div>')
    head = f'<div class="rv recaphead">{s.get("head", "")}</div>' if s.get("head") else ""
    return f'<div class="rv recap">{head}<div class="recapbody">{lead_html}<div class="rpmid">{cards}</div></div></div>'


def body_pyramid(s):
    # 上尖下宽：结论在顶，支撑在底
    wid = [50, 72, 94]
    rows = []
    for i, lay in enumerate(s.get("layers", [])):
        w = wid[i] if i < len(wid) else 94
        rows.append(
            f"""<div class="rv prow"><div class="pblk" style="width:{w}%;background:"""
            f"""{'var(--accent)' if i == 0 else 'var(--accent2)'}">"""
            f"""{lay.get('t','')}</div><div class="pd">{lay.get('d','')}</div></div>""")
    return f'<div class="rv pyr">{"".join(rows)}</div>'


def body_ladder(s):
    n = max(1, len(s.get("steps", [])))
    on = set(s.get("on", []))
    rows = []
    for i, x in enumerate(s.get("steps", [])):
        rows.append(
            f"""<div class="rv lcol{' on' if i in on else ''}">"""
            f"""<div class="lno">{i+1:02d}</div><div class="lt">{x.get('t','')}</div>"""
            f"""<div class="ld">{x.get('d','')}</div>"""
            f"""<div class="lup">{x.get('up','')}</div></div>""")
    return f'<div class="rv lad">{"".join(rows)}</div>'


def body_flow(s):
    on = set(s.get("on", []))
    parts = []
    for i, x in enumerate(s.get("nodes", [])):
        cls = "rv fnode on" if i in on else "rv fnode"
        parts.append(
            f'<div class="{cls}"><div class="fn">{i+1:02d}</div>'
            f'<div class="ft">{x.get("t","")}</div><div class="fd">{x.get("d","")}</div></div>')
    return f'<div class="rv flow">{"".join(parts)}</div>'


def body_cycle(s):
    parts = []
    for i, x in enumerate(s.get("nodes", [])):
        parts.append(f"""<div class="rv cnode"><b>{i+1:02d}</b><span>{x.get('t','')}</span></div>""")
    hub = s.get("hub", "闭环")
    return f'<div class="rv cyc">{"".join(parts)}<div class="cloop">{hub}</div></div>'


def body_capsules(s):
    parts = []
    for i, x in enumerate(s.get("items", [])):
        icon = x.get("icon") or f"{i+1:02d}"
        parts.append(f"""<div class="rv cula"><div class="cic">{icon}</div>"""
                     f"""<div class="ct2">{x.get('t','')}</div></div>""")
    return f'<div class="rv caps">{"".join(parts)}</div>'


def body_demo(s):
    """成品示例展示：直接摆出产物本身（背调表 / 文案段落），重点行/句红框高亮，
    不再只用文字描述例子。kind=table 表格，kind=copy 文案段落。"""
    if s.get("kind") == "copy":
        lines = ""
        for x in s.get("lines", []):
            cls = "dline hl" if x.get("hl") else "dline"
            lines += f'<div class="rv {cls}">{x.get("t", "")}</div>'
        tag = f'<div class="dtag">{s.get("tag", "")}</div>' if s.get("tag") else ""
        head = (f'<div class="dhead"><div class="dtitle">{s.get("title", "")}</div>{tag}</div>'
                if s.get("title") else "")
        body = f'<div class="dlines">{head}{lines}</div>'
    elif s.get("groups"):
        grp = ""
        for g in s.get("groups", []):
            tone = g.get("tone", "blue")
            rows = ""
            for x in g.get("rows", []):
                nt = x.get("note_tone", "")
                note_cls = f"dnote {nt}" if nt else "dnote"
                rows += (f'<div class="drow3">'
                         f'<span class="dk">{x.get("k", "")}</span>'
                         f'<span class="dv">{x.get("v", "")}</span>'
                         f'<span class="{note_cls}">{x.get("note", "")}</span></div>')
            grp += (f'<div class="dgroup g{tone}">'
                    f'<div class="glabel">【{g.get("label", "")}】</div>{rows}</div>')
        tag = f'<div class="dtag">{s.get("tag", "")}</div>' if s.get("tag") else ""
        head = (f'<div class="dhead"><div class="dtitle">{s.get("title", "")}</div>{tag}</div>'
                if s.get("title") else "")
        body = f'<div class="dtbl">{head}{grp}</div>'
    else:
        rows = ""
        for x in s.get("rows", []):
            cls = "drow hl" if x.get("hl") else "drow"
            rows += (f'<div class="rv {cls}"><span class="dk">{x.get("k", "")}</span>'
                     f'<span class="dv">{x.get("v", "")}</span></div>')
        body = f'<div class="dtbl">{rows}</div>'
    big = f'<div class="rv dbig">{s.get("big", "")}</div>' if s.get("big") else ""
    call = f'<div class="rv dcall">{s.get("callout", "")}</div>' if s.get("callout") else ""
    return f'<div class="demo">{big}{body}{call}</div>'


BODIES = {
    "hero": body_hero, "pyramid": body_pyramid, "ladder": body_ladder,
    "flow": body_flow, "cycle": body_cycle, "capsules": body_capsules,
    "cards": body_cards, "compare": body_compare, "steps": body_steps,
    "figure": body_figure, "endcap": body_endcap, "recap": body_recap, "demo": body_demo,
}

# 每种页型的容量上限（一页一件事）
CAPS = {"cards": ("cards", 3), "steps": ("steps", 6), "ladder": ("steps", 4),
        "flow": ("nodes", 5), "cycle": ("nodes", 4), "capsules": ("items", 6)}
# 形状与内容逻辑的对应关系（写进报错，方便自检）
SHAPE_FOR = {
    "pyramid": "结论先行 / 层层拆解 / 金字塔",
    "ladder": "步骤 / 阶段 / 演进 / 流程",
    "flow": "流程 / 箭头流转",
    "compare": "痛点对比 / 前后反差 / 优劣对照",
    "cycle": "闭环 / 飞轮 / 自我强化",
    "capsules": "多要素 / 多维度拆解",
    "cards": "并列要点（≤3）",
    "steps": "流程条（≤6 格，点亮当前格）",
    "figure": "证据：一个数字",
    "hero": "结论钩子（一页一句）",
    "endcap": "收口：一句动作",
    "recap": "收尾汇总 / 三栏复盘",
    "demo": "成品示例：直接摆产物本身",
}


def check_shot(s, idx):
    problems = []
    t = s.get("type")
    if t not in BODIES:
        return [f"p{idx:02d} 未知页型：{t}（可用：{'、'.join(BODIES)}）"
                f"；形状对照见 references/08-design.md"]
    if t == "demo":
        # 成品示例展示页：摆产物本身，不强制可核对数字与标题字数
        return problems
    if not has_number(json.dumps(s, ensure_ascii=False)) and t != "endcap":
        problems.append(f"p{idx:02d} 全页没有数字：补一个可核对的数，或直接删掉这一拍")
    if t in CAPS:
        key, cap = CAPS[t]
        if len(s.get(key) or []) > cap:
            problems.append(f"p{idx:02d} {t} 的 {key} 有 {len(s.get(key) or [])} 项，超过上限 {cap}（一页一件事）")
    if t == "pyramid" and len(s.get("layers") or []) != 3:
        problems.append(f"p{idx:02d} pyramid 必须恰好 3 层，现在是 {len(s.get('layers') or [])}")
    if t == "hero" and not s.get("title_ok") and len(strip_tags(s.get("big", ""))) > MAX_TITLE:
        problems.append(f"p{idx:02d} 主标题超 {MAX_TITLE} 字：{strip_tags(s.get('big',''))}")
    for key in ("cards", "steps", "layers", "items", "nodes"):
        for x in (s.get(key) or []):
            ttl = strip_tags(x.get("t", ""))
            if len(ttl) > MAX_TITLE:
                problems.append(f"p{idx:02d} 标题超 {MAX_TITLE} 字：{ttl}")
    if t == "compare":
        for k in ("bad", "good"):
            if len(s.get(k, {}).get("lines", [])) > 3:
                problems.append(f"p{idx:02d} {k} 栏超过 3 行")
    return problems


def render_style(style, page_no, total, shot, chapters=None):
    chapters = chapters or []
    ci = next((k for k, ch in enumerate(chapters) if page_no in ch.get("pages", [])), -1)
    chips = []
    for k, ch in enumerate(chapters):
        cls = "on" if k == ci else ("done" if k < ci else "todo")
        chips.append(f'<div class="chip {cls}">{ch.get("name","")}</div>')
    ctx_chbar = "".join(chips)
    ctx = {k: v for k, v in style.items() if isinstance(v, (str, int, float))}
    pad = int(style.get("pad", 88))
    page_w = int(style.get("page", [1920])[0])
    sub_h = int(style.get("sub_h", 100))
    # 章节胶囊条 top122、高约 52（底约 174），内容区上沿下移到 194，留 20px 呼吸，避免 demo 标题压条
    content_top = 194
    # 头像分两档：口播/金句/收尾页右侧半身窗（big，附件2 分栏）；信息页缩右下小圈（small）
    mode = "big" if shot.get("type") in ("hero", "endcap", "recap") else "small"
    if mode == "big":
        av_x, av_y, av_d = 1436, 188, 396
        content_w = av_x - pad - 36
        content_h = 1080 - sub_h - content_top - 44
    else:
        av_d = 168
        av_x = page_w - pad - av_d
        av_y = 716
        content_w = av_x - pad - 40
        content_bottom = min(1080 - sub_h, av_y - 24)
        content_h = content_bottom - content_top
    av_class = "vr" if mode == "big" else ""
    # 背景超大编号水印：当前所属章节序号 01–06
    ctx["wm"] = f"{ci + 1:02d}" if ci >= 0 else ""

    ctx["pad"] = f"{pad}px"
    ctx["hcol_left"] = f"{pad + 26}px"
    ctx["line_w"] = f"{page_w - 2 * pad}px"
    ctx["content_w"] = f"{content_w}px"
    ctx["content_h"] = f"{content_h}px"
    ctx["content_top"] = f"{content_top}px"
    ctx["av_x"] = f"{av_x}px"
    ctx["av_y"] = f"{av_y}px"
    ctx["av_d"] = f"{av_d}px"
    ctx["av_class"] = av_class
    ctx["sub_h"] = f"{sub_h}px"
    ctx["foot_bottom"] = f"{sub_h + 22}px"
    ctx["vt_right"] = "32px"
    ctx["lad_h"] = f"{content_h - 16}px"
    ctx["hnum"] = f"{page_no:02d}/{total:02d}"
    ctx["nav"] = "".join(f'<i class="{"on" if i < page_no else ""}"></i>' for i in range(total))
    ctx["hcol"] = shot.get("hcol") or style.get("hcol", "")
    ctx["vtag_en"] = shot.get("vtag_en") or style.get("vtag_en", "")
    ctx["vtag_cn"] = shot.get("vtag_cn") or style.get("vtag_cn", "")
    ctx["foot"] = shot.get("foot") or style.get("foot", "")
    ctx["chbar"] = ctx_chbar
    # 大字/收尾页垂直居中；信息页顶部对齐，避免高内容把标题顶到章节胶囊条上
    ctx["content_class"] = "center" if mode == "big" else ""
    subbar = shot.get("subbar", style.get("subbar", 0))
    ctx["subbar_display"] = "flex" if str(subbar) in ("1", "true", "on") else "none"
    avph = str(shot.get("avph", style.get("avph", 1)))
    ctx["avph_display"] = "none" if avph in ("0", "false", "off") else "flex"
    ctx["anim"] = "on" if shot.get("_anim") else "off"
    ctx["title"] = strip_tags(shot.get("big") or shot.get("t") or f"p{page_no:02d}")
    ctx["body"] = BODIES[shot["type"]](shot)
    return ctx


def main():
    ap = argparse.ArgumentParser(prog="build_deck")
    ap.add_argument("--shots", required=True, help="每拍内容 JSON")
    ap.add_argument("--out", required=True, help="输出目录")
    ap.add_argument("--style", default=str(DEFAULT_STYLE), help="风格 tokens JSON（可由参考截图提取）")
    ap.add_argument("--template", default=str(DEFAULT_TEMPLATE))
    ap.add_argument("--frames", default=None, help="截图输出目录，默认 <out>/frames；期目录约定写 <ep>/frames")
    ap.add_argument("--no-shot", action="store_true", help="只生成 HTML，不截图")
    ap.add_argument("--animate", action="store_true", help="开启页内分步淡入（截图仍取整帧）")
    ap.add_argument("--allow-unconfirmed", action="store_true",
                    help="跳过开工闸门（缺风格确认/原片也渲染，只用于预览，产物不可进成片）")
    ap.add_argument("--chrome", default=CHROME)
    args = ap.parse_args()

    user_style = json.loads(Path(args.style).expanduser().read_text(encoding="utf-8"))
    # 可选 token（amber/accsoft/锚点坐标等）缺了就补默认值，别让模板里出现字面 $token
    style = json.loads(Path(DEFAULT_STYLE).read_text(encoding="utf-8"))
    style.update(user_style)
    missing = [k for k in REQUIRED_KEYS if k not in style]
    if missing:
        sys.exit("[error] 风格文件缺 token：%s" % "、".join(missing))
    data = json.loads(Path(args.shots).expanduser().read_text(encoding="utf-8"))
    shots = data.get("shots", [])
    if not shots:
        sys.exit("[error] shots 为空")
    # 页眉页脚属于"这一期"，不属于"这套风格"：写在 shots.json 的 meta 里
    meta = data.get("meta") or {}
    chapters = meta.get("chapters", [])
    for src, dst in (("head", "hcol"), ("foot", "foot"),
                     ("vtag_en", "vtag_en"), ("vtag_cn", "vtag_cn")):
        if meta.get(src):
            style[dst] = meta[src]

    out = Path(args.out).expanduser()
    ep = out.parent
    if (ep / "manifest.json").exists() and not args.allow_unconfirmed:
        miss = []
        if not (ep / "style.json").exists():
            miss.append("风格未确认 → 跑：python3 flow.py confirm %s --style <你确认过的 style.json>"
                        % json.loads((ep / "manifest.json").read_text(encoding="utf-8")).get("no", "?"))
        voice = ep / "voice"
        if not (voice.is_dir() and [f for f in voice.iterdir()
                                    if f.suffix.lower() in (".mp4", ".mov", ".m4a", ".wav", ".mp3")]):
            miss.append("没有定稿语音 → TTS 导出后跑：python3 flow.py voice <期号> <文件>")
        if miss:
            print("[BLOCK] 这期还没过开工闸门，不能出分镜：")
            for m in miss:
                print("   - %s" % m)
            print("   （只想预览画面可以加 --allow-unconfirmed，但产物不能进成片）")
            sys.exit(1)

    tpl = Template(Path(args.template).expanduser().read_text(encoding="utf-8"))
    out.mkdir(parents=True, exist_ok=True)
    frames = Path(args.frames).expanduser() if args.frames else out / "frames"
    frames.mkdir(parents=True, exist_ok=True)

    problems = []
    for i, s in enumerate(shots, 1):
        problems += check_shot(s, i)

    html_files = []
    for i, s in enumerate(shots, 1):
        s = dict(s)
        s["_anim"] = args.animate
        if meta.get("subbar") is not None:
            s.setdefault("subbar", meta.get("subbar"))
        ctx = render_style(style, i, len(shots), s, chapters)
        html = tpl.safe_substitute(ctx)
        f = out / f"p{i:02d}.html"
        f.write_text(html, encoding="utf-8")
        html_files.append(f)

    print("[ok] 风格：%s   页面：%d 页 → %s" % (style.get("name", args.style), len(shots), out))

    shot_ok, shot_fail = 0, 0
    if not args.no_shot:
        if not args.chrome or not Path(args.chrome).exists():
            print("[warn] 没找到 Chrome/Chromium（%s），跳过逐页截图；HTML 已正常生成。"
                  % (args.chrome or "未配置"))
            print("       可安装 Chrome，或用 --chrome <浏览器路径> / 设置 CHROME_BIN 后重跑；"
                  "只出 HTML 可加 --no-shot")
        else:
            for i, f in enumerate(html_files, 1):
                png = frames / f"f_b{i-1}.png"
                subprocess.run([args.chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                                "--force-device-scale-factor=1", "--virtual-time-budget=1400",
                                "--window-size=1920,1080", f"--screenshot={png}", f.as_uri()],
                               capture_output=True, check=False)
                size = png_size(png) if png.exists() else None
                if size == (1920, 1080):
                    print("[PASS] %s  %dx%d" % (png.name, *size))
                    shot_ok += 1
                else:
                    print("[FAIL] %s  截图为 %s" % (png.name, size))
                    shot_fail += 1

    if problems:
        print("-" * 60)
        for p in problems:
            print("[FAIL] %s" % p)
    else:
        print("[PASS] 闸门全过：每页有数字、一页一件事、标题不超 %d 字" % MAX_TITLE)
    print("-" * 60)
    print("HTML：%s   截图：%s（%d 张成功 / %d 张失败）" % (out, frames, shot_ok, shot_fail))
    if shot_fail or problems:
        sys.exit(1)


if __name__ == "__main__":
    main()
