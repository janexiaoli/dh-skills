#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_video —— 最小端到端成片脚本（纯卡片 + 配音 + 可选字幕/BGM）。

把 build_deck.py 产出的逐页 PNG（f_b0.png、f_b1.png …）和一段定稿配音，
合成为 1920×1080 / 30fps 的 H.264+AAC mp4；可选烧录 SRT 字幕、混入 BGM
（BGM 自动侧链闪避人声 + 限幅，参数与 references/04-produce.md 定稿一致）。

它是"陌生人第一次也能跑通"的最小可用成片：不依赖作者私有工程，仅需 Python 标准库 + ffmpeg。
人像画中画、胶囊字幕、顶部进度条、录屏打码等高级形态，按 references/04-produce.md
由 Agent 在每期工程里用 ffmpeg 现场扩展（素材与坐标每期不同，不适合写死在通用脚本里）。

用法：
    # 1) 每页时长按配音总时长均分（最常用）
    python3 scripts/make_video.py --frames episodes/1/frames \
        --audio episodes/1/voice/voice.wav --out episodes/1/final/ep1.mp4

    # 2) 手动指定每页秒数（逗号分隔，数量=页数），并烧字幕、混 BGM
    python3 scripts/make_video.py --frames episodes/1/frames \
        --audio voice.wav --subs subs.srt --bgm bgm.m4a \
        --durations 3.2,4.1,5.0,4.6 --out ep1.mp4

    # 3) 无配音的纯画面测试（生成静音轨）
    python3 scripts/make_video.py --frames frames --durations 3,3,3 --silent --out test.mp4

依赖：ffmpeg（含 libx264；烧字幕还需 libass，完整版 ffmpeg 自带）。
跨平台：自动探测 PATH 与常见安装路径，也可用环境变量 FFMPEG_BIN / FFPROBE_BIN 指定。
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

IMG_EXTS = (".png", ".jpg", ".jpeg", ".webp")


def find_ffmpeg():
    env = os.environ.get("FFMPEG_BIN")
    if env and Path(env).expanduser().exists():
        return str(Path(env).expanduser())
    found = shutil.which("ffmpeg")
    if found:
        return found
    for p in ("/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg", "/usr/bin/ffmpeg",
              r"C:\ffmpeg\bin\ffmpeg.exe"):
        if Path(p).exists():
            return p
    return ""


def find_ffprobe():
    env = os.environ.get("FFPROBE_BIN")
    if env and Path(env).expanduser().exists():
        return str(Path(env).expanduser())
    found = shutil.which("ffprobe")
    if found:
        return found
    for p in ("/opt/homebrew/bin/ffprobe", "/usr/local/bin/ffprobe", "/usr/bin/ffprobe",
              r"C:\ffmpeg\bin\ffprobe.exe"):
        if Path(p).exists():
            return p
    return ""


def media_duration(path, ffprobe, ffmpeg):
    """读媒体时长（秒）；优先 ffprobe，回退 ffmpeg -i。"""
    if ffprobe:
        r = subprocess.run([ffprobe, "-v", "quiet", "-print_format", "json",
                            "-show_format", str(path)], capture_output=True, text=True)
        if r.returncode == 0:
            try:
                return float(json.loads(r.stdout)["format"]["duration"])
            except (KeyError, ValueError):
                pass
    if ffmpeg:
        r = subprocess.run([ffmpeg, "-i", str(path)], capture_output=True, text=True)
        import re
        m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.?\d*)", r.stderr)
        if m:
            return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    return None


def collect_frames(frames_dir):
    d = Path(frames_dir).expanduser()
    if not d.is_dir():
        sys.exit("[error] 帧目录不存在：%s" % d)
    imgs = sorted(p for p in d.iterdir() if p.suffix.lower() in IMG_EXTS)
    if not imgs:
        sys.exit("[error] 帧目录里没有图片（%s）；先跑 build_deck.py 生成 frames/f_b*.png" % d)
    return imgs


def parse_durations(text, n):
    vals = [float(x) for x in text.split(",") if x.strip()]
    if len(vals) != n:
        sys.exit("[error] --durations 给了 %d 个时长，但帧有 %d 页；数量必须一致" % (len(vals), n))
    if any(v <= 0 for v in vals):
        sys.exit("[error] 每页时长必须为正数")
    return vals


