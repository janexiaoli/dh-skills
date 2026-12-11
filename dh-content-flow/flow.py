#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""flow —— 数字人口播流水线的本地入口。

把"建期、查进度、跑 lint、核验成片"四个重复动作收成一个命令。
不联网、不抓数据、不碰平台账号，只操作本地文件。

首次使用（路径换成你自己的；不传参也能 init，会用 ~/dh-content-flow 下的默认目录）：
    python3 flow.py init --vault "$HOME/Documents/我的素材库" \
        --episodes-dir "$HOME/Documents/我的素材库/episodes"

日常：
    python3 flow.py new 3 "六步流水线"
    python3 flow.py status 3
    python3 flow.py lint 稿子.md
    python3 flow.py check 成片.mp4 --at 0.5,12.4,26

所有脚本仅用 Python 3.8+ 标准库；外部依赖 ffmpeg（合成/抽帧）、Chrome（可选截图）。
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
# 配置默认在 skill 目录 .flow/config.json；可用环境变量 FLOW_CONFIG 覆盖（便于测试或多套配置）
CONF = (Path(os.environ["FLOW_CONFIG"]).expanduser()
        if os.environ.get("FLOW_CONFIG") else HERE / ".flow" / "config.json")

ASSETS = [
    ("style", "风格确认", ".", ("style.json",)),
    ("script", "口播稿", "script", (".md", ".txt")),
    ("deck", "分镜 HTML", "deck", (".html",)),
    ("frames", "背景静帧", "frames", (".png",)),
    ("voice", "口播语音", "voice", (".mp4", ".mov", ".wav", ".mp3", ".m4a")),
    ("video", "成片", "final", (".mp4", ".mov")),
    ("cover", "封面", "final", ("cover",)),
    ("check", "核验抽帧", "frames_check", (".png",)),
]


def _env_or_which(env_name, exe, extra_paths=()):
    """按 环境变量 > PATH > 常见安装路径 的顺序找可执行文件，跨平台。

    刻意不优先某个 App 内置的精简 ffmpeg（可能缺 libx264/libass）；
    如确需指定，用环境变量 FFMPEG_BIN / FFPROBE_BIN 显式覆盖。
    """
    env = os.environ.get(env_name)
    if env and Path(env).expanduser().exists():
        return str(Path(env).expanduser())
    found = shutil.which(exe)
    if found:
        return found
    for p in extra_paths:
        if Path(p).exists():
            return p
    return ""


def find_ffmpeg():
    return _env_or_which(
        "FFMPEG_BIN", "ffmpeg",
        ("/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg",
         "/usr/bin/ffmpeg", "/usr/local/bin/ffmpeg.exe",
         r"C:\ffmpeg\bin\ffmpeg.exe"))


def find_ffprobe():
    return _env_or_which(
        "FFPROBE_BIN", "ffprobe",
        ("/opt/homebrew/bin/ffprobe", "/usr/local/bin/ffprobe",
         "/usr/bin/ffprobe", r"C:\ffmpeg\bin\ffprobe.exe"))


def _env_check(ffmpeg):
    """首次初始化时体检外部工具，缺什么告诉用户怎么补，不报错中断。"""
    if not ffmpeg:
        print("[warn] 没找到 ffmpeg：成片合成与抽帧需要它。")
        print("       macOS: brew install ffmpeg")
        print("       Windows: winget install Gyan.FFmpeg")
        print("       Linux: sudo apt install ffmpeg（或对应包管理器）")
        return
    try:
        enc = subprocess.run([ffmpeg, "-hide_banner", "-encoders"],
                             capture_output=True, text=True).stdout
        flt = subprocess.run([ffmpeg, "-hide_banner", "-filters"],
                             capture_output=True, text=True).stdout
        miss = []
        if "libx264" not in enc:
            miss.append("libx264（H.264 编码）")
        if "subtitles" not in flt:
            miss.append("libass（烧录 SRT 字幕）")
        if miss:
            print("[warn] 当前 ffmpeg 缺少：%s；建议安装完整版 ffmpeg"
                  "（macOS 用 brew install ffmpeg 即自带）" % "、".join(miss))
        else:
            print("[ok] ffmpeg 含 libx264 + libass，可合成与烧录字幕")
    except Exception:
        pass


