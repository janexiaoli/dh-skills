# dh-skills · 小红书 / 知识口播视频流水线（两个 skill）

把「想讲什么」到「一条能发的片子」拆成两段：**选题**和**制作**。两段之间只传一个文件，不靠人搬运。

在十几期真实视频里打磨出来的流程，不是教程，是可以直接装到你自己的 AI 里跑的说明书。核心脚本**纯 Python 标准库、零第三方依赖**。

---

## 怎么拿到手（三种，选一种）

**① 不会命令行 —— 下载 ZIP**

打开仓库页 → 右上绿色 `Code` 按钮 → `Download ZIP`。解压得到一个 `dh-skills-main` 文件夹，里面就是两个 skill 目录。

直链（浏览器地址栏粘贴即可开始下载）：
`https://github.com/janexiaoli/dh-skills/archive/refs/heads/main.zip`

只要制作 skill：解压后进 `dh-content-flow/` 目录单独拿走即可。

**② 会用命令行 —— clone**

```bash
git clone https://github.com/janexiaoli/dh-skills.git
```

**③ 只要某一个文件**

点进对应文件 → 右上 `Raw` 按钮 / `Download raw file`，直接存成原格式（`.md`、`.py` 都行）。

> 手机上也能下载，但脚本要在电脑上跑（需要 Python + ffmpeg）。

---

## 它解决什么问题

做口播视频最费时间的三件事，都不在剪辑软件里：

| 常见卡点 | 这个 skill 怎么解 |
|---|---|
| 「不知道下期讲什么」，靠灵感 | 用一个人群展开 12 个候选 → 3 个角度 → 打分，给结论而不是给建议 |
| 「每期都从零开始」，风格每次都飘 | 风格一次性确认成 `style.json`，之后每期沿用，不另起一套 |
| 「稿子定了才发现画面不对」，整条重做 | 稿 → 分镜 → 成片的顺序固定，**缺料不许往下走**，把返工挡在前面 |
| 「不会剪辑」 | 你只负责说清讲给谁、点头过稿；画面、字幕、合成由流程做 |

核心是一句话：**流程会拦住你**。缺选题、缺风格、缺语音，它不让你出分镜，也不让你合成。被拦一次，比返工六页便宜。

---

## 适合什么样的人

- **想做小红书 / 抖音 / 视频号 / B 站知识口播、但不会剪辑的人** —— 手上只有一台电脑和一个想法，不想先花两周学剪映。
- **已经在做、但每期都靠灵感、风格不稳的博主** —— 想把自己的流程固定下来，攒成一个系列。
- **做知识类 / 职场类 / 干货类内容的个人** —— 有真实的经历和观点，缺的是把它变成 30–40 秒片子的工序（也支持 ≥60s 操作演示长片）。
- **卖课、卖服务、做个人 IP 的人** —— 需要持续产出，但没预算请剪辑。

**不适合**：

- 想要一条龙自动发布、自动涨粉的 —— 这套只管做到成片，**不代点发布**。
- 想做纯 AI 数字人（照片生成口型）的 —— 这里的人像用你自己的真实原片，或你自己的数字人工具导出。
- 想做剧情 / 短剧 / 多机位拍摄的 —— 这套是单人对着镜头讲一件事的形态，分页画面 + 人像窗。
- 完全不想碰命令行、也不愿装 Python / ffmpeg 的纯小白 —— 这套需要你会复制粘贴命令、装两个系统工具、把文件夹放进 skills 目录；只想点按钮出片的话，先用现成数字人 SaaS 或剪映模板更合适。

---

## 用在什么场景

| 场景 | 怎么用 |
|---|---|
| 每周要发 2–3 条，不想每次从零 | 每期一句话开期，流程跑完给成片 |
| 手上有个话题，但不确定值不值得拍 | 先跑选题段，打分告诉你拍 / 改 / 弃 |
| 想固定一套视觉，做成系列 | 首期确认一次风格，之后每期沿用 |
| 已有稿子，只缺画面 | 直接进制作段，跳过选题 |
| 某一段不满意，要局部重做 | 指一段，只改那一段，其余不动 |

---

## 怎么用（四步）

**1. 装到你的 AI 客户端**

