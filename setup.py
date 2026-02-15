#!/usr/bin/env python3
"""
快速设置脚本
"""
import subprocess
import sys
from pathlib import Path


def run_command(cmd, description):
    """运行命令并显示结果"""
    print(f"\n🔄 {description}...")
    print(f"   {cmd}")

    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"❌ 失败: {result.stderr}")
        return False

    print(f"✅ {description} 完成")
    return True


def check_ffmpeg():
    """检查 FFmpeg"""
    print("\n🔍 检查 FFmpeg...")

    result = subprocess.run(['which', 'ffmpeg'], capture_output=True, text=True)

    if result.returncode == 0:
        ffmpeg_path = result.stdout.strip()
        print(f"✅ FFmpeg 已安装: {ffmpeg_path}")
        return True
    else:
        print("❌ 未找到 FFmpeg")
        print("\n💡 安装方法:")
        print("   macOS: brew install ffmpeg")
        print("   Ubuntu: sudo apt install ffmpeg")
        print("   或访问: https://ffmpeg.org/download.html")
        return False


def main():
    print("""
╔════════════════════════════════════════════════════╗
║      Vlog 智能混剪工具 - 快速设置                  ║
╚════════════════════════════════════════════════════╝
    """)

    # 检查 FFmpeg
    if not check_ffmpeg():
        print("\n⚠️ 请先安装 FFmpeg")
        print("   安装完成后重新运行此脚本")
        sys.exit(1)

    # 检查 Python 版本
    if sys.version_info < (3, 8):
        print("❌ Python 版本过低，需要 Python 3.8+")
        sys.exit(1)

    print(f"✅ Python 版本: {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")

    # 创建虚拟环境
    if not Path("venv").exists():
        run_command(
            "python3 -m venv venv",
            "创建虚拟环境"
        )
    else:
        print("✅ 虚拟环境已存在")

    # 安装依赖
    venv_python = "venv/bin/python" if Path("venv/bin/python").exists() else "venv/Scripts/python.exe"

    print("\n📦 安装 Python 依赖...")
    result = subprocess.run(
        f"{venv_python} -m pip install -r requirements.txt",
        shell=True
    )

    if result.returncode != 0:
        print("❌ 依赖安装失败")
        sys.exit(1)

    # 验证配置
    print("\n🔍 验证配置...")
    result = subprocess.run(
        f"{venv_python} config.py",
        shell=True
    )

    print("""
╔════════════════════════════════════════════════════╗
║              ✅ 设置完成！                         ║
╚════════════════════════════════════════════════════╝

🚀 运行程序:

    macOS/Linux:
    source venv/bin/activate
    python main.py

    Windows:
    venv\\Scripts\\activate
    python main.py

📖 更多信息请查看 README.md

🎵 添加音乐:
   将音乐文件放入 music/ 目录

📹 输入视频:
   将视频文件拖拽到终端，或放在 inputs/ 目录
    """)


if __name__ == "__main__":
    main()
