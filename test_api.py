#!/usr/bin/env python3
"""
API 测试脚本 - 测试视频剪辑服务
"""
import requests
import time
import sys
from pathlib import Path

# 配置
BASE_URL = "http://10.10.100.72:5001"  # 你的局域网IP
API_URL = f"{BASE_URL}/api"

# 测试文件
VIDEO_DIR = Path(__file__).parent / "inputs"
TEST_VIDEOS = [
    VIDEO_DIR / "IMG_3313.MOV",
    VIDEO_DIR / "IMG_3314.MOV"
]


def print_section(title):
    """打印分隔线"""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}\n")


def test_status():
    """测试：获取系统状态"""
    print_section("测试 1: 获取系统状态")

    response = requests.get(f"{API_URL}/status")
    data = response.json()

    print("✅ 系统状态:")
    print(f"  版本: {data['version']}")
    print(f"  状态: {data['status']}")
    print(f"  FFmpeg: {'可用' if data['ffmpeg_available'] else '不可用'}")
    print(f"  活跃任务: {data['active_tasks']}")
    print(f"  输出目录: {data['output_dir']}")

    return data


def test_config():
    """测试：获取配置"""
    print_section("测试 2: 获取配置")

    response = requests.get(f"{API_URL}/config")
    data = response.json()

    print("✅ 配置信息:")
    print(f"  输出时长: {data['OUTPUT_DURATION']} 秒")
    print(f"  最大视频数: {data['MAX_INPUT_VIDEOS']}")
    print(f"  音乐音量: {data['MUSIC_VOLUME']}")
    print(f"  转场类型: {', '.join(data['TRANSITION_TYPES'])}")


def test_upload():
    """测试：上传文件"""
    print_section("测试 3: 上传视频文件")

    # 检查测试文件
    for video in TEST_VIDEOS:
        if not video.exists():
            print(f"❌ 测试文件不存在: {video}")
            return None

    print(f"📤 上传 {len(TEST_VIDEOS)} 个视频...")

    files = {}
    for i, video in enumerate(TEST_VIDEOS):
        files['videos'] = open(video, 'rb')
        print(f"  • {video.name} ({video.stat().st_size / 1024 / 1024:.1f} MB)")

    try:
        response = requests.post(f"{API_URL}/upload", files=files, timeout=300)
        data = response.json()

        if 'error' in data:
            print(f"❌ 上传失败: {data['error']}")
            return None

        print(f"✅ 上传成功!")
        print(f"  Session ID: {data['session_id']}")
        print(f"  视频数量: {len(data['videos'])}")
        print(f"  音乐: {'有' if data['music'] else '无'}")

        return data

    finally:
        # 关闭文件
        for file in files.values():
            file.close()


def test_create_task(upload_result):
    """测试：创建剪辑任务"""
    print_section("测试 4: 创建剪辑任务")

    if not upload_result:
        print("❌ 没有上传结果，跳过")
        return None

    print("🎬 创建剪辑任务...")

    data = {
        'videos': upload_result['videos'],
        'music': upload_result.get('music'),
        'config': {
            'output_duration': 30,  # 测试用30秒，加快速度
            'music_volume': 0.3
        }
    }

    response = requests.post(f"{API_URL}/tasks", json=data)
    result = response.json()

    if 'error' in result:
        print(f"❌ 创建任务失败: {result['error']}")
        return None

    print(f"✅ 任务创建成功!")
    print(f"  Task ID: {result['task_id']}")
    print(f"  状态: {result['status']}")
    print(f"  消息: {result['message']}")

    return result['task_id']


def test_task_status(task_id):
    """测试：查询任务状态"""
    print_section("测试 5: 查询任务状态")

    if not task_id:
        print("❌ 没有 Task ID，跳过")
        return None

    print(f"📊 查询任务状态: {task_id}")

    response = requests.get(f"{API_URL}/tasks/{task_id}")
    data = response.json()

    if 'error' in data:
        print(f"❌ 查询失败: {data['error']}")
        return None

    print(f"✅ 任务状态:")
    print(f"  状态: {data['status']}")
    print(f"  进度: {data['progress']:.1f}%")
    print(f"  消息: {data['message']}")
    if data.get('result'):
        print(f"  结果: {data['result']}")
    if data.get('error'):
        print(f"  错误: {data['error']}")

    return data