skill 的标志是文件夹里有 `SKILL.md`。把 `dh-content-flow/`、`dh-topic-flow/` 两个文件夹放进客户端的 **skills 目录**（不同客户端位置不同）：

- **Claude Code**（官方个人技能目录）：macOS/Linux `~/.claude/skills/`，Windows `%USERPROFILE%\.claude\skills\`
- **豆包桌面端**：macOS `~/Library/Application Support/Doubao/Default/.doubao/agent_mode/workspace/.user_skills/`（以客户端实际版本为准）
- **其他客户端（Cursor 等）**：查其文档的 skills 目录；找不到就用下面的网页版方式

```bash
git clone https://github.com/janexiaoli/dh-skills.git
mkdir -p ~/.claude/skills   # 目录已存在会跳过；Windows PowerShell 用 New-Item -Force
cp -R dh-skills/dh-content-flow dh-skills/dh-topic-flow ~/.claude/skills/
ls ~/.claude/skills/dh-content-flow/SKILL.md   # 能看到文件即装好
```

只有一个对话框、没有 skills 目录的 AI（网页版）：把整个 `dh-skills` 文件夹（或 ZIP）上传，然后说一句

> 读 `dh-skills/dh-topic-flow/SKILL.md` 和 `dh-skills/dh-content-flow/SKILL.md`，以后做口播视频按这两个文件里的流程执行，需要细节就读同目录 `references/` 下的文件。

**2. 第一次装完：初始化 + 三件事（只做一次）**

```bash
cd dh-content-flow
python3 flow.py init          # 生成本机配置 .flow/config.json，并体检 ffmpeg/ffprobe
python3 flow.py onboard       # 问三件事：有没有真人原片 / 喜欢的风格 / 目标人群
python3 flow.py onboard --done
```

1. **有没有人像口播原片**：本人对着镜头讲话的视频。没有就做无头像版（纯分页 + 字幕 + BGM）。
2. **PPT 风格**：要一张截图（往期任意一页、别人的 PPT、你收藏的封面都行），照着读配色和版式；不想给就用默认暖米风格。
3. **人群**：这个**每期开期都要问**，不写死。

**3. 5 分钟最小验证（零素材，先确认能跑通）**

```bash
cd dh-content-flow
python3 scripts/lint_script.py examples/script.example.md
python3 scripts/build_deck.py --shots examples/shots.example.json \
  --out /tmp/dh_demo/deck --frames /tmp/dh_demo/frames
ffmpeg -y -f lavfi -i "sine=frequency=440:duration=12" -ar 44100 -ac 2 /tmp/dh_demo/voice.wav
python3 scripts/make_video.py --frames /tmp/dh_demo/frames \
  --audio /tmp/dh_demo/voice.wav --out /tmp/dh_demo/demo.mp4
