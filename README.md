# Vlog 智能混剪工具

使用 AI 自动分析多个短视频，智能剪辑成完整的 Vlog 视频。

## ✨ 功能特点

- 🤖 **智能分析**：调用智谱 AI 分析视频内容、情绪、亮点
- 🎬 **自动剪辑**：AI 规划剪辑策略，自动拼接视频
- 🎵 **背景音乐**：智能匹配情绪选择背景音乐
- 🎨 **转场特效**：根据情绪自动选择转场和特效
- ⚙️ **灵活配置**：可自定义输出时长、视频数量、音量等

## 📋 系统要求

- macOS 10.15+ / Windows 10+ / Linux
- Python 3.8+
- FFmpeg（视频处理）

## 🚀 快速开始

### 方式一：Web 界面（推荐）

**启动 Web 应用：**

```bash
cd /Users/wangqi/.openclaw/workspace/video-ai-editor

# 激活虚拟环境
source venv/bin/activate

# 启动 Web 服务器
python web_app.py
```

然后在浏览器打开：**http://localhost:5001**

**Web 版本优势：**
- 🖥️ 可视化操作，拖拽上传
- 📊 实时进度显示
- 🎥 在线预览分析结果
- 📥 一键下载输出视频

### 方式二：命令行版本

### 1. 安装 FFmpeg

**macOS:**
```bash
brew install ffmpeg
```

**Ubuntu/Debian:**
```bash
sudo apt install ffmpeg
```

**Windows:**
- 下载 FFmpeg：https://ffmpeg.org/download.html
- 解压并添加到 PATH 环境变量

### 2. 安装依赖

```bash
cd /Users/wangqi/.openclaw/workspace/video-ai-editor

# 快速设置
python3 setup.py
```

### 3. 准备素材

**视频文件：**
- 拖拽到终端，或放在 `inputs/` 目录
- 支持格式：MP4, MOV, AVI, MKV, FLV, WMV
- 最多 10 个，时长不限

**背景音乐（可选）：**
- 放在 `music/` 目录
- 支持格式：MP3, WAV, M4A, AAC, OGG, FLAC
- 文件名可包含情绪关键词：happy, sad, calm 等

### 4. 运行程序

```bash
source venv/bin/activate
python main.py
```

## 📖 使用流程

### Web 版本

1. **访问界面**
   - 打开浏览器：http://localhost:5001

2. **上传视频**
   - 拖拽视频到上传区域
   - 或点击选择文件
   - 最多支持 10 个视频

3. **上传音乐**（可选）
   - 拖拽音乐文件
   - 或点击选择

4. **配置选项**
   - 调整输出时长（15-120秒）
   - 调整音乐音量（0-100%）

5. **开始混剪**
   - 点击「开始混剪」按钮
   - 实时查看进度
   - 等待处理完成

6. **下载视频**
   - 点击「下载视频」按钮
   - 保存到本地

### 命令行版本

1. **选择视频**
   - 拖拽多个视频到终端
   - 或逐个输入路径
   - 输入 `done` 完成选择

2. **选择音乐**（可选）
   - 从音乐库中选择
   - 或选择不使用音乐

3. **确认摘要**
   - 查看视频数量、大小、时长等信息
   - 确认开始混剪

4. **自动处理**
   - AI 分析每个视频的内容和情绪
   - AI 规划剪辑策略
   - 自动剪辑、转场、添加音乐

5. **输出视频**
   - 输出到 `outputs/` 目录
   - 文件名格式：`vlog_mix_YYYYMMDD_HHMMSS.mp4`

## ⚙️ 配置说明

编辑 `.env` 文件自定义参数：

```env
# 视频输出配置
OUTPUT_DURATION=60          # 输出时长（秒）
MAX_INPUT_VIDEOS=10         # 最多输入视频数量

# 转场效果
TRANSITION_TYPES=fade,dissolve,slide

# 音乐配置
MUSIC_VOLUME=0.3            # 背景音乐音量 (0-1)
MUSIC_FADE_IN=1             # 音乐淡入时长（秒）
MUSIC_FADE_OUT=2            # 音乐淡出时长（秒）
```

## 🎬 AI 分析功能

**视频分析维度：**
- 🎨 视觉美感、色彩、构图
- 😊 情绪氛围和感染力
- 🌟 内容独特性和吸引力
- ⏱️ 最佳片段识别

**剪辑策略：**
- 按评分排序，优先高质量片段
- 情绪交替，避免单调
- 智能匹配转场类型
- 自动添加适配特效

**情绪类型：**
- `exciting` - 激情、兴奋
- `happy` - 快乐、愉悦
- `sad` - 悲伤、忧郁
- `calm` - 平静、舒缓
- `nostalgic` - 怀旧、复古
- `relaxed` - 放松、舒适
- `neutral` - 中性

## 📁 项目结构

```
video-ai-editor/
├── inputs/              # 输入视频目录
├── outputs/             # 输出视频目录
├── music/               # 音乐库目录
├── temp/                # 临时文件目录
├── .env                 # 环境变量
├── config.py            # 配置管理
├── video_analyzer.py    # 视频分析（智谱 AI）
├── video_editor.py      # 视频剪辑（MoviePy）
├── music_library.py     # 音乐库管理
├── main.py              # 主程序
├── setup.py             # 安装脚本
├── requirements.txt     # 依赖列表
└── README.md            # 说明文档
```

## 🐛 常见问题

### Q: FFmpeg 未找到

A: 安装 FFmpeg 并确保在 PATH 中：
```bash
# macOS
brew install ffmpeg

# 验证
ffmpeg -version
```

### Q: 分析失败

A: 检查：
1. API key 是否正确
2. 网络连接是否正常
3. 视频文件是否损坏

### Q: 输出视频质量差

A: 调整导出参数：
```python
# video_editor.py 中的 export_params
export_params = {
    'bitrate': '12000k',  # 提高比特率
    'preset': 'slow'      # 提高编码质量
}
```

### Q: 如何添加更多音乐？

A: 将音乐文件放入 `music/` 目录，文件名包含情绪关键词可被智能匹配：
- `happy_upbeat.mp3` - 快乐音乐
- `calm_ambient.mp3` - 平静音乐
- `exciting_party.mp3` - 激情音乐

## 📝 TODO

- [ ] 支持更多转场效果
- [ ] 添加字幕功能
- [ ] 支持自定义剪辑模板
- [ ] 批量处理多个视频组合
- [ ] 支持手动调整剪辑顺序
- [ ] 添加预览功能

## 📄 许可证

MIT License

## 🙏 致谢

- [MoviePy](https://zulko.github.io/moviepy/) - Python 视频编辑库
- [智谱 AI](https://open.bigmodel.cn/) - 大语言模型 API
- [FFmpeg](https://ffmpeg.org/) - 视频处理工具
- [OpenClaw](https://openclaw.ai) - AI 原生开发平台

---

**Made with ❤️ using OpenClaw**
