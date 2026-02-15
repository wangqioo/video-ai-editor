# 视频剪辑服务 - 快速开始指南

## 📁 项目结构

```
video-ai-editor/
├── api_server.py           # API 服务器（支持局域网远程调用）⭐ 新增
├── web_app.py              # Web 界面（本地使用）
├── main.py                 # 命令行版本（本地使用）
├── task_manager.py         # 任务管理器 ⭐ 新增
├── client_example.py       # 客户端示例代码 ⭐ 新增
├── API_USAGE.md            # 详细 API 文档 ⭐ 新增
├── start_api.sh            # 启动 API 服务器脚本 ⭐ 新增
├── start_web.sh            # 启动 Web 界面脚本
├── config.py               # 配置文件
├── video_analyzer.py       # 视频分析
├── video_editor.py         # 视频剪辑
├── music_library.py        # 音乐库管理
├── requirements.txt        # 服务端依赖
├── client_requirements.txt # 客户端依赖 ⭐ 新增
├── README.md              # 原始 README
└── .env                   # 环境变量配置
```

---

## 🚀 使用方式对比

### 方式一：本地 Web 界面（适合你本地使用）

```bash
cd /Users/wangqi/.openclaw/workspace/video-ai-editor
source venv/bin/activate
python web_app.py
```

访问：http://localhost:5001

**特点：**
- 🖥️ 可视化操作，拖拽上传
- 📊 实时进度显示
- 🎥 在线预览分析结果
- 📥 一键下载输出视频

---

### 方式二：API 服务器（支持局域网远程调用）⭐ 新增

```bash
cd /Users/wangqi/.openclaw/workspace/video-ai-editor
source venv/bin/activate
python api_server.py

# 或使用启动脚本
./start_api.sh
```

**启动后会显示：**

```
🌐 本地访问:
   http://127.0.0.1:5001

🌐 局域网访问:
   http://198.18.0.1:5001   ← 局域网设备用这个地址

📖 API 文档: http://198.18.0.1:5001/
```

**特点：**
- 🌐 支持局域网远程调用
- 📡 REST API 接口
- 🔌 WebSocket 实时进度推送
- 📊 多任务并发处理
- 🔄 本地和远程不冲突

---

## 💻 客户端使用（在局域网其他电脑上）

### 方法一：Python 客户端

#### 1. 安装依赖

```bash
pip install -r client_requirements.txt
# 或
pip install requests python-socketio
```

#### 2. 使用示例

```python
from client_example import VideoEditorClient

# 连接到你的服务（修改IP地址）
client = VideoEditorClient("http://198.18.0.1:5001")

# 上传文件
upload_result = client.upload_files(
    video_paths=["video1.mp4", "video2.mp4"],
    music_path="music.mp3"  # 可选
)

# 创建任务
task_result = client.create_task(
    videos=upload_result['videos'],
    music=upload_result['music'],
    config={
        'output_duration': 60,  # 输出时长（秒）
        'music_volume': 0.3     # 音乐音量
    }
)

task_id = task_result['task_id']

# 等待完成（自动轮询进度）
result = client.wait_for_completion(task_id)

# 下载视频
client.download_video(result['output_file'], "output.mp4")
```

#### 3. 使用 WebSocket 实时监听

```python
from client_example import VideoEditorClient

client = VideoEditorClient("http://198.18.0.1:5001")

# 连接 WebSocket
client.connect_websocket()

# 创建任务
upload_result = client.upload_files(["video1.mp4", "video2.mp4"])
task_result = client.create_task(videos=upload_result['videos'])
task_id = task_result['task_id']

# 实时监听进度
client.watch_task(task_id)

# 保持连接...
```

---

### 方法二：curl 命令行

#### 上传文件

```bash
curl -X POST http://198.18.0.1:5001/api/upload \
  -F "videos=@video1.mp4" \
  -F "videos=@video2.mp4" \
  -F "music=@background.mp3"
```

#### 创建任务

```bash
curl -X POST http://198.18.0.1:5001/api/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "videos": [
      {"name": "video1.mp4", "path": "/path/to/uuid1.mp4"},
      {"name": "video2.mp4", "path": "/path/to/uuid2.mp4"}
    ],
    "music": "/path/to/music.mp3",
    "config": {
      "output_duration": 60,
      "music_volume": 0.3
    }
  }'
```

#### 查询任务状态

```bash
curl http://198.18.0.1:5001/api/tasks/<task_id>
```

#### 下载视频

```bash
curl -O http://198.18.0.1:5001/api/download/vlog_mix_20260208_113000.mp4
```

---

## 📚 详细文档

- **API 完整文档**：查看 `API_USAGE.md`
- **客户端示例**：查看 `client_example.py`
- **原始功能说明**：查看 `README.md`

---

## 🔧 配置说明

编辑 `.env` 文件自定义参数：

```env
# 智谱 AI API 配置
ZHIPU_API_KEY=your_api_key
ZHIPU_MODEL=glm-4-flash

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

---

## ❓ 常见问题

### Q: 本地 Web 界面和 API 服务器能同时运行吗？

A: 不行，两者都使用 5001 端口。建议：
- **本地使用**：启动 `web_app.py`
- **远程调用**：启动 `api_server.py`

### Q: 如何查看本机 IP 地址？

**macOS/Linux:**
```bash
ifconfig | grep "inet " | grep -v 127.0.0.1
```

**Windows:**
```bash
ipconfig
```

服务启动时会自动显示局域网访问地址。

### Q: 局域网设备无法连接？

检查：
1. 防火墙是否开放 5001 端口
2. 两台电脑是否在同一局域网
3. IP 地址是否正确

**macOS 防火墙设置：**
- 系统偏好设置 → 安全性与隐私 → 防火墙
- 允许 Python 入站连接

### Q: API 服务器和原来的 Web 界面有什么区别？

| 功能 | Web 界面 (web_app.py) | API 服务器 (api_server.py) |
|------|----------------------|--------------------------|
| 使用场景 | 本地操作 | 局域网远程调用 |
| 界面 | Web UI | 无界面（API） |
| 实时进度 | 页面显示 | WebSocket 推送 |
| 任务管理 | 单任务 | 多任务并发 |
| 远程调用 | ❌ 不支持 | ✅ 支持 |

---

## 🎯 下一步

1. **测试本地功能**：使用 Web 界面测试剪辑功能
2. **配置网络**：确保局域网可访问
3. **分发客户端**：将 `client_example.py` 和 `API_USAGE.md` 发给其他用户
4. **优化效果**：根据实际需求调整剪辑参数和效果

---

## 📝 注意事项

- 仅用于局域网，不要暴露到公网
- 同时运行太多任务可能会占用大量 CPU 和内存
- 定期清理 `uploads/` 和 `temp/` 目录中的临时文件
- 确保智谱 API key 配置正确且有足够的配额

---

**Made with ❤️ using OpenClaw**
