"""
客户端示例 - 局域网远程调用视频剪辑服务
演示如何在其他电脑上调用你的视频剪辑服务
"""
import requests
import socketio
import time
from pathlib import Path


class VideoEditorClient:
    """视频剪辑服务客户端"""

    def __init__(self, base_url="http://localhost:5001"):
        """
        初始化客户端

        Args:
            base_url: 服务地址，例如 "http://192.168.1.100:5001"
        """
        self.base_url = base_url.rstrip('/')
        self.api_url = f"{self.base_url}/api"
        self.sio = socketio.Client()
        self.task_id = None

    def upload_files(self, video_paths, music_path=None):
        """
        上传视频和音乐文件

        Args:
            video_paths: 视频文件路径列表
            music_path: 音乐文件路径（可选）

        Returns:
            上传响应，包含 session_id 和文件信息
        """
        files = {}
        for i, video_path in enumerate(video_paths):
            files[f'videos'] = open(video_path, 'rb')

        if music_path:
            files['music'] = open(music_path, 'rb')

        try:
            response = requests.post(
                f"{self.api_url}/upload",
                files=files,
                timeout=300
            )
            return response.json()
        finally:
            # 关闭文件
            for file in files.values():
                file.close()

    def create_task(self, videos, music=None, task_id=None, config=None, analyses=None):
        """
        创建剪辑任务

        Args:
            videos: 视频信息列表（从 upload_files 返回）
            music: 音乐路径（可选）
            task_id: 任务ID（可选，自动生成）
            config: 自定义配置（可选）
            analyses: 分析结果（可选）

        Returns:
            任务信息，包含 task_id
        """
        data = {
            'videos': videos,
            'task_id': task_id
        }

        if music:
            data['music'] = music
        if config:
            data['config'] = config
        if analyses:
            data['analyses'] = analyses

        response = requests.post(f"{self.api_url}/tasks", json=data)
        return response.json()

    def get_task_status(self, task_id):
        """查询任务状态"""
        response = requests.get(f"{self.api_url}/tasks/{task_id}")
        return response.json()

    def cancel_task(self, task_id):
        """取消任务"""
        response = requests.post(f"{self.api_url}/tasks/{task_id}/cancel")
        return response.json()

    def list_tasks(self, status=None):
        """列出所有任务"""
        params = {'status': status} if status else {}
        response = requests.get(f"{self.api_url}/tasks", params=params)
        return response.json()

    def download_video(self, filename, output_path):
        """下载输出视频"""
        response = requests.get(
            f"{self.api_url}/download/{filename}",
            stream=True
        )
        with open(output_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        return output_path

    def connect_websocket(self):
        """连接 WebSocket"""
        @self.sio.on('connect')
        def on_connect():
            print("✅ WebSocket 已连接")

        @self.sio.on('disconnect')
        def on_disconnect():
            print("❌ WebSocket 已断开")

        @self.sio.on('task_update')
        def on_task_update(data):
            """接收任务进度更新"""
            task_id = data['task_id']
            status = data['status']
            progress = data['progress']
            message = data['message']
            error = data.get('error')

            if error:
                print(f"❌ 任务 {task_id} 失败: {error}")
            elif status == 'completed':
                print(f"✅ 任务 {task_id} 完成！进度: {progress:.0f}%")
            else:
                print(f"⏳ 任务 {task_id}: {progress:.0f}% - {message}")

        self.sio.connect(self.base_url)

    def watch_task(self, task_id):
        """
        监听任务进度（使用 WebSocket）

        Args:
            task_id: 任务ID
        """
        self.task_id = task_id
        self.sio.emit('join_task', {'task_id': task_id})
        print(f"👀 开始监听任务: {task_id}")

    def wait_for_completion(self, task_id, timeout=600):
        """
        等待任务完成（轮询方式，不使用 WebSocket）

        Args:
            task_id: 任务ID
            timeout: 超时时间（秒）

        Returns:
            任务结果
        """
        start_time = time.time()

        while time.time() - start_time < timeout:
            task = self.get_task_status(task_id)

            status = task['status']
            progress = task['progress']
            message = task['message']

            print(f"⏳ 进度: {progress:.0f}% - {message}")

            if status == 'completed':
                print(f"✅ 任务完成！")
                return task['result']
            elif status == 'failed':
                print(f"❌ 任务失败: {task['error']}")
                return None
            elif status == 'cancelled':
                print(f"⚠️ 任务已取消")
                return None

            time.sleep(2)

        print("⏱️ 超时")
        return None

    def close(self):
        """关闭连接"""
        if self.task_id:
            self.sio.emit('leave_task', {'task_id': self.task_id})
        self.sio.disconnect()


# ============ 使用示例 ============

def example_simple():
    """简单示例：上传视频 -> 创建任务 -> 等待完成 -> 下载"""
    # 1. 初始化客户端（替换为你的服务地址）
    client = VideoEditorClient("http://192.168.1.100:5001")

    # 2. 上传文件
    print("📤 上传文件中...")
    upload_result = client.upload_files(
        video_paths=["video1.mp4", "video2.mp4"],  # 替换为你的视频路径
        music_path="background.mp3"  # 可选
    )

    if 'error' in upload_result:
        print(f"❌ 上传失败: {upload_result['error']}")
        return

    print(f"✅ 上传成功: {upload_result['session_id']}")

    # 3. 创建任务
    print("🎬 创建剪辑任务...")
    task_result = client.create_task(
        videos=upload_result['videos'],
        music=upload_result['music'],
        config={
            'output_duration': 60,  # 输出时长（秒）
            'music_volume': 0.3     # 音乐音量
        }
    )

    if 'error' in task_result:
        print(f"❌ 创建任务失败: {task_result['error']}")
        return

    task_id = task_result['task_id']
    print(f"✅ 任务已创建: {task_id}")

    # 4. 等待完成
    print("⏳ 等待处理完成...")
    result = client.wait_for_completion(task_id, timeout=600)

    if result:
        print(f"🎉 剪辑完成！")
        print(f"📁 输出文件: {result['output_file']}")

        # 5. 下载视频
        print("⬇️ 下载视频...")
        client.download_video(result['output_file'], f"output_{task_id}.mp4")
        print(f"✅ 已保存到: output_{task_id}.mp4")


def example_with_websocket():
    """使用 WebSocket 实时监听的示例"""
    client = VideoEditorClient("http://192.168.1.100:5001")

    # 连接 WebSocket
    client.connect_websocket()

    # 上传并创建任务（同上）
    upload_result = client.upload_files(["video1.mp4", "video2.mp4"])
    task_result = client.create_task(videos=upload_result['videos'])
    task_id = task_result['task_id']

    # 监听任务进度
    client.watch_task(task_id)

    # 保持连接，直到任务完成
    try:
        while True:
            time.sleep(1)
            status = client.get_task_status(task_id)
            if status['status'] in ['completed', 'failed', 'cancelled']:
                break
    finally:
        client.close()


if __name__ == '__main__':
    print("""
    ╔════════════════════════════════════════════════════╗
    ║      视频剪辑服务客户端示例                         ║
    ╚════════════════════════════════════════════════════╝

    使用方法：

    1. 修改 example_simple() 中的服务地址：
       client = VideoEditorClient("http://你的IP:5001")

    2. 修改视频文件路径：
       video_paths=["video1.mp4", "video2.mp4"]

    3. 运行示例：
       python client_example.py

    或者，在你的代码中导入使用：

       from client_example import VideoEditorClient

       client = VideoEditorClient("http://192.168.1.100:5001")
       # ... 上传、创建任务、等待完成
    """)

    # 取消下面的注释来运行示例
    # example_simple()
    # example_with_websocket()