```

能播放 `/tmp/dh_demo/demo.mp4`，就说明环境和脚本都正常。完整说明（含 Windows / Linux、字幕、BGM、高级合成）见 `dh-content-flow/README.md`。

**4. 日常就一句话**

| 你说 | 它做什么 |
|---|---|
| 「**做一期**，人群是 25–35 岁打工人，年底要交汇报」 | 开期 → 3 个角度 → 你选 → 稿 → 分页分镜 → 成片 |
| 「不知道下期发什么，人群是…」 | 12 个候选 + 打分 + 3 版标题 |
| 「这期做纯 PPT 版，不要头像」 | 跳过人像，分镜 + 字幕 + BGM 出片 |
| 「第 3 句改短」 / 「第 4 页换图」 | 只动点名的那一处 |

**默认值**：有头像、沿用上期风格、6 页、30–40 秒、声音你自己录；也支持无头像纯 PPT 版和 ≥60s 操作演示长片。开期只反问一句——人群是谁。

---

## 你要点头的地方（只有 4 个）

1. **选题角度**（3 个里选 1 个）
2. **PPT 风格**（只一次，之后沿用）
3. **头像 / 配音**（有头像还是纯 PPT；你录还是机器配音）
4. **口播稿**（回「过」或「第 N 句改」）

其余不确认：分镜每页怎么排、字幕怎么断句、BGM 多大声——这些是写死的规范，要改你单独指。

---

## 两个 skill 的分工

| 目录 | 管什么 | 交什么 |
|---|---|---|
| `dh-topic-flow/` | 选题：人群 → 六格 12 候选 → 2–3 角度 → 打分 → 六要素包装 | `选题_*.md` |
| `dh-content-flow/` | 制作：收料 → 稿 → 分镜 → 成片 → 复盘 | 成片 + 封面 + 抽帧核验记录 + 台账一行 |

仓库是 monorepo，入口只有一个：**制作段开工时会自己读选题文件**，不用复制粘贴。

---

## 依赖

| 必需 | 说明 |
|---|---|
| `python3`（3.9+） | 脚本全是标准库，无第三方包 |
| `ffmpeg`（含 libx264、libass） | 合成、转码、抽帧、烧字幕；`flow.py init` 会自动体检。macOS `brew install ffmpeg`、Windows `winget install Gyan.FFmpeg`、Linux `sudo apt install ffmpeg fonts-noto-cjk` |
| UTF-8 中文环境 | 稿子、截图、字幕都用中文 |

| 可选 | 用于 |
|---|---|
| Chrome / Chromium（headless） | 把 HTML 分镜截成 1920×1080 背景帧；没有可加 `--no-shot` 只出 HTML |
| 中文字体 | 防止截图 / 烧录字幕出现方块：macOS 自带苹方、Windows 用微软雅黑、Linux 装 Noto Sans CJK / 思源黑体 |
| 任意 TTS 能力 | 生成定稿语音；没有就自己录 |

---

## 硬边界（写进 skill 的，不是建议）

- 不代点「发布」，只做到成片或草稿。
- 不做批量抓取、不自动点赞收藏关注。
- 改版只动被点名的那一段，其余画面和音频一律不动。
- 不磨皮、不柔化人像，不擅自换素材。
- 没有你一句「就这个」的确认，不许出分镜。

---

## 目录

```
dh-topic-flow/
  SKILL.md                 入口：4 步 + 3 条硬值
  references/00-distill.md 蒸馏对照表（原文 → 保留/降级/丢弃）
  references/01–06.md      人群、灵感来源、打分、包装、出处、视频交接
  scripts/topic_score.py   五维加权打分（支持 --help）
  examples/candidates.example.json  可直接跑通的打分示例

dh-content-flow/
  SKILL.md                 Agent 入口：5 步 + 硬规则
  README.md                人看的完整使用文档（5 分钟验证、命令速查、FAQ）
  flow.py                  状态机 / 闸门 / init / check，共 12 个子命令
  requirements.txt         依赖说明（核心脚本零第三方依赖）
  LICENSE                  MIT
  CHANGELOG.md             版本更新记录
  .gitignore
  .flow/config.example.json 配置模板（运行时 .flow/config.json 不入库）
  references/00-config.md  配置说明 + 全流程硬值规范（运行时以 .flow/config.json 为准）
  references/00-intake.md   首次使用、开工闸门、头像/配音开关、原片规格
  references/01–08.md       选题、稿子、分镜、成片、复盘、风控、风格锁、视觉规范
  scripts/build_deck.py    shots.json → 分页 HTML + Chrome 截图，带闸门
  scripts/lint_script.py   口播稿 7 项检查
  scripts/make_video.py    帧 + 配音 + 字幕 + BGM → mp4（最小成片，零依赖）
  examples/                零素材示例稿 + 4 页示例分镜
  assets/deck/             模板 template.html 与默认风格 style.default.json
```

---

## 配置说明（公开使用前必读）

- 首次跑 `python3 flow.py init` 会自动生成 `.flow/config.json`（本机素材库 / 工程目录 / ffmpeg 路径 / 画布等）并做环境体检。该文件含本机信息，已被 `.gitignore` 忽略、**不会提交**；模板见 `.flow/config.example.json`。
- `references/00-config.md` 是给人 / Agent 看的**规范说明**（颜色、人像窗坐标、编码、BGM 混音参数等硬值）；脚本运行时只读 `.flow/config.json`。换机器 / 换素材库，重跑一次 `init` 即可，不用手改文档。
- 本仓库采用 [MIT 许可证](LICENSE)（根目录 `LICENSE`）；`dh-content-flow/` 子目录也带一份相同的 `LICENSE`，方便把该 skill 单独拷走分发。
