#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""口播稿 lint：句长、书面腔、AI 腔、重复开头、TTS 适配标记。

用法：
    python3 lint_script.py <稿子路径> [--max-len 40]

只用标准库，任何环境直接跑。全部 PASS 时退出码 0，有 FAIL 时退出码 1。
"""

import argparse
import re
import statistics
import sys

BANNED = [
    "赋能", "抓手", "闭环", "生态位", "颗粒度", "底层逻辑", "顶层设计",
    "组合拳", "打法", "心智", "壁垒", "沉淀", "对齐", "倒逼", "颠覆",
    "重构", "链路", "矩阵", "势能",
]

AI_PATTERNS = [
    (r"不仅.{0,20}而且", "不仅…而且"),
    (r"值得注意", "值得注意的是"),
    (r"总的来说|综上所述|总而言之", "总结腔"),
    (r"在当今|随着.{0,10}的发展", "时代开场"),
    (r"让我们", "让我们…"),
    (r"本文将|本文", "本文腔"),
    (r"首先|其次|再者|最后来说", "书面递进"),
]

SECTIONS = ["钩子", "痛点", "路径", "差异", "收尾"]
PUNCT_BREAK = re.compile(r"[。！？!?；;\n]+")
DIGIT = re.compile(r"[0-9]+")
# 钩子里的"数字"必须是能站住的量词数字：阿拉伯数字，或中文数量词（三次 / 三十秒 / 两百一十）。
# 单个"一""两"不算——"聊一聊""一个人"这种口语里的数字字会让空钩子蒙混过关。
NUM_ANY = re.compile(
    r"[0-9]+|[一二两三四五六七八九十百千万亿]+"
    r"(?:次|个|条|类|步|天|周|月|年|分钟|秒|小时|字|页|位|份|倍|成|块|元|遍|版|张|件|种|分)")


def read_text(path):
    for enc in ("utf-8", "utf-8-sig", "gb18030"):
        try:
            with open(path, "r", encoding=enc) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    raise SystemExit(f"[error] 无法识别文件编码：{path}")


def body_of(text):
    text = re.sub(r"^#.*$", "", text, flags=re.M)      # 去掉标题行
    text = re.sub(r"\|.*\|", "", text)                 # 去掉表格行
    text = re.sub(r"^>.*$", "", text, flags=re.M)      # 去掉引用块（元信息）
    return text


def split_sentences(text):
    parts = [p.strip().lstrip("/").strip() for p in PUNCT_BREAK.split(body_of(text))]
    return [p for p in parts if p and len(p) > 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--max-len", type=int, default=40)
    args = ap.parse_args()

    raw = read_text(args.path)
    body = body_of(raw)
    sents = split_sentences(raw)
    if not sents:
        print("[FAIL] 没读到有效句子")
        return 1

    fails, warns = [], []
    lengths = [len(s) for s in sents]

    # 1 超长句
    long_sents = [(i + 1, len(s), s) for i, s in enumerate(sents) if len(s) > args.max_len]
    if long_sents:
        fails.append("超长句 %d 处（> %d 字）" % (len(long_sents), args.max_len))
        for idx, ln, s in long_sents[:5]:
            print("    - 第%d句 %d字：%s" % (idx, ln, s[:60]))

    # 2 禁用词
    hits = [w for w in BANNED if w in body]
    if hits:
        fails.append("书面腔/行业黑话：%s" % "、".join(hits))

    # 3 AI 腔
    ai_hits = []
    for pat, label in AI_PATTERNS:
        if re.search(pat, body):
            ai_hits.append(label)
    if ai_hits:
        fails.append("AI 腔：%s" % "、".join(ai_hits))

    # 4 连续重复开头
    run, run_start, max_run = 1, "", 1
    for i in range(1, len(sents)):
        head_s, head_p = sents[i][:2], sents[i - 1][:2]
        if head_s == head_p:
            run += 1
            if run > max_run:
                max_run, run_start = run, head_s
        else:
            run = 1
    if max_run >= 3:
        fails.append("连续 %d 句同一开头（“%s”）" % (max_run, run_start))

    # 5 结构完整
    missing = [s for s in SECTIONS if s not in raw]
    if missing:
        fails.append("结构缺段：%s" % "、".join(missing))

    # 6 钩子有效性
    first30 = re.sub(r"\s", "", body)[:30]
    if not NUM_ANY.search(first30):
        fails.append("开头 30 字内没有数字（钩子无效）")

    # 7 篇幅（硬值 120–160 字）：超太多就 FAIL，别让 200 字的稿子冒充 30 秒
    total = sum(lengths)
    if total > 180:
        fails.append("篇幅 %d 字，超上限 %d 字（目标 120–160）" % (total, total - 160))
    elif total < 100:
        fails.append("篇幅 %d 字，不足 120 字，讲不清一件事" % total)
    elif not 120 <= total <= 160:
        warns.append("篇幅 %d 字，落在 120–160 之外，TTS 出来可能超过 35 秒" % total)

    # 8 TTS 适配（warn，不拦截）
    if DIGIT.search(body):
        warns.append("稿中存在阿拉伯数字 %d 处，TTS 前需改中文读法" % len(DIGIT.findall(body)))
    for ch in "（）()【】[]“”":
        if ch in body:
            warn_txt = "稿中存在符号「%s」，TTS 可能念出来" % ch
            if warn_txt not in warns:
                warns.append(warn_txt)
    if "//" not in raw and "/" not in raw:
        warns.append("未见停顿标记（// 长停、/ 短停）")

    # 汇总
    print("=" * 56)
    print("文件：%s" % args.path)
    print("句子数：%d    总字数：%d    中位句长：%d    最长句：%d"
          % (len(sents), sum(lengths), int(statistics.median(lengths)), max(lengths)))
    print("=" * 56)

    if fails:
        for f in fails:
            print("[FAIL] %s" % f)
    else:
        print("[PASS] 句长 / 书面腔 / AI 腔 / 重复开头 / 结构 / 钩子 / 篇幅 全部通过")
    for w in warns:
        print("[WARN] %s" % w)

    print("-" * 56)
    print("结论：%s" % ("不通过，改完重跑" if fails else "通过，可进入分页阶段"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
