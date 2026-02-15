"""
配置管理模块
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


class Config:
    """应用配置类"""

    # 智谱 AI 配置
    ZHIPU_API_KEY = os.getenv('ZHIPU_API_KEY')
    ZHIPU_MODEL = os.getenv('ZHIPU_MODEL', 'glm-4-flash')
    ZHIPU_API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"

    # 视频输出配置
    OUTPUT_DURATION = int(os.getenv('OUTPUT_DURATION', 60))  # 输出时长（秒）
    MAX_INPUT_VIDEOS = int(os.getenv('MAX_INPUT_VIDEOS', 10))  # 最多输入视频数量

    # 转场效果
    TRANSITION_TYPES = os.getenv('TRANSITION_TYPES', 'fade,dissolve,slide,wipe,zoom,blur,flash').split(',')

    # 音乐配置
    MUSIC_VOLUME = float(os.getenv('MUSIC_VOLUME', 0.3))  # 背景音乐音量 (0-1)
    MUSIC_FADE_IN = int(os.getenv('MUSIC_FADE_IN', 1))  # 音乐淡入时长（秒）
    MUSIC_FADE_OUT = int(os.getenv('MUSIC_FADE_OUT', 2))  # 音乐淡出时长（秒）

    # FFmpeg 路径
    FFMPEG_PATH = os.getenv('FFMPEG_PATH', 'ffmpeg')

    # 项目路径
    PROJECT_ROOT = Path(__file__).parent
    INPUT_DIR = PROJECT_ROOT / 'inputs'
    OUTPUT_DIR = PROJECT_ROOT / 'outputs'
    MUSIC_DIR = PROJECT_ROOT / 'music'
    TEMP_DIR = PROJECT_ROOT / 'temp'

    @classmethod
    def ensure_dirs(cls):
        """确保所有必要目录存在"""
        for dir_path in [cls.INPUT_DIR, cls.OUTPUT_DIR, cls.MUSIC_DIR, cls.TEMP_DIR]:
            dir_path.mkdir(parents=True, exist_ok=True)

    @classmethod
    def validate(cls):
        """验证配置"""
        if not cls.ZHIPU_API_KEY:
            raise ValueError("未找到 ZHIPU_API_KEY，请检查 .env 文件")
        return True


if __name__ == "__main__":
    Config.validate()
    Config.ensure_dirs()

    print("✅ 配置验证通过")
    print(f"输出时长: {Config.OUTPUT_DURATION} 秒")
    print(f"最多视频数: {Config.MAX_INPUT_VIDEOS}")
    print(f"支持转场: {', '.join(Config.TRANSITION_TYPES)}")
    print(f"音乐音量: {Config.MUSIC_VOLUME}")
    print(f"\n项目目录结构:")
    print(f"  输入: {Config.INPUT_DIR}")
    print(f"  输出: {Config.OUTPUT_DIR}")
    print(f"  音乐: {Config.MUSIC_DIR}")
