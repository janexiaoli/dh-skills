# 00 配置与硬值规范

这份文件是**给人 / Agent 看的配置说明 + 全流程硬值规范**（视觉 tokens、成片参数、工具链、交付）。
脚本运行时真正读取的是另一个文件：

- **`.flow/config.json`**：`python3 flow.py init` 自动生成，存本机绝对路径、ffmpeg 路径、画布、时长上限、onboarded 标记等；**不入库**（已在 `.gitignore`），模板见 `.flow/config.example.json`。`flow.py` 只认它。
- 本文件里的**路径类字段**（素材库、工程目录、锚点）是给 Agent 的目录约定，实际以 `.flow/config.json` 为准；**颜色 / 坐标 / 编码 / 字幕 / 封面等硬值**是默认规范，可按你的风格改，改一处、全流程跟着变。

> 换机器 / 换库：重跑一次 `python3 flow.py init` 即可，不用手改本文件。

---

## 首次配置（四件事）

1. 跑 `python3 flow.py init`（可带 `--vault "<你的素材库>" --episodes-dir "<你的工程目录>/episodes"`；不带则用 `~/dh-content-flow`）。脚本会自动建目录、探测 ffmpeg/ffprobe 并做环境体检，把结果写进 `.flow/config.json`。
2. 按你的目录改第 1 节的 `VAULT / RAW_VOICE_DIR / FINAL_DIR / BGM_FILE / LEDGER`（这些是 Agent 归档约定；没有 Obsidian 也没关系，任意文件夹 / 任意台账 md 都行）。
3. 第 3 节两个 `STYLE_ANCHOR_*` 你还没有首期文件 → **留空**，降级用 `assets/deck/style.default.json` 当锚点（见 `07-style-lock.md`），不要伪造路径。
4. ffmpeg 用系统包管理器装的**完整版**（含 libx264、libass）：`which ffmpeg` 能找到即可；也可用环境变量 `FFMPEG_BIN` / `FFPROBE_BIN` 显式指定。

其余硬值（画布、人像窗、字幕颜色）可先照抄，跑通第一期后再按喜好调。

---

## 1. 素材库（可选 Obsidian，任意目录均可）

| 项 | 值（占位，换成你自己的） |
|---|---|
| `VAULT` | `<你的素材库根目录>`（如 `~/Documents/MyContentVault`） |
| `RAW_VOICE_DIR` | `<VAULT>/口播原片` |
| `FINAL_DIR` | `<VAULT>/成片` |
| `BGM_FILE` | `<VAULT>/音频/bgm.m4a`（唯一 BGM；人声样片不要当 BGM） |
| `LEDGER` | `<VAULT>/数字人口播台账.md`（没有就新建一个 md/csv） |

命名规则：`YYYY.MM.DD + 用途`，与你自己库内现有文件保持一致即可（例：`2026.01.15成片.mp4`、`2026.01.15横屏封面.png`，日期按实际替换）。

## 2. 工程目录（中间件不放素材库）

| 项 | 值 |
|---|---|
| `PROJECT_DIR` | `<你的工程根目录>`（每期一个子目录，建议按日期/主题归档） |
| `EPISODES_DIR` | `<PROJECT_DIR>/episodes`（`flow.py new` 建期目录的位置，默认 `<VAULT>/episodes`） |
| 每期工作目录 | `<EPISODES_DIR>/<YYYYMMDD>_第NN期_<主题>/`，内含 `script/ deck/ frames/ voice/ final/ frames_check/` |

**不依赖任何作者历史工程**：本 skill 自带 `flow.py`、`scripts/build_deck.py`、`scripts/lint_script.py`、`scripts/make_video.py` 作为基础工具。人像画中画、胶囊字幕、顶部进度条、录屏打码等高级合成脚本，由 Agent 按 `04-produce.md` 的 ffmpeg 规范在**每期自己的 `_work/` 目录**里现场生成并留副本（如 `assemble.py` / `render_subs.py` / `mix.py` / `make_progress.py`），以本期实际脚本名为准，不照搬任何旧期文件名。

## 3. 风格锚点

