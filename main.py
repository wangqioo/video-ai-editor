"""
主程序 - Vlog 智能混剪工具
"""
import sys
from pathlib import Path
from typing import List, Optional

from config import Config
from video_analyzer import VideoAnalyzer
from video_editor import VideoEditor
from music_library import MusicLibrary


def print_banner():
    """打印横幅"""
    banner = """
╔════════════════════════════════════════════════════╗
║      Vlog 智能混剪工具 v1.0                         ║
║      AI Video Editor                                ║
╚════════════════════════════════════════════════════╝
    """
    print(banner)


def select_videos() -> List[Path]:
    """
    选择视频文件

    Returns:
        视频文件路径列表
    """
    # 首先尝试自动扫描 inputs 目录
    inputs_videos = _scan_inputs_dir()

    if inputs_videos:
        print(f"\n📂 自动找到 {len(inputs_videos)} 个视频文件:")
        for video in inputs_videos:
            size_mb = video.stat().st_size / 1024 / 1024
            print(f"   - {video.name} ({size_mb:.1f} MB)")

        choice = input("\n是否使用这些视频？(Y/n): ").strip().lower()
        if choice != 'n':
            return inputs_videos[:Config.MAX_INPUT_VIDEOS]

    # 手动选择
    print(f"\n📂 请选择要混剪的视频文件（最多 {Config.MAX_INPUT_VIDEOS} 个）")
    print("   支持拖拽多个视频，或逐个输入路径")
    print("   输入 'done' 完成选择")

    videos = []

    while len(videos) < Config.MAX_INPUT_VIDEOS:
        prompt = f"\n视频路径 ({len(videos) + 1}/{Config.MAX_INPUT_VIDEOS}): " if videos else "视频路径: "
        user_input = input(prompt).strip().strip('"').strip("'")

        if not user_input:
            continue

        # 检查是否完成
        if user_input.lower() in ['done', '完成', 'q', 'quit']:
            break

        # 处理拖拽路径
        if user_input.startswith('file://'):
            user_input = user_input[7:]

        video_path = Path(user_input).expanduser()

        if not video_path.exists():
            print(f"⚠️ 文件不存在: {user_input}")
            continue

        if not video_path.is_file():
            print(f"⚠️ 不是文件: {user_input}")
            continue

        # 检查是否是视频文件
        video_extensions = {'.mp4', '.mov', '.avi', '.mkv', '.flv', '.wmv', '.m4v'}
        if video_path.suffix.lower() not in video_extensions:
            print(f"⚠️ 不支持的视频格式: {video_path.suffix}")
            print(f"   支持格式: {', '.join(video_extensions)}")
            continue

        # 检查是否已经添加
        if video_path in videos:
            print(f"⚠️ 视频已添加: {video_path.name}")
            continue

        videos.append(video_path)
        print(f"✅ 已添加: {video_path.name}")

    return videos


def _scan_inputs_dir() -> List[Path]:
    """
    扫描 inputs 目录

    Returns:
        视频文件路径列表
    """
    if not Config.INPUT_DIR.exists():
        return []

    video_extensions = {'.mp4', '.mov', '.avi', '.mkv', '.flv', '.wmv', '.m4v'}
    videos = []

    for file in Config.INPUT_DIR.iterdir():
        if file.is_file() and file.suffix.lower() in video_extensions:
            videos.append(file)

    return sorted(videos)


def select_music() -> Path:
    """
    选择背景音乐

    Returns:
        音乐文件路径，如果不选择则返回 None
    """
    library = MusicLibrary()

    if not library.list_music():
        print("\n🎵 音乐库为空，将不添加背景音乐")
        print(f"   如需音乐，请将音乐文件放入 {Config.MUSIC_DIR} 目录")
        return None

    print("\n🎵 可用音乐:")
    for i, music in enumerate(library.list_music(), 1):
        print(f"   {i}. {music}")

    print(f"\n   0. 不使用音乐")

    choice = input("   选择音乐（输入编号）: ").strip()

    if not choice or choice == '0':
        return None

    try:
        index = int(choice) - 1
        music_files = library.music_files

        if 0 <= index < len(music_files):
            selected = music_files[index]
            print(f"✅ 已选择: {selected.name}")
            return selected
        else:
            print(f"⚠️ 无效选择，将不使用音乐")
            return None
    except ValueError:
        print(f"⚠️ 无效选择，将不使用音乐")
        return None


def show_summary(videos: List[Path], music: Optional[Path]):
    """显示摘要"""
    total_size = sum(v.stat().st_size for v in videos) / 1024 / 1024
    total_duration = 0  # 需要分析才能获取

    print("\n" + "=" * 50)
    print("📋 摘要")
    print("=" * 50)
    print(f"📹 视频数量: {len(videos)}")
    print(f"📦 总大小: {total_size:.1f} MB")
    print(f"🎵 背景音乐: {music.name if music else '无'}")
    print(f"⏱️  目标时长: {Config.OUTPUT_DURATION} 秒")
    print("=" * 50)


def confirm() -> bool:
    """确认是否继续"""
    choice = input("\n确认开始混剪？(Y/n): ").strip().lower()
    return choice != 'n'


def main():
    """主函数"""
    print_banner()

    # 验证配置
    try:
        Config.validate()
        Config.ensure_dirs()
    except ValueError as e:
        print(f"❌ 配置错误: {e}")
        print("\n💡 请检查 .env 文件中的配置")
        sys.exit(1)

    # 选择视频
    videos = select_videos()

    if not videos:
        print("❌ 未选择视频")
        sys.exit(0)

    # 选择音乐
    music = select_music()

    # 显示摘要
    show_summary(videos, music)

    # 确认
    if not confirm():
        print("❌ 已取消")
        sys.exit(0)

    # 开始处理
    print("\n🚀 开始处理...")

    # 1. 分析视频
    print("\n📊 步骤 1/3: 分析视频")
    analyzer = VideoAnalyzer()
    analyses = analyzer.analyze_batch(videos)

    # 显示分析结果
    print("\n📊 分析结果:")
    for analysis in analyses:
        print(f"\n{analysis['name']}:")
        print(f"  时长: {analysis['duration']:.1f}s")
        print(f"  情绪: {analysis['mood']}")
        print(f"  评分: {analysis['score']}/10")
        print(f"  描述: {analysis['description'][:50]}...")

    # 2. 剪辑视频
    print("\n🎬 步骤 2/3: 剪辑视频")
    editor = VideoEditor()
    output_path = editor.edit(analyses, music)

    # 3. 完成
    print("\n✅ 步骤 3/3: 完成")
    print(f"\n🎉 混剪完成！")
    print(f"📁 输出路径: {output_path}")

    print("\n" + "=" * 50)
    print("💡 提示")
    print("=" * 50)
    print("1. 可以在 outputs/ 目录找到输出视频")
    print("2. 视频已添加转场和特效")
    print("3. 如需调整，请修改 config.py 中的参数")
    print("=" * 50)


if __name__ == "__main__":
    main()
