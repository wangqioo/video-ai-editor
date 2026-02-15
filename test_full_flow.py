#!/usr/bin/env python3
"""
完整流程测试 - 从上传到下载的全流程测试
"""
import requests
import sys
import time
import os
from pathlib import Path


# ==================== 配置 ====================
SERVER_URL = "http://10.10.100.72:5001"  # 使用真实局域网 IP
TIMEOUT = 600  # 总超时时间（秒）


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


def log_info(message):
    """打印信息日志"""
    log(f"ℹ️  {message}")


def log_warning(message):
    """打印警告日志"""
    log(f"⚠️  {message}")


def log_section(title):
    """打印分隔线"""
    log("")
    log("=" * 60)
    log(f"  {title}")
    log("=" * 60)
    log("")


# ==================== API 客户端 ====================
class VideoEditorClient:
    """视频剪辑远程客户端"""

    def __init__(self, server_url=SERVER_URL):
        self.server_url = server_url.rstrip('/')
        self.api_url = f"{self.server_url}/api"
        self.session_id = None
        self.video_paths = []

    def test_server_status(self):
        """测试 1: 检查服务器状态"""
        log_section("测试 1/7: 服务器状态")

        try:
            response = requests.get(f"{self.api_url}/status", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                log_success(f"服务器状态: {data['status']}")
                log_info(f"  版本: {data.get('version', 'unknown')}")
                log_info(f"  FFmpeg: {'可用' if data.get('ffmpeg_available') else '不可用'}")
                log_info(f"  多模态功能: {data.get('multimodal_features', {})}")
                return True
            else:
                log_error(f"服务器返回错误: {response.status_code}")
                log_error(f"  响应: {response.text[:200]}")
                return False

        except requests.exceptions.ConnectionError as e:
            log_error(f"连接失败: 无法连接到服务器")
            log_warning(f"  错误: {e}")
            return False
        except Exception as e:
            log_error(f"未知错误: {e}")
            return False

    def upload_videos(self, video_files):
        """测试 2: 上传视频"""
        log_section("测试 2/7: 上传视频")

        if not video_files:
            log_error("未找到视频文件")
            return None

        log_info(f"找到 {len(video_files)} 个视频文件")

        for video_path in video_files:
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
                    self.session_id = data.get('session_id')
                    uploaded_videos = data.get('videos', [])
                    
                    # 保存上传的路径（用于后续创建任务）
                    self.video_paths = [v['path'] for v in uploaded_videos]
                    
                    log_success(f"  上传成功: session_id={self.session_id}")
                    log_info(f"  视频数量: {len(uploaded_videos)}")
                    return True
                else:
                    log_error(f"  上传失败: {response.status_code}")
                    log_error(f"  错误: {response.text[:200]}")
                    return False

            except requests.exceptions.ConnectionError as e:
                log_error(f"  连接错误: {video_path.name}")
                return None
            except requests.exceptions.Timeout as e:
                log_error(f"  上传超时: {video_path.name}")
                return None
            except Exception as e:
                log_error(f"  未知错误: {video_path.name}: {e}")
                return None

        return True

    def analyze_videos(self, use_vision=True):
        """测试 3: 分析视频（使用 GLM-4V 视觉分析）"""
        log_section(f"测试 3/7: 视频分析（视觉分析: {use_vision}）")

        if not self.session_id or not self.video_paths:
            log_error("请先上传视频")
            return None

        try:
            payload = {
                "session_id": self.session_id,
                "videos": self.video_paths,  # 使用字符串路径
                "use_vision": use_vision  # 启用 GLM-4V 视觉分析
            }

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
                    log_info(f"  分析方法: {data.get('method', 'unknown')}")
                    log_info(f"  分析数量: {len(analyses)}")

                    for i, analysis in enumerate(analyses):
                        log_info(f"  视频 {i+1}:")
                        log_info(f"    名称: {analysis['name']}")
                        log_info(f"    时长: {analysis['duration']:.1f}s")
                        log_info(f"    情绪: {analysis['mood']}")
                        log_info(f"    评分: {analysis['score']}/10")
                        log_info(f"    描述: {analysis['description'][:50]}...")
                    
                    return True
                else:
                    log_error(f"分析失败: {data.get('error', 'unknown')}")
                    return False

            else:
                log_error(f"分析请求失败: {response.status_code}")
                log_error(f"  错误: {response.text[:200]}")
                return False

        except requests.exceptions.ConnectionError as e:
            log_error(f"连接失败: {e}")
            return False
        except requests.exceptions.Timeout as e:
            log_error(f"分析超时: {e}")
            return False
        except Exception as e:
            log_error(f"未知错误: {e}")
            return False

    def create_task(self):
        """测试 4: 创建剪辑任务"""
        log_section("测试 4/7: 创建剪辑任务")

        if not self.session_id or not self.video_paths:
            log_error("请先上传并分析视频")
            return None

        try:
            payload = {
                "session_id": self.session_id,
                "videos": self.video_paths,  # 使用字符串路径
                "use_vision": True,  # 使用视觉分析
                "config": {
                    "output_duration": 30,  # 测试用 30 秒
                    "music_volume": 0.3
                }
            }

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
                return True
            else:
                log_error(f"任务创建失败: {response.status_code}")
                log_error(f"  错误: {response.text[:200]}")
                return False

        except requests.exceptions.ConnectionError as e:
            log_error(f"连接失败: {e}")
            return False
        except requests.exceptions.Timeout as e:
            log_error(f"请求超时: {e}")
            return False
        except Exception as e:
            log_error(f"未知错误: {e}")
            import traceback
            traceback.print_exc()
            return False

    def wait_for_completion(self, check_interval=5, timeout=300):
        """测试 5: 等待任务完成"""
        log_section("测试 5/7: 等待任务完成")

        if not hasattr(self, 'task_id'):
            log_error("请先创建任务")
            return False

        log_info(f"等待任务: {self.task_id} 完成...")
        log_info(f"  检查间隔: {check_interval} 秒")
        log_info(f"  总超时: {timeout} 秒")

        start_time = time.time()

        while time.time() - start_time < timeout:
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
                        
                        # 尝试下载视频
                        return self.download_video(result['output_file'], f"test_output_{self.task_id[:8]}.mp4")
                    elif status in ['failed', 'cancelled']:
                        log_error(f"任务失败: {status}")
                        log_info(f"  错误信息: {data.get('error', 'unknown')}")
                        return False

                # 检查间隔
                time.sleep(check_interval)

            except requests.exceptions.ConnectionError as e:
                log_error(f"连接失败: {e}")
                time.sleep(check_interval)
                continue

            except requests.exceptions.Timeout as e:
                log_error(f"请求超时: {e}")
                time.sleep(check_interval)
                continue

            except Exception as e:
                log_error(f"未知错误: {e}")
                time.sleep(check_interval)
                continue

        log_error("等待超时")
        return False

    def download_video(self, filename, output_filename):
        """测试 6: 下载视频"""
        log_section(f"测试 6/7: 下载视频")

        log_info(f"  文件: {filename}")
        log_info(f"  保存为: {output_filename}")

        try:
            download_url = f"{self.server_url}/api/download/{filename}"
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

    def run_full_test(self):
        """运行完整测试"""
        log("=" * 60)
        log("🎬 视频剪辑 - 完整流程测试")
        log("=" * 60)
        log("")
        log("📍 服务器信息:")
        log(f"   地址: {SERVER_URL}")
        log("")
        log("📋 测试流程:")
        log("   1. 服务器状态")
        log("   2. 上传视频")
        log("   3. 分析视频（启用 GLM-4V 视觉分析）")
        log("   4. 创建剪辑任务")
        log("   5. 等待任务完成")
        log("   6. 下载输出视频")
        log("")

        input("按 Enter 开始测试...")

        # 测试 1: 服务器状态
        if not self.test_server_status():
            log_error("服务器状态测试失败")
            return

        # 测试 2: 上传视频
        input("按 Enter 上传视频...")
        
        # 自动查找测试视频
        input_dir = Path("inputs")
        video_files = list(input_dir.glob("*.mp4")) + \
                     list(input_dir.glob("*.mov")) + \
                     list(input_dir.glob("*.MOV"))
        
        if not video_files:
            log_error("未找到视频文件")
            log_info("请将测试视频放入 inputs/ 目录")
            return

        log_info(f"找到 {len(video_files)} 个视频文件")

        if not self.upload_videos(video_files):
            log_error("视频上传失败")
            return

        # 测试 3: 分析视频
        input("按 Enter 分析视频...")
        if not self.analyze_videos(use_vision=True):
            log_error("视频分析失败")
            return

        # 测试 4: 创建任务
        input("按 Enter 创建剪辑任务...")
        if not self.create_task():
            log_error("任务创建失败")
            return

        # 测试 5: 等待完成
        input("按 Enter 等待任务完成...")
        success = self.wait_for_completion()

        if success:
            log_section("✅ 所有测试通过！")
            log("🎉 完整流程测试成功！")
            log("")
            log("💡 结论:")
            log("   1. 服务器连接正常")
            log("   2. 视频上传功能正常")
            log("   3. 视觉分析功能正常")
            log("   4. 任务创建功能正常")
            log("   5. 任务管理功能正常")
            log("   6. 视频下载功能正常")
            log("")
            log("🚀 系统已准备好，可以使用！")
        else:
            log_section("❌ 测试失败")
            log("💡 可能的问题:")
            log("   1. 视觉分析可能需要较长时间")
            log("   2. FFmpeg 是否正确安装")
            log("   3. 网络连接是否稳定")
            log("")
            log("📞 需要帮助？")
            log("   1. 查看服务器日志")
            log("   2. 联系服务器管理员")


# ==================== 主函数 ====================
def main():
    log("")
    log("=" * 60)
    log("🎬 视频剪辑 - 远程客户端（完整流程测试）")
    log("=" * 60)
    log("")
    log(f"📍 服务器地址: {SERVER_URL}")
    log(f"⏱️  总超时时间: {TIMEOUT} 秒")
    log("")

    client = VideoEditorClient()
    client.run_full_test()


if __name__ == "__main__":
    main()