| 项 | 值 |
|---|---|
| `STYLE_ANCHOR_DECK` | `<你的首期分页 HTML>`（没有则留空） |
| `STYLE_ANCHOR_VIDEO` | `<你的首期最终成片 mp4>`（没有则留空） |
| `STYLE_PROFILE` | `assets/deck/style.default.json`（分页脚本读的默认 tokens；用户上传参考截图时另存一份本期 `style.json`） |

风格校验只认这两个文件；找不到就降级到默认 tokens 并说明，不许凭"差不多"开工。

## 4. 视觉 tokens（默认暖米知识博主风，见 `08-design.md`）

| token | 值 |
|---|---|
| 页面底 | `#F7F4EC`（暖米；同族旧值 `#F5F0E4` / `#F6F1E4` 可沿用） |
| 点阵 | `#E7DFCB`，间距 26（`dot_size:0` = 无纹理） |
| 卡片底 | `#FFFDF8` |
| 卡片边框 | `#DCD4C0` |
| 墨黑（主文字） | `#22201C` |
| 次灰 | `#7B7567` |
| 珊瑚红（唯一主强调） | `#BE4A34`（同族旧值 `#C64B32`） |
| 学院蓝（结构 / 数字） | `#1E3A6E`（同族旧值 `#24406E`） |
| 鼠尾草绿（辅助标签） | `#6E8B74` |
| 琥珀棕（辅助标签） | `#B08A4A` |
| 暖黄（慎用，仅点睛） | `#F6C945` |
| 分隔线 | `#CFC9B6` |
| 圆角 / 页边距 | `18` / `88` |
| 人像区锚点（双档） | big 竖框 `x=1436,y=188,396×704`；small 圆窗 `1664,716,⌀168`（圆环 180，锚点 `1658,710`）。分镜 `build_deck.py` 与成片合成必须用同一套值 |
| 字幕安全区 | `sub_h=100`（`subbar:1` 才画深色胶囊占位） |
| 内容区 | `content_top=194`（章节胶囊条底约 174，留 20px 呼吸）；big 档宽 = `1436 - pad - 36`，small 档宽 = `1664 - pad - 40`、底 = `min(1080-sub_h, 716-24)`；统一留 44 脚注余量 |

字体（跨平台回退，缺字体会自动落到下一档；Linux 建议装 Noto Sans CJK / 思源黑体）：

- 中文/正文：`"Plus Jakarta Sans","PingFang SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans CJK SC","Source Han Sans SC","WenQuanYi Micro Hei",sans-serif`
- 数字/代码：`"JetBrains Mono","SF Mono",ui-monospace,"Cascadia Code",Consolas,monospace`

## 5. 成片硬值

| 项 | 值 |
|---|---|
| 画布 / 成片 | 默认横屏 `1920×1080`、`30fps`、H.264 + AAC 44100Hz stereo；竖屏封面/短视频用 `1080×1920` |
| 编码器 | **默认 `libx264`（跨平台通用，CRF 20 左右、`-pix_fmt yuv420p`、`-movflags +faststart`）**；macOS 可选用 `h264_videotoolbox` 硬件加速（需 ffmpeg 支持），Windows/Linux 用 libx264。不要用某些 App 内置的精简 ffmpeg（可能无 libx264/libass） |
| 单期时长 | 短视频目标 `30–40s`（约 120–160 字）；**≥60s 操作演示/长片不受此限**。时长不是主因，判据是"人均观看时长 / 总时长 ≥ 35%"，阈值要用你自己账号前几期数据校准，不要直接套用文件里的虚构示例值（见 `05-review.md`） |
| 人像档位 | 双档，build 与合成两处判定必须一致：`type ∈ (hero,endcap,recap)` 走 **big**，其余走 **small** |
| big 档（hero / endcap / recap） | `x=1436,y=188`，`396×704` 竖屏圆角矩形画中画（圆角 26）；遮罩 `_mask_vr.png`；竖屏源流 `scale=396:704`，不 crop、不切头、不加圆环 |
| small 档（其余页） | `x=1664,y=716`，直径 `168` 圆窗；圆环 `180`（锚点 `1658,710`）；遮罩 `_mask360.png`；`crop=1080:1080:0:120, scale=168:168`（取画上移保头顶） |
| 人像叠层起点 | **0 秒**（延迟会导致开头露出占位头像） |
| 人像处理 | 原片视频流直连；**不磨皮、不柔化、不变形、不加防抖**；竖屏源流无法整屏铺满真人（切头/切身），接受分栏/画中画 |
| BGM 混音 | BGM `volume=0.18` + 首尾淡入淡出（淡入 2s、淡出 1s）；人声侧链压缩 `sidechaincompress=threshold=0.08:ratio=2:attack=25:release=600:knee=3:makeup=1` 自动闪避；`amix=inputs=2:duration=first:normalize=0` 后 `alimiter=limit=0.707:level=0:attack=5:release=50`；响度目标 Integrated ≈ −16 LUFS、True Peak ≤ −1.5 dBFS（可用 `ebur128` 校验）。**旧值 0.22 已弃用** |
| 字幕（精细胶囊，高级形态） | 底部深色胶囊 `(18,17,15,214)`，白字，44px 自适应缩到 30，短句 <0.55s 并入下一句；用 PIL 逐帧渲染 PNG 再 overlay。最小成片可用 `make_video.py --subs xxx.srt` 走 ffmpeg `subtitles` 滤镜（需 libass） |
| 封面 | 三档：`3:4`（1080×1440）、`4:3`（1440×1080）、`9:16`（1080×1920 竖屏）。暖米点阵底 + 超大粗体标题 + 红圈关键词；头像两种形态：圆框照片 / 透明底抠图人物。封面主标题必须等于本期定稿口播标题 |

