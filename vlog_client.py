#!/usr/bin/env python3
"""
Vlog 智能混剪 API 客户端
用于远程调用视频剪辑服务

使用方法:
    pip install requests
    python vlog_client.py video1.mp4 video2.mp4

参数:
    video1.mp4 video2.mp4 ...  要混剪的视频文件路径
    --server URL               服务器地址（默认 http://198.18.0.1:5001）
    --duration SECONDS         输出视频时长（默认 60 秒）
    --music FILE               背景音乐文件（可选）
    --output FILE              输出文件名（可选）
"""
import argparse
import requests
import time
import sys
from pathlib import Path


def check_server(server):
    """检查服务器连接"""
    try:
        resp = requests.get(f"{server}/api/status", timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            print(f"✅ 服务器连接成功")
            print(f"   版本: {data.get('version')}")
            print(f"   状态: {data.get('status')}")
            return True
    except Exception as e:
        print(f"❌ 无法连接服务器: {e}")
        return False


def upload_files(server, video_paths, music_path=None):
    """上传文件"""
    print(f"\n📤 上传文件...")
    
    files = []
    for path in video_paths:
        p = Path(path)
        if not p.exists():
            print(f"   ❌ 文件不存在: {path}")
            continue
        print(f"   📹 {p.name} ({p.stat().st_size / 1024 / 1024:.1f} MB)")
        files.append(('videos', (p.name, open(path, 'rb'))))
    
    if music_path:
        p = Path(music_path)
        if p.exists():
            print(f"   🎵 {p.name}")
            files.append(('music', (p.name, open(music_path, 'rb'))))
    
    if not files:
        print("❌ 没有有效的文件")
        return None
    
    try:
        resp = requests.post(f"{server}/api/upload", files=files, timeout=300)
        result = resp.json()
        
        # 关闭文件
        for _, (_, f) in files:
            f.close()
        
        if 'error' in result:
            print(f"❌ 上传失败: {result['error']}")
            return None
        
        print(f"✅ 上传成功")
        return result
    
    except Exception as e:
        print(f"❌ 上传失败: {e}")
        return None


def create_task(server, videos, music=None, duration=60):
    """创建剪辑任务"""
    print(f"\n🎬 创建剪辑任务...")
    print(f"   视频数量: {len(videos)}")
    print(f"   输出时长: {duration} 秒")
    
    data = {
        "videos": videos,
        "config": {
            "output_duration": duration
        }
    }
    
    if music:
        data["music"] = music
    
    try:
        resp = requests.post(f"{server}/api/tasks", json=data, timeout=30)
        result = resp.json()
        
        if result.get('success'):
            print(f"✅ 任务已创建: {result['task_id']}")
            return result['task_id']
        else:
            print(f"❌ 创建失败: {result.get('error')}")
            return None
    
    except Exception as e:
        print(f"❌ 创建失败: {e}")
        return None


def wait_for_task(server, task_id, timeout=600):
    """等待任务完成"""
    print(f"\n⏳ 处理中...")
    
    start_time = time.time()
    last_progress = -1
    
    while time.time() - start_time < timeout:
        try:
            resp = requests.get(f"{server}/api/tasks/{task_id}", timeout=10)
            task = resp.json()
            
            status = task.get('status', 'unknown')
            progress = int(task.get('progress', 0))
            message = task.get('message', '')
            result = task.get('result')
            
            # 只在进度变化时打印
            if progress != last_progress:
                bar = '█' * (progress // 5) + '░' * (20 - progress // 5)
                print(f"   [{bar}] {progress}% {message[:30]}")
                last_progress = progress
            
            # 完成判断：status == completed 或者 (进度100% 且有结果)
            if status == 'completed' or (progress >= 100 and result):
                print(f"\n✅ 处理完成！")
                return result
            
            elif status == 'failed':
                error = task.get('error', '未知错误')
                print(f"\n❌ 处理失败: {error[:100]}")
                return None
            
            time.sleep(2)
        
        except Exception as e:
            print(f"   ⚠️ 查询状态失败: {e}")
            time.sleep(3)
    
    print(f"\n❌ 任务超时")
    return None


def download_video(server, filename, output_path=None):
    """下载视频"""
    output_path = output_path or filename
    print(f"\n📥 下载视频: {filename}")
    
    try:
        resp = requests.get(f"{server}/api/download/{filename}", stream=True, timeout=300)
        
        if resp.status_code != 200:
            print(f"❌ 下载失败: HTTP {resp.status_code}")
            return None
        
        total_size = int(resp.headers.get('content-length', 0))
        downloaded = 0
        
        with open(output_path, 'wb') as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)
                downloaded += len(chunk)
                if total_size > 0:
                    percent = downloaded * 100 // total_size
                    bar = '█' * (percent // 5) + '░' * (20 - percent // 5)
                    print(f"\r   [{bar}] {percent}%", end='', flush=True)
        
        print(f"\n✅ 已保存: {output_path}")
        print(f"   大小: {Path(output_path).stat().st_size / 1024 / 1024:.1f} MB")
        return output_path
    
    except Exception as e:
        print(f"❌ 下载失败: {e}")
        return None


def main():
    parser = argparse.ArgumentParser(
        description='Vlog 智能混剪 API 客户端',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  %(prog)s video1.mp4 video2.mp4
  %(prog)s video1.mp4 video2.mp4 --duration 30
  %(prog)s video1.mp4 video2.mp4 --music bg.mp3 --output my_vlog.mp4
  %(prog)s *.mp4 --server http://192.168.1.100:5001
        '''
    )
    
    parser.add_argument('videos', nargs='+', help='视频文件路径')
    parser.add_argument('--server', default='http://10.10.100.72:5001', help='服务器地址')
    parser.add_argument('--duration', type=int, default=60, help='输出时长（秒）')
    parser.add_argument('--music', help='背景音乐文件')
    parser.add_argument('--output', help='输出文件名')
    
    args = parser.parse_args()
    
    print("=" * 50)
    print("🎬 Vlog 智能混剪客户端")
    print("=" * 50)
    
    # 1. 检查服务器
    if not check_server(args.server):
        sys.exit(1)
    
    # 2. 上传文件
    upload_result = upload_files(args.server, args.videos, args.music)
    if not upload_result:
        sys.exit(1)
    
    # 3. 创建任务
    task_id = create_task(
        args.server,
        upload_result['videos'],
        upload_result.get('music'),
        args.duration
    )
    if not task_id:
        sys.exit(1)
    
    # 4. 等待完成
    result = wait_for_task(args.server, task_id)
    if not result:
        sys.exit(1)
    
    # 5. 下载视频
    output_file = result.get('output_file')
    output_path = args.output or output_file
    
    if download_video(args.server, output_file, output_path):
        print("\n" + "=" * 50)
        print("🎉 混剪完成！")
        print("=" * 50)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
