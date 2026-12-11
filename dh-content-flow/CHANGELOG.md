# 更新日志

本项目遵循语义化版本（Semantic Versioning）。

## [1.0.0] - 2026-12-11

首个开源就绪版本。

### 新增

- `LICENSE`（MIT）、`.gitignore`、`requirements.txt`、`.flow/config.example.json`。
- `scripts/make_video.py`：零第三方依赖的最小成片脚本（分页静帧 + 配音 + 可选 SRT 字幕 + 可选 BGM，含侧链闪避与限幅），跨平台。
- `examples/`：零素材示例稿与 4 页示例分镜，支持 5 分钟跑通"稿子 → 分镜图 → 成片"全链路。
- `flow.py init` 自动建目录并做 ffmpeg/ffprobe 环境体检；支持 `FLOW_CONFIG` 环境变量使用隔离配置。
- ffmpeg / Chrome 的跨平台探测（macOS / Windows / Linux 常见安装路径）。
- 本 `CHANGELOG.md`。

### 变更

- `flow.py` 子命令与 `SKILL.md` / `README.md` 命令清单对齐（共 12 个子命令）。
- 默认视觉角标中性化为 `KNOWLEDGE` / `知识口播`（可在 `style.json` 改成任意平台栏目名，如小红书的 `REDNOTE` / `口播分页`）；字体栈补充 Linux 中文字体回退（Noto Sans CJK / 思源黑体 / 文泉驿微米黑）。
- 文档全面去除作者本机绝对路径、私有业务名与历史期号，改为占位符与通用说明；复盘示例数据全部使用虚构演示值，不含任何真实账号数据。
- BGM 混音参数同步为定稿版（音量 0.18 + 人声侧链压缩 + 限幅）；视频编码器默认跨平台 `libx264`，macOS 可选 `h264_videotoolbox`。
- 首次使用引导（环境前置 → `init` → `onboard` → 最小验证）写入 `SKILL.md` 与 `README.md`。

### 修复

- `build_deck.py` 的 Chrome 路径改为跨平台探测，修复空路径误判导致的崩溃。
- `make_video.py` 字幕文件改用临时目录相对名，规避 Windows 盘符转义问题。

### 已知边界

- 高级合成（人像画中画、胶囊字幕、全程进度条、录屏打码等）素材坐标与时间轴每期不同，按 `references/04-produce.md` 的 ffmpeg 规范在每期工程 `_work/` 现场生成，不内置为通用脚本。
- 默认分页模板按 1920×1080 横屏设计；9:16 竖屏封面与竖屏视频的几何需按 `references/03-deck.md` / `08-design.md` 适配。
- 本 skill 纯本地运行、不联网、不上传素材；TTS / ASR / 发布等外部能力由使用者自行选择与授权。
