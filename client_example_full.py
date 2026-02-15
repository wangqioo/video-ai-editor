#!/usr/bin/env python3
"""
远程客户端示例 - 完整版，包含错误处理和重试机制
"""
import requests
import time
import sys
from pathlib import Path


# ==================== 配置 ====================
SERVER_URL = "http://10.10.100.72:5001"  # 真实局域网 IP
TIMEOUT = 300  # 总超时时间（秒）
RETRY_DELAY = 2  # 重试延迟（秒）


# ==================== 日志 ====================
def log(message):
    """打印带时间戳的日志"""
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {message}")


def log_success(message):
    """打印成功日志"""
    log(f"✅ {message}")


def log_error(message):
    """打印错误日志"""
    log(f"❌ {message}")


def log_warning(message):
    """打印警告日志"""
    log(f"⚠️  {message}")


def log_info(message):
    """打印信息日志"""
    log(f"ℹ️  {message}")


# ==================== API 封装 ====================
class VideoEditorClient:
    """视频剪辑远程客户端"""

    def __init__(self, server_url=SERVER_URL):
        self.server_url = server_url.rstrip('/')
        self.api_url = f"{self.server_url}/api"

    def check_server_status(self):
        """检查服务器状态"""
        log_info("检查服务器连接...")
        try:
            response = requests.get(
                f"{self.server_url}/status",
                timeout=10
            )

            if response.status_code == 200:
                data = response.json()
                log_success(f"服务器状态: {data['status']}")
                log_info(f"版本: {data.get('version', 'unknown')}")
                log_info(f"多模态功能: {data.get('multimodal_features', {})}")
                return True
            else:
                log_error(f"服务器返回错误: {response.status_code}")
                return False

        except requests.exceptions.ConnectionError as e:
            log_error(f"连接失败: 无法连接到服务器")
            log_warning(f"  错误: {e}")
            return False
        except requests.exceptions.Timeout as e:
            log_error(f"连接超时: {e}")
            return False
        except Exception as e:
            log_error(f"未知错误: {e}")
            return False

    def upload_videos(self, video_paths):
        """上传视频文件"""
        log_info(f"上传 {len(video_paths)} 个视频...")

        for video_path in video_paths:
            if not video_path.exists():
                log_error(f"视频文件不存在: {video_path}")
                continue

            log_info(f"  上传: {video_path.name} ({video_path.stat().st_size / 1024 / 1024:.1f} MB)")

            try:
                with open(video_path, 'rb') as f:
                    files = {'videos': (video_path.name, f)}
                    response = requests.post(
                        f"{self.api_url}/upload",
                        files=files,
                        timeout=120
                    )

                if response.status_code == 200:
                    data = response.json()
                    log_success(f"  上传成功: session_id={data['session_id']}")
                    return data
                else:
                    log_error(f"  上传失败: {response.status_code}")
                    log_error(f"  错误: {response.text[:200]}")
                    return None

            except requests.exceptions.ConnectionError as e:
                log_error(f"  连接错误: {video_path.name}")
                return None
            except requests.exceptions.Timeout as e:
                log_error(f"  上传超时: {video_path.name}")
                return None
            except Exception as e:
                log_error(f"  未知错误: {video_path.name}: {e}")
                return None

    def analyze_videos(self, session_id, use_vision=False):
        """分析视频"""
        log_info(f"分析视频（视觉分析: {use_vision}）...")

        payload = {
            "session_id": session_id,
            "use_vision": use_vision  # 是否使用 GLM-4V 视觉分析
        }

        try:
            response = requests.post(
                f"{self.api_url}/analyze",
                json=payload,
                timeout=120
            )

            if response.status_code == 200:
                data = response.json()
                log_success(f"分析成功: {data['success']}")

                if data.get('success'):
                    analyses = data.get('analyses', [])
                    for analysis in analyses:
                        log_info(f"  分析方法: {analysis.get('method', 'unknown')}")
                        log_info(f"  情绪: {analysis['mood']}")
                        log_info(f"  评分: {analysis['score']}/10")
                        log_info(f"  描述: {analysis['description'][:50]}...")

                return data
            else:
                log_error(f"分析失败: {data}")
                return None

        except requests.exceptions.ConnectionError as e:
            log_error(f"连接失败: {e}")
            return None
        except requests.exceptions.Timeout as e:
            log_error(f"请求超时: {e}")
            return None
        except Exception as e:
            log_error(f"未知错误: {e}")
            return None

    def create_task(self, session_id, video_paths, music_path=None, config=None, use_vision=False):
        """创建剪辑任务"""
        log_info("创建剪辑任务...")

        # 构建视频信息
        videos = []
        for video_path in video_paths:
            videos.append({
                'name': video_path.name,
                'path': str(video_path)
            })

        payload = {
            "session_id": session_id,
            "videos": videos,
            "music": str(music_path) if music_path else None,
            "config": config or {},
            "use_vision": use_vision  # 使用 GLM-4V 视觉分析
        }

        try:
            response = requests.post(
                f"{self.api_url}/tasks",
                json=payload,
                timeout=120
            )

            if response.status_code == 200:
                data = response.json()
                task_id = data.get('task_id')

                log_success(f"任务创建成功: task_id={task_id}")
                log_info(f"状态: {data.get('status')}")
                log_info(f"消息: {data.get('message')}")

                # 开始等待任务完成
                if task_id:
                    self.wait_for_task_completion(task_id)

                return data
            else:
                log_error(f"任务创建失败: {data}")
                return None

        except requests.exceptions.ConnectionError as e:
            log_error(f"连接失败: {e}")
            return None
        except requests.exceptions.Timeout as e:
            log_error(f"请求超时: {e}")
            return None
        except Exception as e:
            log_error(f"未知错误: {e}")
            return None

    def wait_for_task_completion(self, task_id, check_interval=3):
        """等待任务完成"""
        log_info(f"等待任务 {task_id[:8]} 完成...")

        start_time = time.time()

        while time.time() - start_time < TIMEOUT:
            try:
                response = requests.get(
                    f"{self.api_url}/tasks/{task_id}",
                    timeout=30
                )

                if response.status_code == 200:
                    data = response.json()
                    status = data.get('status', 'unknown')
                    progress = data.get('progress', 0)
                    message = data.get('message', '')
                    result = data.get('result')

                    log_info(f"状态: {status} | 进度: {progress:.0f}% | {message}")

                    if status == 'completed' and result:
                        log_success(f"任务完成!")
                        log_info(f"  输出文件: {result['output_file']}")

                        # 下载视频
                        output_file = result['output_file']
                        download_url = f"{self.server_url}/api/download/{output_file}"
                        self.download_video(download_url, f"output_{task_id[:8]}.mp4")

                        return True
                    elif status in ['failed', 'cancelled']:
                        log_error(f"任务失败: {status}")
                        log_error(f"  错误: {data.get('error', 'unknown')}")
                        return False

                # 检查间隔
                time.sleep(check_interval)

            except requests.exceptions.ConnectionError as e:
                log_error(f"连接失败: {e}")
                time.sleep(RETRY_DELAY)
                continue

            except requests.exceptions.Timeout as e:
                log_error(f"请求超时: {e}")
                time.sleep(RETRY_DELAY)
                continue

            except Exception as e:
                log_error(f"未知错误: {e}")
                time.sleep(RETRY_DELAY)
                continue

        log_error(f"等待超时: {TIMEOUT} 秒")
        return False

    def download_video(self, download_url, output_filename):
        """下载视频"""
        log_info(f"下载视频: {output_filename}...")

        try:
            response = requests.get(
                download_url,
                timeout=300,
                stream=True
            )

            if response.status_code == 200:
                total_size = int(response.headers.get('content-length', 0))
                downloaded = 0

                # 保存到本地
                with open(output_filename, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                        downloaded += len(chunk)
                        progress = (downloaded / total_size) * 100
                        if downloaded % 10 == 0:  # 每 10% 显示一次
                            log_info(f"下载进度: {progress:.0f}%")

                log_success(f"下载完成: {output_filename}")
                return True
            else:
                log_error(f"下载失败: {response.status_code}")
                return False

        except Exception as e:
            log_error(f"下载错误: {e}")
            return False


# ==================== 使用示例 ====================
def example_basic_workflow():
    """基础工作流示例"""
    log("=" * 60)
    log("🎬 视频剪辑 - 基础工作流")
    log("=" * 60)

    # 1. 初始化客户端
    client = VideoEditorClient()

    # 2. 检查服务器状态
    if not client.check_server_status():
        log_error("无法连接到服务器，请检查网络配置")
        return

    # 3. 获取视频文件
    input_dir = Path("inputs")
    video_files = list(input_dir.glob("*.mp4")) + \
                 list(input_dir.glob("*.mov")) + \
                 list(input_dir.glob("*.MOV"))

    if not video_files:
        log_error("未找到视频文件，请将视频放入 inputs/ 目录")
        return

    log_info(f"找到 {len(video_files)} 个视频文件")

    # 4. 上传视频（只上传前 2 个作为测试）
    test_videos = video_files[:2]
    upload_result = client.upload_videos(test_videos)

    if not upload_result:
        log_error("视频上传失败")
        return

    session_id = upload_result['session_id']

    # 5. 分析视频
    log_info("开始分析视频...")
    analysis_result = client.analyze_videos(session_id, use_vision=True)

    if not analysis_result:
        log_error("视频分析失败")
        return

    # 6. 创建任务
    log_info("创建剪辑任务...")
    task_result = client.create_task(
        session_id=session_id,
        video_paths=test_videos,
        config={
            'output_duration': 30,  # 测试用 30 秒
            'music_volume': 0.3
        },
        use_vision=True
    )

    if not task_result:
        log_error("任务创建失败")
        return

    task_id = task_result.get('task_id')

    # 7. 等待任务完成
    log_success("任务创建成功，正在处理...")
    client.wait_for_task_completion(task_id)

    log_success("工作流完成!")


def example_test_connection():
    """只测试连接"""
    log("=" * 60)
    log("🔗 连接测试")
    log("=" * 60)

    client = VideoEditorClient()
    client.check_server_status()

    log_info("\n💡 测试完成！")
    log_info("如果看到服务器状态信息，说明连接正常")
    log_info("如果连接失败，请检查以下问题：")
    log_info("  1. 服务器是否运行（python web_app_multimodal.py）")
    log_info("  2. IP 地址是否正确（用 10.10.100.72:5001 而不是 198.18.0.1:5001）")
    log_info("  3. 防火墙是否开放 Python 的入站连接")
    log_info("  4. 两台电脑是否在同一局域网")


def main():
    """主函数"""
    log("\n" + "=" * 60)
    log("🎬 视频剪辑远程客户端")
    log("=" * 60)

    log_info(f"服务器地址: {SERVER_URL}")
    log_info(f"超时时间: {TIMEOUT} 秒")
    log_info(f"重试延迟: {RETRY_DELAY} 秒")

    log("\n" + "=" * 60)
    log("📋 可用命令")
    log("=" * 60)
    log("python3 client_example.py                    # 完整工作流")
    log("python3 client_example.py test_connection # 只测试连接")
    log("=" * 60 + "\n")

    # 检查参数
    if len(sys.argv) > 1:
        command = sys.argv[1]

        if command == "test":
            example_test_connection()
        elif command == "run":
            example_basic_workflow()
        else:
            log_error(f"未知命令: {command}")
            log_info("可用命令: test, run")
    else:
        # 默认测试连接
        example_test_connection()


if __name__ == "__main__":
    main()
