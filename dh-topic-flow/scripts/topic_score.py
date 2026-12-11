#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""选题打分：算规则分、给判定、校验硬值。

用法：
    python3 topic_score.py candidates.json

输入见 references/03-score.md。仓库里没有示例文件时，脚本会打印输入格式。
"""

import json
import sys
import unicodedata
from pathlib import Path


def dwidth(s):
    """中日韩字符按 2 列宽计算，保证表格不歪。"""
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in s)


def pad(s, width):
    return s + " " * max(0, width - dwidth(s))

WEIGHTS = {"受众": 0.25, "标题": 0.20, "钩子": 0.25, "增量": 0.20, "独占": 0.10}
TITLE_MAX = 17
TOPIC_MIN, TOPIC_MAX = 5, 20
GUT_GAP = 1.5


def check_candidate(c):
    problems = []

    dims = c.get("dims") or {}
    missing = [k for k in WEIGHTS if k not in dims]
    if missing:
        problems.append("缺维度：%s" % "、".join(missing))
    for k in dims:
        v = dims[k]
        if not isinstance(v, (int, float)) or not 1 <= v <= 5:
            problems.append("%s 分值应为 1–5，实际 %r" % (k, v))

    if not c.get("angle"):
        problems.append("缺 angle（角度一句话）")
    if not c.get("hood"):
        problems.append("闸门：缺前 2 秒钩子")
    if not c.get("audience"):
        problems.append("闸门：缺目标人群一句")
    if not c.get("stage"):
        problems.append("闸门：缺'卡在决策链路哪一步'")

    titles = c.get("titles") or []
    if len(titles) < 3:
        problems.append("闸门：标题至少 3 版，实际 %d" % len(titles))
    for t in titles:
        if len(t) > TITLE_MAX:
            problems.append("标题超 %d 字（%d 字）：%s" % (TITLE_MAX, len(t), t))

    topics = c.get("topics") or []
    if topics and not (TOPIC_MIN <= len(topics) <= TOPIC_MAX):
        problems.append("话题应 %d–%d 个，实际 %d" % (TOPIC_MIN, TOPIC_MAX, len(topics)))

    return problems


def rule_score(dims):
    return round(sum(dims[k] * WEIGHTS[k] for k in WEIGHTS), 2)


def verdict(score):
    if score >= 4.0:
        return "拍"
    if score >= 3.0:
        return "改"
    return "弃"


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0 if len(sys.argv) >= 2 else 2)
    path = Path(sys.argv[1]).expanduser()
    if not path.exists():
        sys.exit("[error] 文件不存在：%s\n输入格式见 references/03-score.md，或参考 examples/candidates.example.json" % path)

    data = json.loads(path.read_text(encoding="utf-8"))
    cands = data.get("candidates") or []
    if not cands:
        sys.exit("[error] candidates 为空；格式见 references/03-score.md，或参考 examples/candidates.example.json")

    any_problem = False
    print("=" * 70)
    print("%s %s %8s %6s %s" % (pad("ID", 4), pad("角度", 34), "规则分", "直觉", "判定"))
    print("=" * 70)
    for c in cands:
        dims = c.get("dims") or {}
        cid = pad(str(c.get("id", "?")), 4)
        ang = pad((c.get("angle") or "")[:18], 34)
        if len(dims) != len(WEIGHTS) or any(k not in dims for k in WEIGHTS):
            print("%s %s %8s %6s %s" % (cid, ang, "—", "—", "缺维度"))
            any_problem = True
            continue
        score = rule_score(dims)
        gut = c.get("gut")
        gap = None if gut is None else abs(score - gut)
        print("%s %s %8.2f %6s %s" % (cid, ang, score, gut, verdict(score)))
        if gap is not None and gap >= GUT_GAP:
            print("     [note] 规则分与直觉分差 %.2f（≥%.1f），必须写差异理由" % (gap, GUT_GAP))
            any_problem = True
        probs = check_candidate(c)
        for p in probs:
            print("     [FAIL] %s" % p)
            any_problem = True
        if not probs:
            print("     [PASS] 硬值与闸门齐")
    print("-" * 70)
    print("判定口径：≥4.0 拍 / 3.0–3.9 改（指出改哪一维）/ <3.0 弃")
    sys.exit(1 if any_problem else 0)


if __name__ == "__main__":
    main()