def load_conf():
    if not CONF.exists():
        sys.exit("[error] 还没初始化。先跑：python3 flow.py init（可不带参数，用默认目录）")
    return json.loads(CONF.read_text(encoding="utf-8"))


def episodes_root(conf):
    return Path(conf.get("episodes_dir") or (Path(conf["vault"]) / "episodes"))


def find_episode(no):
    root = episodes_root(load_conf())
    hits = sorted({p for p in list(root.glob("*第%02d期*" % int(no))) +
                                 list(root.glob("*第%d期*" % int(no)))})
    if not hits:
        sys.exit("[error] 找不到第 %s 期，先跑 flow.py new" % no)
    if len(hits) > 1:
        # 同号期目录可能不只一个（旧存档 + 新一期），取日期最新的那一个，并把候选打出来
        hits.sort(key=lambda p: p.name)
        print("[warn] 有 %d 个同号期目录，按日期取最新：%s" % (len(hits), hits[-1].name), file=sys.stderr)
        for p in hits[:-1]:
            print("       忽略：%s" % p.name, file=sys.stderr)
    return hits[-1]


def cmd_init(args):
    # vault 可选：不传就用 ~/dh-content-flow/vault，避免"没有素材库就无法初始化"
    vault = Path(args.vault).expanduser() if args.vault else Path.home() / "dh-content-flow" / "vault"
    vault = vault.resolve()
    vault.mkdir(parents=True, exist_ok=True)
    ep_dir = (Path(args.episodes_dir).expanduser().resolve() if args.episodes_dir
              else vault / "episodes")
    ep_dir.mkdir(parents=True, exist_ok=True)
    ffmpeg = find_ffmpeg()
    ffprobe = find_ffprobe()
    CONF.parent.mkdir(parents=True, exist_ok=True)
    CONF.write_text(json.dumps({
        "vault": str(vault),
        "episodes_dir": str(ep_dir),
        "ffmpeg": ffmpeg,
        "ffprobe": ffprobe,
        "canvas": "1920x1080",
        "max_duration": 120,
        "created": date.today().isoformat(),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[ok] 已初始化（配置写入 %s）" % CONF)
    print("     素材库：%s" % vault)
    print("     期目录：%s" % ep_dir)
    print("     ffmpeg：%s" % (ffmpeg or "未找到（成片合成/抽帧不可用，见 README 环境要求）"))
    print("     ffprobe：%s" % (ffprobe or "未找到（将改用 ffmpeg -i 解析时长）"))
    _env_check(ffmpeg)
    print("-" * 58)
    print("下一步：python3 flow.py onboard     # 首次确认三件事（只做一次）")
    print("        python3 flow.py new 1 \"选题一句话\"")


def slugify(topic, limit=16):
    s = re.sub(r"[^\w\u4e00-\u9fff]+", "", topic)
    return s[:limit] or "未命名"


def cmd_new(args):
    conf = load_conf()
    root = episodes_root(conf)
    d = root / ("%s_第%02d期_%s" % (date.today().strftime("%Y%m%d"),
                                    int(args.no), args.slug or slugify(args.topic)))
    if d.exists():
        sys.exit("[error] 已存在：%s" % d)
    for sub in ("script", "deck", "frames", "voice", "final", "frames_check"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    (d / "manifest.json").write_text(json.dumps({
        "no": int(args.no),
        "topic": args.topic,
        "date": date.today().isoformat(),
        "stage": "选题",
        "score": {"rule": None, "gut": None},
        "changed_shots": [],
        "shots": 6,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    (d / "script" / "口播稿.md").write_text(
        "# 第%d期 %s\n\n## 钩子\n\n## 痛点\n\n## 路径\n\n## 差异\n\n## 收尾\n" %
        (int(args.no), args.topic), encoding="utf-8")
    print("[ok] 已建期：%s" % d)
    print("     口播稿骨架已生成，直接填内容；短视频默认 120–160 字、30–40 秒、单句不超过 28 字")
    print("     （≥60s 的操作演示/长视频不受此限，见 references/04-produce.md）")
    if not conf.get("onboarded"):
        print("-" * 58)
        print("[首次使用] 还没过首次确认，先跑 python3 flow.py onboard，把三件事问清：")
        print("  ① 人像口播原片有没有  ② PPT 风格给我一张截图（或说用默认暖米）  ③ 人群每期都要问")


def scan(ep):
    found = {}
    for key, label, sub, exts in ASSETS:
        p = ep / sub
        if not p.is_dir():
            found[key] = None
            continue
        if key == "style":
            files = [f for f in p.iterdir() if f.name == "style.json"]
        else:
            files = [f for f in p.iterdir()
                     if ("cover" in f.name.lower() if key == "cover" else f.suffix.lower() in exts)]
        if key == "script":
            # 稿子优先认含"口播稿"的那个，别让备份/对照文件抢了位
            files.sort(key=lambda f: (0 if "口播稿" in f.name else 1, f.name))
        found[key] = files[0] if files else None
    return found


def cmd_status(args):
    ep = find_episode(args.no)
    m = json.loads((ep / "manifest.json").read_text(encoding="utf-8"))
    found = scan(ep)
    conf = load_conf()

    print("=" * 58)
    print("第%02d期  %s" % (m["no"], m["topic"]))
    print("阶段：%s    期号日期：%s" % (m["stage"], m["date"]))
    print("=" * 58)
    for key, label, _, _ in ASSETS:
        pad = " " * max(0, 10 - dwidth(label))
        print("[%s] %s%s %s" % ("V" if found[key] else " ", label, pad,
                               found[key].name if found[key] else "—"))
    print("-" * 58)
    ok = sum(1 for k, _, _, _ in ASSETS if found[k])
    print("物料完成度：%d / %d" % (ok, len(ASSETS)))
    missing = [label for k, label, _, _ in ASSETS if not found[k]]
    if missing:
        print("缺：%s" % "、".join(missing))
        if "口播语音" in missing:
            print("提示：定稿稿子先用 TTS 出语音，丢进 voice/；人像视频可以晚一步补")
    else:
        print("物料齐了，交付前跑：flow.py check <成片> --at 0.5,<切换点>")

    if not (ep / "style.json").exists() or not any((ep / "voice").glob("*")):
        print("闸门：分镜前需齐「风格确认 + 口播原片」，详见 flow.py intake %d" % int(m["no"]))

    if m.get("changed_shots"):
        print("本期改动拍：%s" % "、".join(str(x) for x in m["changed_shots"]))
    print("素材库：%s" % conf["vault"])
    print("工程目录：%s" % ep)


def cmd_confirm(args):
    """风格确认：把用户确认过的 style.json 落进本期目录，才算出过分镜闸门。

    --style 给文件；不给则按风格策略走：first-only 自动沿用上一期，every-episode 必须显式指定。
    """
    ep = find_episode(args.no)
    conf = load_conf()
    policy = conf.get("style_policy", "every-episode")
    src = Path(args.style).expanduser() if args.style else None

    if (src is None or args.inherit) and not args.inherit:
        if src is None and policy == "every-episode":
            sys.exit("[error] 本机策略是 every-episode：必须指定 --style（或显式 --inherit 沿用上一期）")

    if args.inherit or src is None:
        prev = None
        root = episodes_root(conf)
        for cand in sorted(root.glob("*第*期*"), reverse=True):
            if cand == ep:
                continue
            if (cand / "style.json").exists():
                prev = cand / "style.json"
                break
        if not prev:
            prev = HERE / "assets" / "deck" / "style.default.json"
            if not prev.exists():
                sys.exit("[error] 既没有上一期 style.json，也没有 assets/deck/style.default.json")
            args.note = args.note or "沿用内置默认风格 tokens（assets/deck/style.default.json）"
        else:
            args.note = args.note or ("沿用 " + prev.parent.name)
        src = prev

    if not src.exists():
        sys.exit("[error] 风格文件不存在：%s" % src)
    (ep / "style.json").write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
    m = json.loads((ep / "manifest.json").read_text(encoding="utf-8"))
    m["style_confirmed"] = args.note or "沿用系列风格"
    m["stage"] = "风格已确认"
    (ep / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[ok] 第%02d期 风格已确认 → %s（备注：%s）" % (m["no"], ep / "style.json", m["style_confirmed"]))
    if src.name == "style.default.json":
        print("     来源：内置默认 tokens（还没有上一期可用，先出一版，再按反馈调整）")
    else:
        print("     来源：%s" % src.parent.name)
    return 0


def cmd_voice(args):
    """收原片：复制进本期 voice/，并登记。没有它不许进分镜。"""
    ep = find_episode(args.no)
    src = Path(args.path).expanduser()
    if not src.exists():
        sys.exit("[error] 原片不存在：%s" % src)
    d = ep / "voice"; d.mkdir(exist_ok=True)
    dst = d / src.name
    if src.resolve() != dst.resolve():
        shutil.copy2(src, dst)
    m = json.loads((ep / "manifest.json").read_text(encoding="utf-8"))
    m["voice_received"] = dst.name
    (ep / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[ok] 第%02d期 原片已收 → %s" % (m["no"], dst))


def cmd_onboard(args):
    """首次使用：把三件事过一遍，过了才写 onboarded 标记。"""
    conf = load_conf()
    if args.done:
        conf["onboarded"] = True
        conf["onboarded_at"] = date.today().isoformat()
        CONF.write_text(json.dumps(conf, ensure_ascii=False, indent=2), encoding="utf-8")
        print("[ok] 首次确认已完成；之后每期只问人群是谁")
        return 0
    print("=" * 58)
    print("首次使用：先确认三件事（只做一次）")
    print("=" * 58)
    print("[1] 人像口播原片：有没有一段本人对镜头讲话的视频？")
    print("    没有 → 也可以先做无头像版（--avatar no），或给照片+TTS 用你的数字人工具导出")
    print("[2] PPT 风格：给我一张你喜欢的画面截图（往期任意一页也行），我读图写成 style.json；")
    print("    不想给 → 用内置默认暖米点阵（assets/deck/style.default.json）")
    print("[3] 人群：这个每期都要问，不在这里定死")
    print("-" * 58)
    print("三件事问完，跑：python3 flow.py onboard --done")
    print("细则：references/00-intake.md「首次使用」")
    return 0


def cmd_policy(args):
    """风格确认策略：first-only（只首期确认，之后自动沿用）/ every-episode（每期都确认）。"""
    conf = load_conf()
    if args.mode:
        if args.mode not in ("first-only", "every-episode"):
            sys.exit("[error] 只支持 first-only / every-episode")
        conf["style_policy"] = args.mode
        CONF.write_text(json.dumps(conf, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[ok] 风格确认策略：%s" % conf.get("style_policy", "every-episode"))
    print("     first-only    = 只在首期确认一次，之后每期自动沿用上一期")
    print("     every-episode = 每期都要一句确认（默认，最不容易跑偏）")


def cmd_mode(args):
    """登记本期出片形态：要不要头像 / 声音用真人原声还是 TTS。"""
    ep = find_episode(args.no)
    mp = ep / "manifest.json"
    m = json.loads(mp.read_text(encoding="utf-8"))
    m["avatar"] = args.avatar
    m["voice_src"] = args.voice
    mp.write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[ok] 第%02d期 出片形态：%s + %s" % (
        int(args.no),
        "有头像" if args.avatar == "yes" else "无头像（纯 PPT 版）",
        "真人原声（不生成 TTS）" if args.voice == "real" else "TTS 配音"))
    if args.voice == "real":
        print("     下一步：把带原声的口播原片放进 voice/（flow.py voice %d <文件>），字幕按你的原声对齐" % int(args.no))
    else:
        print("     下一步：定稿稿子 → 生成 TTS → flow.py voice %d <wav>；如要头像，人像可静音" % int(args.no))
    if args.avatar == "no":
        print("     无头像版：只出分镜 + 字幕 + BGM，不需要人像，画布仍 1920×1080")
    return 0


def cmd_intake(args):
    """开工闸门：选题文件、风格确认、口播原片，三样齐了才允许出分镜。"""
    ep = find_episode(args.no)
    m = json.loads((ep / "manifest.json").read_text(encoding="utf-8"))
    avatar = m.get("avatar", "unset")
    voice_src = m.get("voice_src", "unset")
    topic_files = list(ep.glob("选题*.md"))
    style = ep / "style.json"
    audio = [f for f in (ep / "voice").glob("*") if f.suffix.lower() in (".mp4", ".mov", ".m4a", ".wav", ".mp3")] if (ep / "voice").is_dir() else []
    rows = [
        ("选题文件", bool(topic_files), topic_files[0].name if topic_files else "缺：先跑 dh-topic-flow 出选题.md（或手动放一份选题*.md）"),
        ("风格确认", style.exists(), style.name if style.exists() else "缺：flow.py confirm %d --style <style.json>" % args.no),
        ("口播语音", bool(audio), audio[0].name if audio else
         ("缺：把带原声的原片放进 voice/（flow.py voice %d <文件>）" % args.no if voice_src == "real"
          else "缺：TTS 导出后 flow.py voice %d <文件>（音频或带人声的视频都算）" % args.no)),
    ]
    print("=" * 58)
    print("第%02d期 开工检查：%s" % (args.no, ep.name))
    print("=" * 58)
    print("形态：%s" % (
        "未定 —— 先跑 flow.py mode <期号> --avatar yes|no --voice real|tts"
        if avatar == "unset" and voice_src == "unset" else
        "%s + %s" % (
            {"yes": "有头像", "no": "无头像（纯 PPT 版）"}.get(avatar, "头像未定"),
            {"real": "真人原声", "tts": "TTS 配音"}.get(voice_src, "声音未定"))))
    print("-" * 58)
    for label, ok, note in rows:
        pad = " " * max(0, 10 - dwidth(label))
        print("[%s] %s%s %s" % ("V" if ok else " ", label, pad, note))
    print("-" * 58)
    ok_all = all(r[1] for r in rows)
    print("结论：%s" % ("三样齐了，可以出分镜" if ok_all else "不许出分镜（脚本会拦）"))
    print("注：分镜只需要定稿语音；成片按本期形态（有头像才要人像原片）")
    if ok_all:
        n = int(args.no)
        if avatar == "no":
            print("提醒：本期不出人像，不需要真人视频；分镜 + 字幕 + BGM 直接成片。")
        elif voice_src == "real":
            print("提醒：本期用你的真人原声——不生成 TTS。要一段本人对镜头口播、带原声的原片"
                  "（≥1080p、不磨皮不叠字幕、时长 ≥ 成片时长）；字幕按原声对齐。")
            print("      人像最晚在出成片前 24 小时到手，分镜可先出。")
        else:
            print("提醒：现在告诉创作者要准备人像原片（可静音）——本人对镜头口播、≥1080p、"
                  "不磨皮不叠字幕、时长 ≥ 成片时长（清单见 references/00-intake.md「人像原片」）")
            print("      不用等人像，可先出分镜；人像最晚在出成片前 24 小时到手。")
    return 0 if ok_all else 1


def cmd_stage(args):
    """推进/登记阶段。不为难人：一个字符串，写进 manifest。"""
    ep = find_episode(args.no)
    m = json.loads((ep / "manifest.json").read_text(encoding="utf-8"))
    m["stage"] = args.name
    (ep / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[ok] 第%02d期 阶段 → %s" % (m["no"], args.name))


def dwidth(s):
    import unicodedata
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)


def cmd_lint(args):
    r = subprocess.run([sys.executable, str(HERE / "scripts" / "lint_script.py"),
                        str(Path(args.path).expanduser())])
    sys.exit(r.returncode)


def media_info(path, ffmpeg, ffprobe=""):
    """优先 ffprobe，没有就用 ffmpeg -i 的 stderr 解析。"""
    fp = ffprobe or find_ffprobe()
    if fp:
        out = subprocess.run([fp, "-v", "quiet", "-print_format", "json",
                              "-show_format", "-show_streams", str(path)],
                             capture_output=True, text=True)
        if out.returncode == 0:
            info = json.loads(out.stdout)
            v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), {})
            return {"duration": float(info.get("format", {}).get("duration", 0)),
                    "width": v.get("width"), "height": v.get("height"),
                    "fps": v.get("r_frame_rate", "?"), "source": "ffprobe"}

    if not ffmpeg:
        return None
    out = subprocess.run([ffmpeg, "-i", str(path)], capture_output=True, text=True)
    err = out.stderr
    d = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.?\d*)", err)
    v = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", err)
    f = re.search(r"([\d.]+)\s*fps", err)
    if not d:
        return None
    dur = int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3))
    return {"duration": dur,
            "width": int(v.group(1)) if v else None,
            "height": int(v.group(2)) if v else None,
            "fps": (f.group(1) + "fps") if f else "?", "source": "ffmpeg -i"}


def cmd_check(args):
    video = Path(args.video).expanduser()
    if not video.exists():
        sys.exit("[error] 文件不存在：%s" % video)
    conf = load_conf()
    ffmpeg = conf.get("ffmpeg") if conf.get("ffmpeg") and Path(conf["ffmpeg"]).exists() else find_ffmpeg()
    ffprobe = conf.get("ffprobe") if conf.get("ffprobe") and Path(conf["ffprobe"]).exists() else find_ffprobe()
    info = media_info(video, ffmpeg, ffprobe)
    if not info:
        print("[warn] 读不到媒体信息（ffmpeg 未找到或文件损坏），跳过校验")
        return

    print("=" * 58)
    print("文件：%s" % video.name)
    print("时长：%.2f 秒   %s×%s   %s   [%s]"
          % (info["duration"], info["width"], info["height"], info["fps"], info["source"]))
    print("=" * 58)

    dur = info["duration"]
    max_dur = int(conf.get("max_duration") or 120)
    if dur > max_dur:
        print("[warn] %.1fs 超过配置的单期上限 %ss（.flow/config.json 的 max_duration）；"
              "操作演示类长片可放宽该值，短视频可考虑拆期" % (dur, max_dur))
    else:
        print("[PASS] 时长 %.1fs（单期上限 %ss，可在 .flow/config.json 调整）" % (dur, max_dur))
    print("[note] 时长本身不是成败判据，真正要看人均观看时长 / 总时长（建议 ≥35%）；"
          "阈值请用你自己账号前几期数据校准，不要直接套用别人的样本，见 references/05-review.md")

    w, h = info["width"], info["height"]
    if (w, h) == (1920, 1080):
        print("[PASS] 横屏成片 1920×1080")
    elif (w, h) == (1080, 1920):
        print("[PASS] 竖屏成片 1080×1920（封面/短视频形态）")
    else:
        print("[warn] 分辨率 %s×%s；本 skill 默认横屏 1920×1080、竖屏 1080×1920，"
              "其它尺寸请确认是否有意为之" % (w, h))

    if not (args.at or "").strip():
        print("-" * 58)
        print("抽帧：flow.py check <成片> --at 0.5,<各拍切换点>,<结尾>")
        return
    if not ffmpeg:
        print("[warn] 没找到 ffmpeg，跳过抽帧")
        return
    outdir = video.parent / "frames_check"
    outdir.mkdir(exist_ok=True)
    for t in [x.strip() for x in args.at.split(",") if x.strip()]:
        png = outdir / ("t%s.png" % t.replace(".", "_"))
        subprocess.run([ffmpeg, "-y", "-v", "quiet", "-ss", t, "-i", str(video),
                        "-frames:v", "1", str(png)], check=False)
        print("[%s] 抽帧 %ss → %s" % ("ok" if png.exists() else "fail", t, png.name))
    print("抽帧目录：%s" % outdir)


def main():
    ap = argparse.ArgumentParser(prog="flow")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="绑定素材库与工程目录（不传参用 ~/dh-content-flow 默认目录）")
    p.add_argument("--vault", default=None, help="素材库/知识库目录；不传用 ~/dh-content-flow/vault")
    p.add_argument("--episodes-dir", default=None, help="期工程目录；不传用 <vault>/episodes")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("onboard", help="首次使用：过一遍三件事（原片 / 风格截图 / 人群）")
    p.add_argument("--done", action="store_true", help="三件事问完了，落标记")
    p.set_defaults(func=cmd_onboard)

    p = sub.add_parser("new", help="新建一期")
    p.add_argument("no", type=int)
    p.add_argument("topic")
    p.add_argument("--slug", default=None)
    p.set_defaults(func=cmd_new)

    p = sub.add_parser("status", help="看本期物料进度")
    p.add_argument("no", type=int)
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("confirm", help="落本期风格确认（style.json）")
    p.add_argument("no", type=int)
    p.add_argument("--style", default=None)
    p.add_argument("--inherit", action="store_true", help="沿用上一期 style.json")
    p.add_argument("--note", default="")
    p.set_defaults(func=cmd_confirm)

    p = sub.add_parser("mode", help="本期出片形态：要不要头像 / 声音用真人还是 TTS")
    p.add_argument("no", type=int)
    p.add_argument("--avatar", choices=["yes", "no"], required=True, help="yes 有头像 / no 无头像纯 PPT")
    p.add_argument("--voice", choices=["real", "tts"], required=True, help="real 真人原声（不生成 TTS）/ tts 机器配音")
    p.set_defaults(func=cmd_mode)

    p = sub.add_parser("voice", help="收口播原片进本期 voice/")
    p.add_argument("no", type=int)
    p.add_argument("path")
    p.set_defaults(func=cmd_voice)

    p = sub.add_parser("policy", help="风格确认策略：first-only / every-episode")
    p.add_argument("mode", nargs="?", default=None)
    p.set_defaults(func=cmd_policy)

    p = sub.add_parser("intake", help="开工闸门：选题 / 风格 / 原片是否齐")
    p.add_argument("no", type=int)
    p.set_defaults(func=cmd_intake)

    p = sub.add_parser("stage", help="登记本期到了哪个阶段")
    p.add_argument("no", type=int)
    p.add_argument("name")
    p.set_defaults(func=cmd_stage)

    p = sub.add_parser("lint", help="跑口播稿检查")
    p.add_argument("path")
    p.set_defaults(func=cmd_lint)

    p = sub.add_parser("check", help="成片时长、分辨率与抽帧核验")
    p.add_argument("video")
    p.add_argument("--at", default="")
    p.set_defaults(func=cmd_check)

    args = ap.parse_args()
    rc = args.func(args)
    sys.exit(rc if isinstance(rc, int) else 0)


if __name__ == "__main__":
    main()
