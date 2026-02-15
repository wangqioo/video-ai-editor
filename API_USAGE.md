# 视频剪辑服务 - 局域网远程调用指南

让你的局域网设备可以远程调用你的视频剪辑服务，实时查看进度。

## 📋 目录

- [服务端配置](#服务端配置)
- [客户端使用](#客户端使用)
- [API 文档](#api-文档)
- [WebSocket 实时通信](#websocket-实时通信)
- [常见问题](#常见问题)

---

## 🚀 服务端配置

### 1. 启动服务

在你的电脑上启动 API 服务器：

```bash
cd /Users/wangqi/.openclaw/workspace/video-ai-editor

# 激活虚拟环境
source venv/bin/activate

# 启动 API 服务器
python api_server.py
```

### 2. 查看服务地址

启动后会显示：

```
🌐 本地访问:
   http://127.0.0.1:5001
   http://localhost:5001

🌐 局域网访问:
   http://192.168.1.100:5001   ← 记住这个IP地址

📖 API 文档: http://192.168.1.100:5001/
```

### 3. 防火墙设置（如果需要）

如果其他电脑无法访问，需要开放端口 5001：

**macOS:**
```bash
# 系统偏好设置 -> 安全性与隐私 -> 防火墙 -> 防火墙选项
# 添加 Python 允许入站连接
```

**Linux:**
```bash
sudo ufw allow 5001
```

---

## 💻 客户端使用

### 方法一：Python 客户端（推荐）

#### 1. 安装依赖

在客户端电脑上：

```bash
pip install -r client_requirements.txt
```

或者手动安装：
```bash
pip install requests python-socketio
```

#### 2. 运行示例

复制 `client_example.py` 到客户端电脑，修改服务地址和视频路径：

```python
from client_example import VideoEditorClient

# 修改为你的服务地址
client = VideoEditorClient("http://192.168.1.100:5001")

# 上传并创建任务
upload_result = client.upload_files(
    video_paths=["video1.mp4", "video2.mp4"],
    music_path="music.mp3"  # 可选
)

task_result = client.create_task(
    videos=upload_result['videos'],
    music=upload_result['music'],
    config={
        'output_duration': 60,
        'music_volume': 0.3
    }
)

task_id = task_result['task_id']

# 等待完成
result = client.wait_for_completion(task_id)

# 下载视频
client.download_video(result['output_file'], "output.mp4")
```

#### 3. 使用 WebSocket 实时监听

```python
from client_example import VideoEditorClient

client = VideoEditorClient("http://192.168.1.100:5001")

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

### 方法二：curl 命令行

#### 上传文件

```bash
# 上传视频
curl -X POST http://192.168.1.100:5001/api/upload \
  -F "videos=@video1.mp4" \
  -F "videos=@video2.mp4" \
  -F "music=@background.mp3"

# 响应示例：
{
  "session_id": "abc123",
  "videos": [
    {"name": "video1.mp4", "path": "/path/to/uuid1.mp4"},
    {"name": "video2.mp4", "path": "/path/to/uuid2.mp4"}
  ],
  "music": "/path/to/music.mp3"
}
```

#### 创建任务

```bash
curl -X POST http://192.168.1.100:5001/api/tasks \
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

# 响应示例：
{
  "success": true,
  "task_id": "task-uuid-123",
  "status": "pending",
  "message": "任务已创建，正在处理"
}
```

#### 查询任务状态

```bash
curl http://192.168.1.100:5001/api/tasks/task-uuid-123

# 响应示例：
{
  "task_id": "task-uuid-123",
  "status": "processing",
  "progress": 45.5,
  "message": "正在剪辑视频...",
  "result": null,
  "error": null,
  "created_at": "2026-02-08T11:30:00",
  "started_at": "2026-02-08T11:30:01",
  "completed_at": null,
  "metadata": {...}
}
```

#### 下载视频

```bash
curl -O http://192.168.1.100:5001/api/download/vlog_mix_20260208_113000.mp4
```

---

## 📖 API 文档

### 基础信息

- **Base URL:** `http://<你的IP>:5001`
- **Content-Type:** `application/json`（除了文件上传）

### 端点列表

#### 1. GET `/`
获取 API 文档和端点列表

#### 2. GET `/api/config`
获取服务配置

**响应:**
```json
{
  "OUTPUT_DURATION": 60,
  "MAX_INPUT_VIDEOS": 10,
  "MUSIC_VOLUME": 0.3,
  "TRANSITION_TYPES": ["fade", "dissolve", "slide"]
}
```

#### 3. POST `/api/upload`
上传视频和音乐文件

**请求 (multipart/form-data):**
- `videos[]`: 视频文件（可多个）
- `music`: 音乐文件（可选）

**响应:**
```json
{
  "session_id": "uuid",
  "videos": [
    {"name": "video1.mp4", "path": "/path/to/file.mp4"}
  ],
  "music": "/path/to/music.mp3"  // 如果上传了音乐
}
```

#### 4. POST `/api/tasks`
创建剪辑任务

**请求 (application/json):**
```json
{
  "videos": [
    {"name": "video1.mp4", "path": "/path/to/file.mp4"}
  ],
  "music": "/path/to/music.mp3",  // 可选
  "task_id": "custom-task-id",  // 可选，自动生成
  "config": {  // 可选，自定义配置
    "output_duration": 60,
    "music_volume": 0.3
  },
  "analyses": [...]  // 可选，已有分析结果
}
```

**响应:**
```json
{
  "success": true,
  "task_id": "task-uuid",
  "status": "pending",
  "message": "任务已创建，正在处理"
}
```

#### 5. GET `/api/tasks/<task_id>`
查询任务状态

**响应:**
```json
{
  "task_id": "task-uuid",
  "status": "processing",  // pending | processing | completed | failed | cancelled
  "progress": 45.5,
  "message": "正在剪辑视频...",
  "result": {
    "output_file": "vlog_mix.mp4",
    "output_path": "/path/to/output.mp4",
    "download_url": "/api/download/vlog_mix.mp4"
  },
  "error": null,
  "created_at": "2026-02-08T11:30:00",
  "started_at": "2026-02-08T11:30:01",
  "completed_at": "2026-02-08T11:35:00",
  "metadata": {...}
}
```

#### 6. GET `/api/tasks`
列出所有任务

**参数:**
- `status`: 按状态筛选（可选）

**响应:**
```json
{
  "tasks": [
    {
      "task_id": "task-uuid-1",
      "status": "completed",
      "progress": 100,
      ...
    }
  ]
}
```

#### 7. POST `/api/tasks/<task_id>/cancel`
取消任务

**响应:**
```json
{
  "success": true,
  "message": "任务已取消"
}
```

#### 8. DELETE `/api/tasks/<task_id>`
删除任务

**响应:**
```json
{
  "success": true,
  "message": "任务已删除"
}
```

#### 9. GET `/api/download/<filename>`
下载输出视频

返回视频文件流

#### 10. GET `/api/music/list`
列出音乐库

**响应:**
```json
{
  "music": ["song1.mp3", "song2.mp3"]
}
```

#### 11. GET `/api/status`
获取系统状态

**响应:**
```json
{
  "status": "running",
  "version": "2.0.0",
  "ffmpeg_available": true,
  "output_dir": "/path/to/outputs",
  "inputs_dir": "/path/to/inputs",
  "music_dir": "/path/to/music",
  "active_tasks": 2
}
```

---

## 🔌 WebSocket 实时通信

### 连接

```javascript
const socket = io('http://192.168.1.100:5001');

socket.on('connect', () => {
  console.log('已连接');
});

socket.on('task_update', (data) => {
  console.log('任务更新:', data);
  // {
  //   task_id: "task-uuid",
  //   status: "processing",
  //   progress: 45.5,
  //   message: "正在剪辑视频...",
  //   result: null,
  //   error: null
  // }
});
```

### 加入任务房间

```javascript
socket.emit('join_task', { task_id: 'task-uuid' });
```

### 离开任务房间

```javascript
socket.emit('leave_task', { task_id: 'task-uuid' });
```

### Python 示例

```python
import socketio

sio = socketio.Client()

@sio.on('task_update')
def on_task_update(data):
    print(f"进度: {data['progress']}% - {data['message']}")

sio.connect('http://192.168.1.100:5001')
sio.emit('join_task', {'task_id': 'task-uuid'})
```

---

## ❓ 常见问题

### Q: 无法连接到服务？

A: 检查：
1. 服务端是否已启动
2. IP 地址是否正确
3. 防火墙是否开放 5001 端口
4. 两台电脑是否在同一局域网

### Q: 上传文件失败？

A: 检查：
1. 文件大小是否超过 500MB
2. 文件格式是否支持（mp4, mov, avi 等）
3. 网络连接是否稳定

### Q: 任务一直卡在 pending？

A: 检查：
1. 智谱 API key 是否配置正确
2. FFmpeg 是否安装
3. 查看服务端日志

### Q: 如何同时处理多个任务？

A: 服务支持多任务并发，本地和远程不会冲突。每个任务有独立的 task_id，可以同时运行。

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

---

## 🎯 进阶用法

### 自定义配置

创建任务时可以传入自定义配置：

```json
{
  "config": {
    "output_duration": 120,    // 输出时长（秒）
    "music_volume": 0.5        // 音乐音量（0-1）
  }
}
```

### 提供分析结果

如果已经分析过视频，可以跳过分析步骤：

```json
{
  "videos": [...],
  "analyses": [
    {
      "name": "video1.mp4",
      "duration": 30,
      "mood": "happy",
      "score": 8,
      "description": "风景优美",
      "highlights": ["0:10-0:15", "0:20-0:25"]
    }
  ]
}
```

---

## 📝 注意事项

1. **安全性**：目前仅用于局域网，不要暴露到公网
2. **资源限制**：同时运行太多任务可能会占用大量 CPU 和内存
3. **文件清理**：定期清理 uploads 和 temp 目录中的临时文件
4. **API Key**：确保智谱 API key 配置正确且有足够的配额

---

**Made with ❤️ using OpenClaw**