def build_filter(n, w, h, fps, total, has_audio, has_bgm, has_subs, bgm_volume, tmpdir):
    """构造 filter_complex：逐页 scale/pad → concat →（可选）字幕；音频混音。"""
    chains = []
    # 视频：每张图统一到画布，再 concat
    for i in range(n):
        chains.append(
            f"[{i}:v]scale={w}:{h}:force_original_aspect_ratio=decrease,"
            f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0xF7F4EC,"
            f"setsar=1,fps={fps},format=yuv420p[v{i}]")
    chains.append("".join(f"[v{i}]" for i in range(n)) +
                  f"concat=n={n}:v=1:a=0[vcat]")
    if has_subs:
        # 字幕文件已复制到 tmpdir/subs.srt，ffmpeg 以 tmpdir 为 cwd，用相对名规避 Windows 盘符转义
        chains.append("[vcat]subtitles=subs.srt[vfinal]")
    else:
        chains.append("[vcat]null[vfinal]")

    # 音频：图片输入占 0..n-1；主音频索引 n，BGM 索引 n+1
    fade_out_st = max(0.0, total - 1.0)
    fade_out_d = min(1.0, max(0.1, total))
    if has_audio and has_bgm:
        chains.append(
            f"[{n}:a]aresample=44100,apad=whole_dur={total:.3f},atrim=0:{total:.3f},"
            f"asplit=2[voice][sc]")
        chains.append(
            f"[{n + 1}:a]aresample=44100,volume={bgm_volume},"
            f"afade=t=in:st=0:d=2,afade=t=out:st={fade_out_st:.3f}:d={fade_out_d:.3f}[bgm]")
        chains.append(
            "[bgm][sc]sidechaincompress=threshold=0.08:ratio=2:attack=25:release=600:"
            "knee=3:makeup=1[bgmd]")
        chains.append(
            "[voice][bgmd]amix=inputs=2:duration=first:normalize=0,"
            "alimiter=limit=0.707:level=0:attack=5:release=50[aout]")
    elif has_audio:
        chains.append(
            f"[{n}:a]aresample=44100,apad=whole_dur={total:.3f},atrim=0:{total:.3f},"
            "alimiter=limit=0.707:level=0:attack=5:release=50[aout]")
    elif has_bgm:
        chains.append(
            f"[{n}:a]aresample=44100,volume={bgm_volume},"
            f"afade=t=in:st=0:d=2,afade=t=out:st={fade_out_st:.3f}:d={fade_out_d:.3f},"
            "alimiter=limit=0.707:level=0:attack=5:release=50[aout]")
    else:
        chains.append(f"anullsrc=r=44100:cl=stereo:d={total:.3f}[aout]")
    return ";".join(chains)


