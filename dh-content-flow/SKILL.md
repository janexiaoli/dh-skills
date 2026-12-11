---
name: dh-content-flow
description: 做一期数字人口播/知识讲解视频的全流程（选题→稿→分镜→成片→复盘）。用户说"做一期""做条口播""出个分镜""做成片""这期视频"时使用。一句话启动，默认有头像、沿用系列风格、6 页、30–40 秒；也支持无头像纯 PPT 版与 ≥60s 操作演示长片。不做通用剪辑、不批量抓取、不代发布。
---

# 做一期口播视频（5 步）

**你只做 3 个决定，其余我做。**

## 第一次使用（只做一次，之后不再问）

> 这是开源 skill，使用者没有作者的任何上下文。第一次被调用时，先按下面顺序把环境和初始化走完，不要直接假设路径/工具已就绪。

1. **查环境**（缺什么补什么，不阻断）：
   - Python 3.9+：`python3 --version`。本 skill 的脚本**只用标准库，无需 pip 安装**。
   - ffmpeg（成片合成/抽帧，需含 libx264 与 libass）：`ffmpeg -version`；缺了按 `README.md`「环境要求」安装。
   - Chrome/Chromium（可选，`build_deck.py` 逐页截图用）：没有也能生成 HTML，加 `--no-shot` 即可。
   - 中文字体（可选，防截图/字幕方块）：macOS 自带苹方；Windows 用微软雅黑；Linux 装 Noto Sans CJK / 思源黑体。
2. **初始化**（写本机配置，脚本只认 `.flow/config.json`）：
   `python3 flow.py init`（可不带参数，默认用 `~/dh-content-flow`；也可 `--vault <素材库> --episodes-dir <工程目录>`）。init 会自动建目录并体检 ffmpeg。
3. **首次确认三件事**：`python3 flow.py onboard` 打印清单，问完 `python3 flow.py onboard --done` 落标记。
   - ① 有没有本人对镜头讲话的原片（没有就做无头像版，或照片+TTS 走数字人工具）；
   - ② 给一张喜欢的画面截图读风格（不给就用内置暖米默认 `assets/deck/style.default.json`）；
   - ③ 人群（每期都要问，不写死）。
4. **跑通最小验证**（零素材，确认整条链可用）：照 `README.md`「5 分钟最小验证」用 `examples/` 跑一遍 lint → build_deck → make_video。

## 一句话开工

说「**做一期**」。

我默认：有头像、沿用上期风格、6 页、30–40 秒、声音你录（你说"你配"我就出 TTS）。
**只问一句：人群是谁。** 其余默认我会说一遍，你不反对我就往下做。

## 你的 3 个决定

1. **人群是谁** —— 一句话（谁、什么阶段、卡在哪）
2. **稿子过不过** —— 回"过"或"第 N 句改"
3. **成片改哪里** —— 指一段（不指就不改）

风格只确认一次，之后自动沿用。

## 5 步

| 步 | 我做 | 你做 |
|---|---|---|
| 1 选题 | 出 3 个角度，打分，给结论 + 3 版标题 | 说人群 |
| 2 稿 | 150 字左右，8 句，自检 7 项 | 说"过"或改哪句 |
| 3 分镜 | 6 页画面，每页一个数字 | 可挑一页换 |
| 4 成片 | 合成 + 抽帧核验，给文件路径 | 看片，指一段 |
| 5 复盘 | 台账写一行，给一句结论 | 给播放、完播、涨粉三个数 |

## 硬规则

通用 3 条：

1. **缺料不出分镜**：选题、风格、语音三样齐才能往下（`flow.py intake <期>` 是闸门）。
2. **只改点名的段落**：其余画面和音频一律不动。
3. **不代点发布**：做到成片或草稿为止。

操作演示类长视频（≥60s）再加 2 条（详见 `references/04-produce.md`）：

4. **全程进度条**：顶部常驻、按真实时间轴分段推进，录屏段也要有，不能只画在卡片 HTML 上；人像必须用**本期最新原片**选帧（横屏也可），禁止沿用上期头像。
5. **真实录屏段必须保留**，不得用卡片/封面替代或删减；TTS 配音配真人静态帧（不循环动态视频）避免嘴型错位。

## 命令速查（与 `flow.py` 实际子命令一致）

```bash
python3 flow.py init [--vault DIR] [--episodes-dir DIR]  # 初始化（可不带参）
python3 flow.py onboard [--done]                         # 首次三件事
python3 flow.py new <期号> "<选题>" [--slug 短名]          # 建一期（生成目录+稿骨架+manifest）
python3 flow.py status <期号>                             # 8 格物料进度
python3 flow.py intake <期号>                            # 开工闸门：选题/风格/语音
python3 flow.py mode <期号> --avatar yes|no --voice real|tts
python3 flow.py confirm <期号> --style <style.json> | --inherit [--note "..."]
python3 flow.py voice <期号> <音频或视频文件>              # 收配音/原片进 voice/
python3 flow.py policy [first-only|every-episode]        # 风格确认策略
python3 flow.py stage <期号> "<阶段名>"                   # 登记阶段
python3 flow.py lint <稿子.md>                           # 稿子 7 项检查
python3 flow.py check <成片.mp4> [--at 0.5,12.5,86]       # 时长/分辨率 + 抽帧
# 分页与成片（脚本）
python3 scripts/build_deck.py --shots shots.json --out <期>/deck --frames <期>/frames [--no-shot] [--allow-unconfirmed]
python3 scripts/make_video.py --frames <期>/frames --audio voice.wav --out final.mp4 [--subs s.srt] [--bgm b.m4a] [--durations 3,4,5]
```

## 每轮结尾贴一条

```
选题 ✓ ─ 稿 ✓ ─ 分镜 ○ ─ 成片 ○ ─ 复盘 ○
下一步你只需做一件事：___
```

只写一件事，并且给出可以直接照抄的回复。

## 细节在哪

- `references/00-intake.md` 开期、物料、头像/配音开关、原片规格
- `references/01-topic.md` 选题口径（打分可接 dh-topic-flow）
- `references/02-script.md` 稿子怎么改、TTS 适配
- `references/03-deck.md` 分镜怎么排、shots.json 与十三种页型
- `references/04-produce.md` 成片怎么合（含长片、字幕、BGM、打码、抽帧）
- `references/05-review.md` 台账与复盘节奏
- `references/06-risk-limits.md` 风控与合规（硬约束）
- `references/07-style-lock.md` 风格锁与改版边界
- `references/08-design.md` 视觉与动态规范

**配置两层别混淆**：`.flow/config.json` 是脚本运行时配置（`init` 生成、含本机路径、不入库，模板见 `.flow/config.example.json`）；`references/00-config.md` 是给人/Agent 看的配置说明与全流程硬值规范（颜色、坐标、编码、工具链）。换机器只重跑 `init`，改风格/硬值看 `00-config.md`。

**成片合成的边界**：本包自带 `make_video.py` 做"分页帧+配音+字幕+BGM"的最小可用成片；人像画中画、胶囊字幕、顶部进度条、录屏打码等高级合成，按 `04-produce.md` 的 ffmpeg 规范在每期工程目录现场生成脚本（素材与坐标每期不同，不适合写死进通用脚本）。
