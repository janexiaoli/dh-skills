# dh-content-flow

> 数字人口播 / 知识讲解视频的**全流程工作流 Skill**：选题 → 口播稿 → 分页分镜 → 成片合成 → 复盘台账。
> 一句话启动，Agent 自动推进；内置暖米知识博主视觉模板、稿子质检闸门、分镜渲染与最小成片脚本。

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](requirements.txt)
[![deps](https://img.shields.io/badge/dependencies-stdlib%20only-success.svg)](requirements.txt)

这是一个给 **AI Agent（豆包 / Claude Code / Cursor 等支持 Skill 的客户端）** 用的技能包，也可以把里面的脚本当普通命令行工具直接用。**核心脚本只用 Python 标准库，无需 `pip install` 任何第三方包。**

---

## 这是什么 / 不是什么

**是**：一套可复用的口播视频生产管线 + 一套经过实战打磨的方法论（选题打分、去 AI 味口播稿、13 种分页页型、视觉风格锁、风控合规、复盘台账），以及能把"分镜 JSON + 配音"变成 mp4 的本地脚本。

**不是**：

- 不是通用视频剪辑软件（不做时间线拖拽、不做花哨转场）；
- 不是自动批量抓取 / 搬运工具；
- 不代你发布到任何平台（做到成片或草稿为止）；
- 不绑定任何特定的 TTS / 数字人 / 剪辑 SaaS——这些都可以替换。

---

## 环境要求

| 依赖 | 必需性 | 说明 |
|---|---|---|
| Python 3.9+ | 必需 | 跑 `flow.py` / `build_deck.py` / `lint_script.py` / `make_video.py`，**仅标准库** |
| ffmpeg（含 libx264、libass） | 必需 | 成片合成、抽帧、字幕烧录。`flow.py init` 会自动体检 |
| Chrome / Chromium | 可选 | `build_deck.py` 把分页 HTML 逐页截图成 PNG；没有就加 `--no-shot` 只出 HTML |
| 中文字体 | 可选但强烈建议 | 防止截图 / 烧录字幕出现方块：macOS 自带苹方；Windows 用微软雅黑；Linux 装 `fonts-noto-cjk`（Noto Sans CJK / 思源黑体） |

各平台安装 ffmpeg：

```bash
# macOS（Homebrew）
brew install ffmpeg

# Windows（winget，或从 ffmpeg.org 下载并加入 PATH）
winget install Gyan.FFmpeg

# Linux（Debian/Ubuntu）
sudo apt update && sudo apt install ffmpeg fonts-noto-cjk
```

> 注意：某些 App 内置的精简版 ffmpeg 可能缺 `libx264` / `libass`，或在多路 overlay 长链上出帧错乱。**优先用系统包管理器装的标准 ffmpeg**。自检：
> `ffmpeg -encoders | grep libx264` 与 `ffmpeg -filters | grep subtitles` 都要有输出。

---

## 安装

本 skill 是公开仓库 [`janexiaoli/dh-skills`](https://github.com/janexiaoli/dh-skills) 里的一个子目录（同一 monorepo 还有配套选题 skill `dh-topic-flow`）。它是给 **AI Agent 客户端**用的技能包，判断标志是文件夹里有 `SKILL.md`。把整个 `dh-content-flow/` 文件夹放进客户端的 **skills 目录**即可，最终要能看到 `<skills目录>/dh-content-flow/SKILL.md`。

**各客户端 skills 目录（按你的客户端选一个）：**

| 客户端 | 个人 skills 目录 |
|---|---|
| Claude Code（官方标准，最稳） | macOS/Linux：`~/.claude/skills/`；Windows：`%USERPROFILE%\.claude\skills\` |
| 豆包桌面端 | macOS：`~/Library/Application Support/Doubao/Default/.doubao/agent_mode/workspace/.user_skills/`；Windows 在 `%APPDATA%\Doubao\...` 下对应位置（版本不同时，在客户端设置里搜“技能/skills”，或在应用支持目录找 `.user_skills`） |
| 其他支持 Agent Skills 的客户端（Cursor 等） | 查该客户端文档的 “skills 目录”，把含 `SKILL.md` 的文件夹放进去；找不到就用下面的“网页版”方式 |

**命令行安装（macOS/Linux，先建目录再复制，避免目标不存在报错）：**

```bash
git clone https://github.com/janexiaoli/dh-skills.git
mkdir -p ~/.claude/skills
cp -R dh-skills/dh-content-flow dh-skills/dh-topic-flow ~/.claude/skills/
ls ~/.claude/skills/dh-content-flow/SKILL.md   # 能打印出路径即装好
```

Windows PowerShell：

```powershell
git clone https://github.com/janexiaoli/dh-skills.git
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.claude\skills" | Out-Null
Copy-Item -Recurse -Force dh-skills\dh-content-flow, dh-skills\dh-topic-flow "$env:USERPROFILE\.claude\skills\"
```

**只有对话框、没有 skills 目录的 AI（网页版）**：把整个 `dh-skills` 文件夹（或下载的 ZIP）上传/拖进对话，然后说：“读 `dh-content-flow/SKILL.md`，以后做口播视频按这个文件的流程执行，需要细节就读同目录 `references/` 下的文件。”

也可以在 GitHub 仓库页点绿色 `Code → Download ZIP`，解压后只取 `dh-content-flow/` 目录；或不依赖任何 Agent，直接在命令行用 `scripts/` 下的脚本。

---

## 5 分钟最小验证（零素材，先确认能跑通）

下面用自带的 `examples/` 跑完整条"稿子 → 分镜图 → 成片"链路，**不需要初始化、不需要素材库、不需要真人出镜**。

```bash
cd dh-content-flow
mkdir -p /tmp/dh_demo

# 1) 校验示例口播稿（期望看到 [PASS] 与 exit 0）
python3 scripts/lint_script.py examples/script.example.md

# 2) 渲染 4 页分镜 HTML 并用 Chrome 截图（无 Chrome 加 --no-shot）
python3 scripts/build_deck.py --shots examples/shots.example.json \
  --out /tmp/dh_demo/deck --frames /tmp/dh_demo/frames

# 3) 造一段 12 秒测试音频（蜂鸣音，只为验证合成链路；有自己的配音 wav/mp3 可跳过这步）
ffmpeg -y -f lavfi -i "sine=frequency=440:duration=12" -ar 44100 -ac 2 /tmp/dh_demo/voice.wav

# 4) 合成最小成片：4 页均分 12 秒（可选 --subs 字幕 / --bgm 背景音乐）
python3 scripts/make_video.py --frames /tmp/dh_demo/frames \
  --audio /tmp/dh_demo/voice.wav --out /tmp/dh_demo/demo.mp4

# 5) 抽帧肉眼核验（在 1.5s / 4.5s / 9s 各抽一帧）
ffmpeg -y -i /tmp/dh_demo/demo.mp4 -ss 1.5 -frames:v 1 /tmp/dh_demo/f1.png
ffmpeg -y -i /tmp/dh_demo/demo.mp4 -ss 4.5 -frames:v 1 /tmp/dh_demo/f2.png
```

打开 `/tmp/dh_demo/demo.mp4` 与 `f1.png` / `f2.png`：应看到暖米风格分页、红圈标注、底部字幕（若加了 `--subs`）。这一步通过，说明环境与脚本都正常。

> Windows 下把 `/tmp/dh_demo` 换成 `%TEMP%\dh_demo`，建议用 PowerShell 或 Git Bash 执行；`make_video.py` 已对字幕文件路径做了跨平台转义处理。

---

## 正式开工（完整流程）

```bash
# 1. 初始化：生成 .flow/config.json（本机路径 / ffmpeg / 画布），并做环境体检
python3 flow.py init
#    也可显式指定：python3 flow.py init --vault ~/MyVault --episodes-dir ~/MyVault/episodes

# 2. 首次确认三件事（有没有真人原片 / 喜欢的风格截图 / 目标人群），问完落标记
python3 flow.py onboard
python3 flow.py onboard --done

# 3. 开一期（自动建期目录 + 口播稿骨架 + manifest）
python3 flow.py new 1 "每天10分钟复盘"

# 4. 写稿后质检（7 项：句长 / 书面腔 / AI 腔 / 重复开头 / 结构 / 钩子 / 篇幅）
python3 flow.py lint <期目录>/script/口播稿.md

# 5. 分镜：按 references/03-deck.md 写 shots.json，渲染 HTML + 截图
python3 scripts/build_deck.py --shots <期目录>/deck/shots.json \
  --out <期目录>/deck --frames <期目录>/frames

# 6. 收配音 / 真人原片
python3 flow.py voice 1 <配音.wav 或 原片.mp4>

# 7. 合成成片（最小可用版；高级合成见 references/04-produce.md）
python3 scripts/make_video.py --frames <期目录>/frames \
  --audio <期目录>/voice/voice.wav --subs <期目录>/voice/subs.srt \
  --bgm <bgm.m4a> --out <期目录>/final/final.mp4

# 8. 核验：时长 / 分辨率 + 抽帧
python3 flow.py check <期目录>/final/final.mp4 --at 0.5,12.5,86
```

在支持 Skill 的 Agent 里，你只需说「**做一期**」并回答"人群是谁"，Agent 会按 `SKILL.md` 自动推进这 5 步（选题 → 稿 → 分镜 → 成片 → 复盘），每轮结尾给一条进度条和"下一步只需做的一件事"。

---

## 命令速查

`flow.py` 共 12 个子命令：

| 命令 | 作用 |
|---|---|
| `init` | 初始化 `.flow/config.json`、建目录、体检 ffmpeg |
| `onboard [--done]` | 首次三件事确认 / 落标记 |
| `new <期号> "<选题>"` | 建期目录 + 稿骨架 + manifest |
| `status <期号>` | 查看 8 格物料完成度 |
| `intake <期号>` | 开工闸门：选题 / 风格 / 语音不齐则拦截 |
| `mode <期号> --avatar yes\|no --voice real\|tts` | 记录人像与配音形态 |
| `confirm <期号> --style <json> \| --inherit` | 确认 / 沿用风格 |
| `voice <期号> <文件>` | 收配音或真人原片进 `voice/` |
| `policy [first-only\|every-episode]` | 风格确认策略（仅首期 / 每期） |
| `stage <期号> "<阶段>"` | 登记当前阶段 |
| `lint <稿子.md>` | 口播稿 7 项质检 |
| `check <成片.mp4> [--at t1,t2]` | 时长 / 分辨率校验 + 抽帧 |

独立脚本：`scripts/build_deck.py`（分镜渲染）、`scripts/make_video.py`（最小成片）、`scripts/lint_script.py`（被 `flow.py lint` 调用）。

---

## 配置与目录结构

**两层配置别混淆：**

- `.flow/config.json`：**脚本运行时**配置，`init` 生成，含本机绝对路径、ffmpeg 路径、画布、时长上限、onboarded 标记。**已被 `.gitignore` 忽略，不会提交**；模板是 `.flow/config.example.json`。
- `references/00-config.md`：给人 / Agent 看的**配置说明 + 全流程硬值规范**（视觉 tokens、人像窗坐标、编码、BGM 混音参数、工具链）。改风格 / 硬值看这里；换机器只重跑 `init`。

```
dh-content-flow/
├── SKILL.md                  # Agent 入口（Agent 先读这个）
├── README.md                 # 本文件
├── LICENSE                   # MIT
├── requirements.txt          # 依赖说明（核心脚本零第三方依赖）
├── .gitignore
├── flow.py                   # 状态机 / 闸门 / init / check（12 子命令）
├── .flow/
│   └── config.example.json   # 配置模板（复制为 config.json，后者不入库）
├── scripts/
│   ├── build_deck.py         # shots.json → 分页 HTML + Chrome 截图
│   ├── lint_script.py        # 口播稿 7 项检查
│   └── make_video.py         # 帧 + 配音 + 字幕 + BGM → mp4
├── assets/deck/
│   ├── template.html         # 分页模板（纯 CSS，无外部资源 / 无隐私）
│   └── style.default.json    # 默认暖米风格 tokens
├── examples/
│   ├── script.example.md      # 130 字示例稿
│   └── shots.example.json     # 4 页示例分镜
└── references/               # 00~08 详细规范（配置/选题/稿/分镜/成片/复盘/风控/风格/视觉）
```

---

## 成片合成的边界（重要）

- **本包自带的 `make_video.py`** 提供"分页静帧 + 配音 + 可选 SRT 字幕 + 可选 BGM"的**最小可用成片**，零依赖、跨平台，适合无头像纯 PPT 版和快速验证。
- **人像画中画、胶囊字幕、顶部进度条、录屏打码、多段混音侧链**等高级合成，素材坐标与时间轴每期都不同，不适合写死进通用脚本。`references/04-produce.md` 给了经过实战验证的 ffmpeg 规范（双档人像窗、BGM 侧链闪避 + 限幅、长链 overlay 避坑、抽帧核验方法），Agent 会在**每期自己的 `_work/` 目录**现场生成对应脚本，不依赖任何作者的历史工程。
- 默认分页模板按 **1920×1080 横屏**设计；竖屏 9:16 封面与短视频的几何适配见 `references/03-deck.md` / `08-design.md`。

---

## 与 dh-topic-flow 的关系

选题打分可接姊妹 Skill **dh-topic-flow**（人群 → 候选选题 → 角度打分 → 标题）。**没有装它也完全能用**：`references/01-topic.md` 里给了可手算的打分口径，Agent 会直接按口径出 3 个角度。

---

## 适合 / 不适合

**适合**：做系列化知识口播 / 干货讲解 / 产品与方法论分享的个人创作者、运营、小团队；想要"风格统一、流程可复用、每期末尾能复盘沉淀"的人。

**不适合**：需要复杂多轨剪辑、特效转场、批量矩阵搬运、自动发布的场景——那些请用专业剪辑软件或矩阵工具。也不适合完全不想碰命令行、不愿装 Python / ffmpeg 的纯小白：本 skill 是给 AI Agent + 命令行用的工作流，不是点一下就出片的一键工具，这类需求建议先用现成数字人 SaaS 或剪映模板。

---

## 常见问题

**Q：没有 Obsidian 能用吗？**
能。Obsidian 只是可选的知识库归档方式。把 `VAULT` 换成任意文件夹，台账用一个 md 或 csv 即可，`flow.py` 不依赖 Obsidian。

**Q：没有真人出镜 / 没有数字人怎么办？**
做无头像纯分页版（`mode --avatar no`），或用"照片 + TTS 配音"。`make_video.py` 不要求人像。

**Q：没有 TTS / 配音怎么办？**
配音是外部环节，skill 不绑定任何 TTS，三选一即可；导出 wav/mp3 后 `flow.py voice <期号> <文件>`（或直接给 `make_video.py --audio`），也可以自己录音。

1. **零安装·系统自带（macOS，适合先跑通）**：系统自带中文女声 `Tingting`（婷婷），可直接合成并转 wav（已在 macOS 实测）：

   ```bash
   say -v Tingting -o /tmp/voice.aiff "这里放定稿口播稿"
   ffmpeg -y -i /tmp/voice.aiff -ar 44100 -ac 2 /tmp/voice.wav
   ```

   想看更多中文语音：`say -v '?' | grep -i zh`。注意列表里带括号的完整名称（如 `Eddy (中文（中国大陆）)`）要**整体加引号**使用，只写短名 `Eddy` 可能合成出空音频。系统语音偏机械，适合验证链路；正式成片建议用下面第 2、3 种更自然的声音。Windows 可用系统朗读，或用剪映的“文本朗读”导出音频。
2. **免费·音质好·跨平台**：`pip install edge-tts` 后执行 `edge-tts --voice zh-CN-XiaoxiaoNeural --text "这里放定稿口播稿" --write-media /tmp/voice.mp3`（`edge-tts --list-voices` 看全部声音；edge-tts 是外部工具、不是本 skill 的依赖，核心脚本仍零第三方包）。
3. **图形界面·最省事**：剪映 / 豆包 / 任意配音工具里把稿子“文本朗读”导出音频，或直接用手机录一段口播。

**Q：`build_deck.py` 找不到 Chrome？**
用 `--chrome "/path/to/Chrome"` 指定，或设环境变量 `CHROME_BIN`；也可以加 `--no-shot` 只生成 HTML，自行用浏览器打开截图。

**Q：截图或字幕里中文变成方块？**
安装中文字体（见「环境要求」），Linux 推荐 `fonts-noto-cjk`。

**Q：会把我的内容上传到哪里吗？**
所有脚本纯本地运行、不联网、不上传任何素材。只有你主动调用的 TTS / ASR / 发布等外部工具才会联网，且由你自己选择和授权。

---

## 许可证

[MIT](LICENSE) © 2026 janexiaoli（可在 LICENSE 中替换为你的名字）。

方法论参考了公开的口播内容生产经验（如 [Oil 的内容生产流程](https://www.notion.so/) 等），并在实战中持续迭代；欢迎 Issue / PR 一起把它做得更通用。