def main():
    ap = argparse.ArgumentParser(prog="make_video",
                                description="把分页帧 + 配音（+字幕/BGM）合成最小可用 mp4")
    ap.add_argument("--frames", required=True, help="帧目录（f_b0.png、f_b1.png …，按文件名排序）")
    ap.add_argument("--audio", default=None, help="主配音文件（wav/mp3/m4a/aac）；与 --silent 二选一")
    ap.add_argument("--silent", action="store_true", help="无配音，生成等长静音轨（纯画面测试）")
    ap.add_argument("--bgm", default=None, help="可选背景音乐文件（自动侧链闪避 + 限幅）")
    ap.add_argument("--subs", default=None, help="可选 SRT 字幕文件（需 ffmpeg 含 libass）")
    ap.add_argument("--out", required=True, help="输出 mp4 路径")
    ap.add_argument("--durations", default=None,
                    help="每页秒数，逗号分隔且数量=页数；不给则按配音时长均分")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--canvas", default="1920x1080", help="画布 WxH，默认 1920x1080")
    ap.add_argument("--bgm-volume", type=float, default=0.18, help="BGM 音量，默认 0.18")
    ap.add_argument("--ffmpeg", default=None, help="显式指定 ffmpeg 路径（默认自动探测）")
    ap.add_argument("--keep-temp", action="store_true", help="保留临时目录（调试用）")
    args = ap.parse_args()

    ffmpeg = args.ffmpeg or find_ffmpeg()
    if not ffmpeg:
        sys.exit("[error] 没找到 ffmpeg。macOS: brew install ffmpeg；"
                 "Windows: winget install Gyan.FFmpeg；Linux: sudo apt install ffmpeg")
    ffprobe = find_ffprobe()

    if args.audio and args.silent:
        sys.exit("[error] --audio 与 --silent 只能给一个")
    if args.audio and not Path(args.audio).expanduser().exists():
        sys.exit("[error] 配音文件不存在：%s" % args.audio)
    if args.bgm and not Path(args.bgm).expanduser().exists():
        sys.exit("[error] BGM 文件不存在：%s" % args.bgm)
    if args.subs and not Path(args.subs).expanduser().exists():
        sys.exit("[error] 字幕文件不存在：%s" % args.subs)

    imgs = collect_frames(args.frames)
    n = len(imgs)
    try:
        w, h = (int(x) for x in args.canvas.lower().split("x"))
    except ValueError:
        sys.exit("[error] --canvas 格式应为 WxH，例如 1920x1080")

    # 时长：手动 durations 优先；否则按配音时长均分；都没有则每页 4s
    if args.durations:
        durs = parse_durations(args.durations, n)
        total = sum(durs)
    else:
        audio_dur = None
        if args.audio:
            audio_dur = media_duration(args.audio, ffprobe, ffmpeg)
            if audio_dur is None:
                sys.exit("[error] 读不到配音时长，可用 --durations 手动指定每页秒数")
        if audio_dur:
            total = audio_dur
            base = total / n
            durs = [base] * n
            durs[-1] = total - sum(durs[:-1])  # 末页吸收浮点误差，保证总时长精确
        else:
            total = 4.0 * n
            durs = [4.0] * n

    # 字幕需要 libass；提前检测，避免跑到一半失败
    if args.subs:
        flt = subprocess.run([ffmpeg, "-hide_banner", "-filters"],
                             capture_output=True, text=True).stdout
        if "subtitles" not in flt:
            sys.exit("[error] 当前 ffmpeg 不支持 subtitles 滤镜（缺 libass），无法烧录 SRT；"
                     "请安装完整版 ffmpeg（macOS brew install ffmpeg 自带），或先不加 --subs")

    out = Path(args.out).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    tmpdir = Path(tempfile.mkdtemp(prefix="dhvideo_"))
    try:
        if args.subs:
            shutil.copy2(Path(args.subs).expanduser(), tmpdir / "subs.srt")

        fc = build_filter(n, w, h, args.fps, total,
                          has_audio=bool(args.audio), has_bgm=bool(args.bgm),
                          has_subs=bool(args.subs), bgm_volume=args.bgm_volume,
                          tmpdir=tmpdir)

        cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error"]
        for img, dur in zip(imgs, durs):
            cmd += ["-loop", "1", "-framerate", str(args.fps), "-t", "%.3f" % dur,
                    "-i", str(img.resolve())]
        if args.audio:
            cmd += ["-i", str(Path(args.audio).expanduser().resolve())]
        if args.bgm:
            cmd += ["-i", str(Path(args.bgm).expanduser().resolve())]
        cmd += ["-filter_complex", fc,
                "-map", "[vfinal]", "-map", "[aout]",
                "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "256k", "-ar", "44100", "-ac", "2",
                "-t", "%.3f" % total, "-movflags", "+faststart", str(out)]

        print("[..] 合成中：%d 页 / %.2fs / %dx%d / 字幕=%s / BGM=%s"
              % (n, total, w, h, "是" if args.subs else "否", "是" if args.bgm else "否"))
        r = subprocess.run(cmd, cwd=str(tmpdir), capture_output=True, text=True)
        if r.returncode != 0 or not out.exists():
            sys.exit("[error] ffmpeg 合成失败：\n%s" % (r.stderr[-2000:] if r.stderr else "无错误输出"))

        info = media_duration(out, ffprobe, ffmpeg)
        print("[ok] 已输出：%s" % out)
        if info:
            print("     时长 %.2fs（目标 %.2fs）" % (info, total))
        print("     可跑 `python3 flow.py check \"%s\" --at 0.5,%.1f,%.1f` 抽帧核验"
              % (out, total / 2, max(0.1, total - 0.5)))
    finally:
        if args.keep_temp:
            print("[i] 临时目录保留：%s" % tmpdir)
        else:
            shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    main()