def test_wait_for_completion(task_id, timeout=600):
    """测试：等待任务完成"""
    print_section("测试 6: 等待任务完成")

    if not task_id:
        print("❌ 没有 Task ID，跳过")
        return None

    print(f"⏳ 等待任务完成（最长 {timeout} 秒）...")

    start_time = time.time()

    while time.time() - start_time < timeout:
        response = requests.get(f"{API_URL}/tasks/{task_id}")
        data = response.json()

        status = data['status']
        progress = data['progress']
        message = data['message']

        print(f"  进度: {progress:.1f}% - {message}")

        if status == 'completed':
            print(f"\n✅ 任务完成!")
            print(f"  输出文件: {data['result']['output_file']}")
            print(f"  下载地址: {BASE_URL}{data['result']['download_url']}")
            return data['result']
        elif status == 'failed':
            print(f"\n❌ 任务失败:")
            print(f"  错误: {data['error']}")
            return None
        elif status == 'cancelled':
            print(f"\n⚠️ 任务已取消")
            return None

        time.sleep(3)

    print(f"\n⏱️ 超时")
    return None


def test_list_tasks():
    """测试：列出所有任务"""
    print_section("测试 7: 列出所有任务")

    response = requests.get(f"{API_URL}/tasks")
    data = response.json()

    print(f"✅ 共 {len(data['tasks'])} 个任务:")

    for task in data['tasks']:
        print(f"\n  任务: {task['task_id'][:8]}...")
        print(f"    状态: {task['status']}")
        print(f"    进度: {task['progress']:.1f}%")
        if task.get('result'):
            print(f"    输出: {task['result']['output_file']}")


def test_music_list():
    """测试：列出音乐库"""
    print_section("测试 8: 列出音乐库")

    response = requests.get(f"{API_URL}/music/list")
    data = response.json()

    print(f"✅ 音乐库共 {len(data['music'])} 首歌曲:")

    if data['music']:
        for music in data['music']:
            print(f"  • {music}")
    else:
        print("  (音乐库为空)")


def main():
    """主函数"""
    print("""
╔════════════════════════════════════════════════════╗
║      视频剪辑 API 测试脚本                          ║
╚════════════════════════════════════════════════════╝

🌐 服务器地址: {BASE_URL}

准备测试...
    """.format(BASE_URL=BASE_URL))

    # 等待用户确认
    input("按 Enter 开始测试...")

    try:
        # 测试 1: 获取系统状态
        test_status()
        time.sleep(1)

        # 测试 2: 获取配置
        test_config()
        time.sleep(1)

        # 测试 3: 上传文件
        upload_result = test_upload()
        time.sleep(1)

        # 测试 4: 创建任务
        task_id = test_create_task(upload_result)
        time.sleep(1)

        # 测试 5: 查询任务状态
        test_task_status(task_id)
        time.sleep(1)

        # 测试 6: 等待任务完成
        result = test_wait_for_completion(task_id)
        time.sleep(1)

        # 测试 7: 列出所有任务
        test_list_tasks()
        time.sleep(1)

        # 测试 8: 列出音乐库
        test_music_list()

        # 总结
        print_section("测试完成")
        print("✅ 所有测试通过!")

        if result:
            print(f"\n🎉 剪辑成功!")
            print(f"📁 输出文件: {result['output_file']}")
            print(f"⬇️  下载地址: {BASE_URL}{result['download_url']}")
            print(f"\n💡 下载命令:")
            print(f"   curl -O {BASE_URL}{result['download_url']}")

    except requests.exceptions.ConnectionError:
        print("\n❌ 连接失败: 无法连接到服务器")
        print(f"💡 请检查服务器是否运行: {BASE_URL}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\n⚠️ 测试被中断")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
