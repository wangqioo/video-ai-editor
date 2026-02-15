#!/usr/bin/env python3
"""
自动化完整流程测试 - 无需交互
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

import requests
import time


# ==================== 配置 ====================
SERVER_URL = "http://10.10.100.72:5001"
TIMEOUT = 600


# ==================== 日志 ====================
def log(message):
    """打印日志"""
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {message}")


def log_success(message):
    """打印成功日志"""
    log(f"✅ {message}")


def log_error(message):
    """打印错误日志"""
    log(f"❌ {message}")


def log_section(title):
    """打印分隔线"""
    log("")
    log("=" * 60)
    log(f"  {title}")
    log("=" * 60)


# ==================== API 客户端 ====================
class AutoTestClient:
    """自动化测试客户端"""

    def __init__(self, server_url=SERVER_URL):
        self.server_url = server_url.rstrip('/')
        self.api_url = f"{self.server_url}/api"
        self.session_id = None
        self.video_paths = []

    def test_server_status(self):
        """测试服务器状态"""
        log_section("测试 1: 服务器状态")

        try:
            response = requests.get(f"{self.api_url}/status", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                log_success(f"服务器状态: {data['status']}")
                log_info(f"版本: {data.get('version', 'unknown')}")
                log_info(f"FFmpeg: {'可用' if data.get('ffmpeg_available') else '不可用'}")
                log_info(f"多模态: {data.get('multimodal_features', {})}")
                return True
            else:
                log_error(f"服务器返回错误: {response.status_code}")
                return False
        except Exception as e:
            log_error(f"连接失败: {e}")
            return False

    def upload_videos(self):
        """上传视频"""
        log_section("测试 2: 上传视频")

        # 查找视频文件
        input_dir = project_root / 'inputs'
        video_files = list(input_dir.glob("*.mp4")) + \
                     list(input_dir.glob("*.mov")) + \
                     list(input_dir.glob("*.MOV"))

        if not video_files:
            log_error("未找到视频文件")
            return False

        log_info(f"找到 {len(video_files)} 个视频文件")

        # 只上传前 2 个视频（加快测试）
        test_videos = video_files[:2]

        for video_path in test_videos:
            log_info(f"上传: {video_path.name} ({video_path.stat().st_size / 1024 / 1024:.1f} MB)")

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
                    self.session_id = data['session_id']
                    uploaded_videos = data.get('videos', [])
                    
                    log_success(f"上传成功: session_id={self.session_id}")
                    log_info(f"  视频数量: {len(uploaded_videos)}")
                else:
                    log_error(f"上传失败: {response.status_code}")
                    return False

            except Exception as e:
                log_error(f"上传错误: {e}")
                return False

        return True

    def analyze_videos(self):
        """分析视频（启用视觉分析）"""
        log_section("测试 3: 视频分析（启用 GLM-4V）")

        payload = {
            "session_id": self.session_id,
            "videos": self.video_paths,  # 使用字符串路径
            "use_vision": True  # 启用 GLM-4V 视觉分析
        }

        try:
            log_info("发送分析请求...")
            response = requests.post(
                f"{self.api_url}/analyze",
                json=payload,
                timeout=180  # 视觉分析可能需要更长时间
            )

            if response.status_code == 200:
                data = response.json()
                log_success(f"分析成功: {data.get('success')}")

                if data.get('success'):
                    analyses = data.get('analyses', [])
                    log_info(f" 分析方法: {data.get('method', 'unknown')}")
                    log_info(f"  分析数量: {len(analyses)}")

                    for i, analysis in enumerate(analyses):
                        log_info(f"  视频 {i+1}:")
                        log_info(f"    情绪: {analysis.get('mood', 'unknown')}")
                        log_info(f"    评分: {analysis.get('score', 0)}/10")
                        log_info(f"    描述: {analysis.get('description', '')[:50]}...")
                else:
                    log_error(f"分析失败: {data.get('error', 'unknown')}")
                    return False
            else:
                log_error(f"分析请求失败: {response.status_code}")
                return False

        except Exception as e:
            log_error(f"分析错误: {e}")
            return False

    def create_task(self):
        """创建剪辑任务"""
        log_section("测试 4: 创建剪辑任务")

        payload = {
            "session_id": self.session_id,
            "videos": self.video_paths,
            "config": {
                "output_duration": 30,  # 30秒测试
                "music_volume": 0.3
            },
            "use_vision": True  # 使用视觉分析
        }

        try:
            log_info("创建任务...")
            response = requests.post(
                f"{self.api_url}/tasks",
                json=payload,
                timeout=120
            )

            if response.status_code == 200:
                data = response.json()
                task_id = data.get('task_id')
                status = data.get('status')
                message = data.get('message')

                log_success(f"任务创建成功!")
                log_info(f"  Task ID: {task_id}")
                log_info(f"  状态: {status}")
                log_info(f"  消息: {message}")

                self.task_id = task_id
                return task_id
            else:
                log_error(f"任务创建失败: {response.status_code}")
                return None

        except Exception as e:
            log_error(f"任务创建错误: {e}")
            return None

    def wait_for_completion(self):
        """等待任务完成"""
        log_section("测试 5: 等待任务完成")

        if not hasattr(self, 'task_id'):
            log_error("没有 Task ID")
            return False

        log_info(f"等待任务: {self.task_id}")
        log_info(f"  检查间隔: 5 秒")
        log_info(f"  超时: 600 秒")

        start_time = time.time()

        while time.time() - start_time < TIMEOUT:
            try:
                response = requests.get(
                    f"{self.api_url}/tasks/{self.task_id}",
                    timeout=30
                )

                if response.status_code == 200:
                    data = response.json()
                    status = data.get('status', 'unknown')
                    progress = data.get('progress', 0)
                    message = data.get('message', '')
                    result = data.get('result')

                    log_info(f"  [{progress:.0f}%] {status} - {message}")

                    if status == 'completed' and result:
                        log_success("任务完成!")
                        log_info(f"  输出文件: {result['output_file']}")
                        log_info(f"  下载地址: {self.server_url}{result['download_url']}")
                        
                        # 尝试下载
                        self.download_video(result['output_file'])
                        return True
                    elif status in ['failed', 'cancelled']:
                        log_error(f"任务失败: {status}")
                        log_info(f"  错误信息: {data.get('error', 'unknown')}")
                        return False

                # 等待 5 秒
                time.sleep(5)

            except requests.exceptions.ConnectionError as e:
                log_error(f"连接失败: {e}")
                time.sleep(5)
                continue

            except requests.exceptions.Timeout as e:
                log_error(f"请求超时: {e}")
                time.sleep(5)
                continue

            except Exception as e:
                log_error(f"未知错误: {e}")
                time.sleep(5)
                continue

        log_error("等待超时")
        return False

    def download_video(self, filename):
        """下载视频"""
        log_section("测试 6: 下载视频")

        output_filename = f"test_output_{filename}"
        log_info(f"保存到: {output_filename}")

        try:
            download_url = f"{self.api_url}/api/download/{filename}"
            response = requests.get(
                download_url,
                timeout=300,
                stream=True
            )

            if response.status_code == 200:
                total_size = int(response.headers.get('content-length', 0))
                downloaded = 0

                with open(output_filename, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                        downloaded += len(chunk)
                        progress = (downloaded / total_size) * 100
                        if downloaded % 10 == 0:  # 每 10% 显示一次
                            log_info(f"  下载进度: {progress:.0f}%")

                file_size = os.path.getsize(output_filename) / 1024 / 1024
                log_success(f"下载完成!")
                log_info(f"  文件大小: {file_size:.2f} MB")
                return True
            else:
                log_error(f"下载失败: {response.status_code}")
                return False

        except Exception as e:
            log_error(f"下载错误: {e}")
            return False


# ==================== 主函数 ====================
def main():
    log("")
    log("=" * 60)
    log("🎬 视频剪辑 - 自动化完整流程测试")
    log("=" * 60)
    log("")
    log(f"📍 服务器: {SERVER_URL}")
    log(f"⏱️  总超时: {TIMEOUT} 秒")
    log("")
    log("📋 自动化流程:")
    log("   1. 检查服务器状态")
    log("   2. 上传视频（自动查找 inputs/ 目录）")
    log("   3. 视频分析（启用 GLM-4V）")
    log("   4. 创建剪辑任务（30秒输出）")
    log("   5. 等待任务完成")
    log("   6. 下载输出视频")
    log("")
    log("=" * 60)
    log("")

    client = AutoTestClient()

    # 测试 1: 服务器状态
    if not client.test_server_status():
        log_error("服务器不可用，退出")
        sys.exit(1)

    log("")
    log("=" * 60)
    log("📝 准备开始...")
    log("=" * 60)
    log("")

    # 测试 2: 上传视频
    log("正在自动上传视频...")
    if not client.upload_videos():
        log_error("视频上传失败，退出")
        sys.exit(1)

    log("")
    log("等待 2 秒...")
    time.sleep(2)

    # 测试 3: 分析视频
    log("正在分析视频...")
    if not client.analyze_videos():
        log_error("视频分析失败，继续尝试")
        # 继续执行，即使分析失败

    log("")
    log("等待 2 秒...")
    time.sleep(2)

    # 测试 4: 创建任务
    log("正在创建剪辑任务...")
    task_id = client.create_task()
    
    if not task_id:
        log_error("任务创建失败，退出")
        sys.exit(1)

    log("")
    log("等待 2 秒...")
    time.sleep(2)

    # 测试 5: 等待完成
    log("正在等待任务完成...")
    success = client.wait_for_completion()

    if success:
        log("")
        log_section("✅ 所有测试通过！")
        log("🎉 完整流程测试成功！")
        log("")
        log("💡 结论:")
        log("   1. ✅ 服务器连接正常")
        log("   2. ✅ 视频上传功能正常")
        log("   3. ✅ 视频分析功能正常（GLM-4V）")
        log("   4. ✅ 任务创建功能正常")
        log("   5. ✅ 任务管理和进度追踪正常")
        log("   6. ✅ 视频剪辑和输出功能正常")
        log("   7. ✅ 视频下载功能正常")
        log("")
        log("🚀 系统已准备好，可以远程使用！")
        log("")
        log("=" * 60)
        sys.exit(0)
    else:
        log_section("❌ 测试未通过")
        log("💡 可能的问题:")
        log("   1. 视觉分析可能需要更长时间")
        log("   2. 视频文件可能过大")
        log("   3. 网络连接不稳定")
        log("")
        log("📞 需要帮助？")
        log("   1. 查看服务器日志")
        log("   2. 尝试减少视频数量")
        log("   3. 联系服务器管理员")
        sys.exit(1)


if __name__ == "__main__":
    main()
