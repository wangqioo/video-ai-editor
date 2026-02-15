# Vlog 智能混剪 API 远程调用指南

## 服务地址

```
http://10.10.100.72:5001
```

> 请确保你的设备和服务器在同一局域网内

---
## 快速开始

### 1. 测试连接

```bash
curl http://10.10.100.72:5001/api/status
```

返回示例：
```json
{
  "status": "running",
  "version": "2.0.0",
  "ffmpeg_available": true
}
```

---

## API 接口

| 方法 | 端点 | 说明 |
|------|------|------|
| GET | `/api/status` | 检查服务状态 |
| GET | `/api/config` | 获取配置信息 |
| POST | `/api/upload` | 上传视频/音乐文件 |
| POST | `/api/tasks` | 创建剪辑任务（基础版） |
| **POST** | **`/api/smart-edit`** | **🤖 AI智能剪辑（推荐）** |
| GET | `/api/smart-edit/styles` | 列出可用风格 |
| GET | `/api/smart-edit/effects` | 列出可用效果 |
| GET | `/api/tasks/{task_id}` | 查询任务状态 |
| GET | `/api/tasks` | 列出所有任务 |
| GET | `/api/download/{filename}` | 下载输出视频 |

---

## 完整调用示例

### 方式一：curl 命令行

```bash
# 设置服务器地址
SERVER="http://10.10.100.72:5001"

# ===== 步骤 1: 上传视频 =====
curl -X POST \
  -F "videos=@/path/to/video1.mp4" \
  -F "videos=@/path/to/video2.mp4" \
  $SERVER/api/upload

# 返回示例:
# {
#   "session_id": "abc123",
#   "videos": [
#     {"name": "video1.mp4", "path": "/uploads/xxx.mp4"},
#     {"name": "video2.mp4", "path": "/uploads/yyy.mp4"}
#   ]
# }

# ===== 步骤 2: 创建剪辑任务 =====
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{
    "videos": [
      {"name": "video1.mp4", "path": "/uploads/xxx.mp4"},
      {"name": "video2.mp4", "path": "/uploads/yyy.mp4"}
    ],
    "config": {
      "output_duration": 30
    }
  }' \
  $SERVER/api/tasks

# 返回示例:
# {
#   "success": true,
#   "task_id": "task123",
#   "status": "pending"
# }

# ===== 步骤 3: 查询任务状态 =====
curl $SERVER/api/tasks/task123

# 返回示例:
# {
#   "status": "completed",
#   "progress": 100,
#   "result": {
#     "output_file": "vlog_mix_20260208.mp4",
#     "download_url": "/api/download/vlog_mix_20260208.mp4"
#   }
# }

# ===== 步骤 4: 下载视频 =====
curl -O $SERVER/api/download/vlog_mix_20260208.mp4
```

---

### 方式二：Python 脚本

```python
#!/usr/bin/env python3
"""
Vlog 智能混剪 API 客户端示例
"""
import requests
import time

# 配置服务器地址
SERVER = "http://10.10.100.72:5001"


def upload_videos(video_paths):
    """上传视频文件"""
    files = [('videos', open(path, 'rb')) for path in video_paths]
    response = requests.post(f"{SERVER}/api/upload", files=files)
    
    # 关闭文件
    for _, f in files:
        f.close()
    
    return response.json()


def create_task(videos, output_duration=60):
    """创建剪辑任务"""
    data = {
        "videos": videos,
        "config": {
            "output_duration": output_duration
        }
    }
    response = requests.post(f"{SERVER}/api/tasks", json=data)
    return response.json()


def wait_for_task(task_id, timeout=300):
    """等待任务完成"""
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        response = requests.get(f"{SERVER}/api/tasks/{task_id}")
        task = response.json()
        
        status = task.get('status')
        progress = task.get('progress', 0)
        message = task.get('message', '')
        result = task.get('result')
        
        print(f"进度: {progress}% - {message}")
        
        # 完成判断：status == completed 或者 (进度100% 且有结果)
        if status == 'completed' or (progress >= 100 and result):
            return task
        elif status == 'failed':
            raise Exception(f"任务失败: {task.get('error')}")
        
        time.sleep(3)
    
    raise Exception("任务超时")


def download_video(filename, save_path=None):
    """下载视频"""
    url = f"{SERVER}/api/download/{filename}"
    response = requests.get(url, stream=True)
    
    save_path = save_path or filename
    with open(save_path, 'wb') as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)
    
    return save_path


def main():
    # 1. 上传视频
    print("📤 上传视频...")
    video_files = [
        "/path/to/video1.mp4",
        "/path/to/video2.mp4"
    ]
    upload_result = upload_videos(video_files)
    print(f"✅ 上传成功，Session: {upload_result['session_id']}")
    
    # 2. 创建任务
    print("\n🎬 创建剪辑任务...")
    task_result = create_task(
        videos=upload_result['videos'],
        output_duration=30  # 输出 30 秒视频
    )
    task_id = task_result['task_id']
    print(f"✅ 任务已创建: {task_id}")
    
    # 3. 等待完成
    print("\n⏳ 等待处理...")
    result = wait_for_task(task_id)
    output_file = result['result']['output_file']
    print(f"✅ 处理完成: {output_file}")
    
    # 4. 下载视频
    print("\n📥 下载视频...")
    saved_path = download_video(output_file, f"./output_{output_file}")
    print(f"✅ 已保存到: {saved_path}")


if __name__ == "__main__":
    main()
```