## 6. 工具链（跨平台，本机实测以 `flow.py init` 体检为准）

| 项 | 说明 |
|---|---|
| `FFMPEG` | 系统标准 ffmpeg（`which ffmpeg`；macOS `brew install ffmpeg`、Windows `winget install Gyan.FFmpeg`、Linux `apt install ffmpeg`）。自检：`ffmpeg -version`、`ffmpeg -encoders \| grep libx264`、`ffmpeg -filters \| grep subtitles`。可用 `FFMPEG_BIN` / `FFPROBE_BIN` 环境变量覆盖 |
| 渲染器踩坑 | 某些 App 内置的精简 ffmpeg 可能缺 libx264/libass，或在 60+ 路 overlay 长链上出现帧调度错乱（短段被跳过、画面重复、进度条卡页）。**渲染与抽帧都用系统标准 ffmpeg**；抽帧用 output-seek（`-i f -ss t`，`-ss` 在 `-i` 后）或顺序解码，不用 input-seek（关键帧定位会造成"抽帧看着对、实际播放跳段"的假象） |
| `ASR`（可选增强） | 仅用于字幕时间轴对齐 / 逐字稿，**不是开箱必需**。如用 faster-whisper，自行建 Python 虚拟环境安装（建议 Python 3.9–3.12，具体轮子以官方支持为准），模型从 `small` 起步；也可换任意 ASR。全文件词级时间戳在快语速/少停顿段会漂移，剪辑点用"短窗口 ASR + silencedetect 停顿"双保险（见 `04-produce.md`） |
| `SCREENSHOT` | Chrome/Chromium 无头截图，`build_deck.py` 自动探测（`--chrome` 或 `CHROME_BIN` 可覆盖）；常用参数 `--headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 --virtual-time-budget=1400 --window-size=1920,1080` |
| `TTS_TOOL` | 任意 TTS 均可（系统 `say`、开源 edge-tts、商业配音工具等）；本 skill 不绑定、不点名具体第三方（合规见 `06-risk-limits.md`）。TTS 导出 wav/mp3 后 `flow.py voice <期> <文件>` |
| `BGM_PICKER` | 默认本地混音（`BGM_FILE`，参数见第 5 节）。外部剪辑工具的自动选曲为可选，本 skill 不依赖、不自动重启任何 App |
| 脚本演进 | 公共基础脚本在本仓库 `scripts/`；每期在 `<期>/_work/` 留本地改造副本，以本期目录实际脚本名为准 |

## 7. 交付

- 成片：交付可播放的 mp4 文件（在 Agent 环境可同时给可访问直链）；默认交付原片，是否做手机压缩版按用户要求。
- 每期同时交付：成片、封面、标题正文、抽帧核验记录（覆盖首帧 / 各拍切换点 / 结尾）。
- 抽帧存 `<FINAL_DIR>/frames_check/` 或本期 `frames_check/`。
- 完成后回写 `LEDGER` 台账（期次、选题、规则分、直觉分、数据），追加不覆盖历史。