**使用方法：**

```bash
# 安装依赖
pip install requests

# 修改脚本中的视频路径，然后运行
python vlog_client.py
```

---

## 🤖 AI 智能剪辑（推荐）

智能剪辑会让 AI 自动分析视频内容，自主选择最合适的剪辑风格和效果！

### 创建智能剪辑任务

```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{
    "videos": [
      {"path": "/uploads/xxx.mp4"},
      {"path": "/uploads/yyy.mp4"}
    ],
    "style": "auto"
  }' \
  $SERVER/api/smart-edit
```

**style 参数：**
- `auto` - 🤖 让 AI 自动判断最佳风格（推荐）
- `douyin` - 抖音风格：快节奏、强转场、高饱和
- `cinematic` - 电影风格：慢节奏、暗角、电影色调
- `vlog` - Vlog 风格：自然色彩、平滑转场
- `professional` - 专业风格：简洁转场、清晰画面
- `vintage` - 复古风格：怀旧色调、胶片颗粒
- `energetic` - 活力风格：快节奏、鲜艳色彩

### 返回示例

```json
{
  "success": true,
  "task_id": "abc123",
  "status": "pending",
  "style": "auto"
}
```

### 任务完成后的返回

```json
{
  "task_id": "abc123",
  "status": "completed",
  "progress": 100,
  "result": {
    "output_file": "smart_edit_auto_20260208.mp4",
    "download_url": "/api/download/smart_edit_auto_20260208.mp4",
    "plan": {
      "detected_content": "运动/舞蹈",
      "detected_mood": "激情",
      "chosen_style": "energetic",
      "style_reason": "视频内容充满活力",
      "global_color_style": "vibrant"
    }
  }
}
```

### Python 智能剪辑示例

```python
def create_smart_edit(videos, style="auto"):
    """创建智能剪辑任务"""
    data = {
        "videos": videos,
        "style": style  # "auto" 让 AI 自己决定
    }
    response = requests.post(f"{SERVER}/api/smart-edit", json=data)
    return response.json()

# 使用示例
task = create_smart_edit(
    videos=upload_result['videos'],
    style="auto"  # AI 自动选择风格
)
result = wait_for_task(task['task_id'])
print(f"AI 选择了: {result['result']['plan']['chosen_style']} 风格")
```

---

## 配置选项

创建任务时可以传递 `config` 参数：

```json
{
  "config": {
    "output_duration": 60,    // 输出视频时长（秒），默认 60
    "music_volume": 0.3       // 背景音乐音量 (0-1)，默认 0.3
  }
}
```

---

## 上传背景音乐（可选）

```bash
curl -X POST \
  -F "videos=@video1.mp4" \
  -F "videos=@video2.mp4" \
  -F "music=@background.mp3" \
  $SERVER/api/upload
```

返回的 `music` 字段会包含音乐路径，创建任务时传入即可。

---

## 常见问题

### Q: 连接不上服务？

1. 确认在同一局域网
2. 检查服务器防火墙
3. 尝试 ping 服务器 IP

### Q: 上传失败？

- 检查文件大小（最大 500MB）
- 支持格式：MP4, MOV, AVI, MKV

### Q: 任务一直 processing？

- 视频越多/越长，处理时间越长
- 一般 2-3 个短视频需要 30-60 秒

### Q: 下载文件时出现 404 错误？

**错误示例：**
```
404 NOT FOUND for url 'http://10.10.100.72:5001/api/download/xxx.mp4'
```

**解决方法：**

1. **检查文件名是否正确**
   ```bash
   # 列出所有可用文件
   curl http://10.10.100.72:5001/api/files/list
   ```

2. **使用任务返回的 download_url**
   ```python
   # 正确方式：直接使用服务器返回的 download_url
   download_url = result['download_url']  # 例如: "/api/download/vlog_mix_20260208_200607.mp4"
   resp = requests.get(f"{server}{download_url}")
   
   # 错误方式：不要自己拼接文件名
   # filename = result['output_file']
   # resp = requests.get(f"{server}/api/download/{filename}")  # 可能有问题
   ```

3. **检查文件是否存在**
   ```bash
   # 查看服务器上的文件列表
   curl http://10.10.100.72:5001/api/files/list
   ```

4. **使用完整的 URL**
   ```python
   # 确保使用完整的 URL
   full_url = f"{server}{download_url}"  # 例如: "http://10.10.100.72:5001/api/download/vlog_mix_20260208_200607.mp4"
   resp = requests.get(full_url)
   ```

**调试端点：**
- `GET /api/files/list` - 列出所有输出文件（调试用）

---

## 联系

有问题联系服务器管理员 🙂
