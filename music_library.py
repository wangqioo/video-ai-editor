"""
音乐库模块 - 管理背景音乐
"""
import os
from pathlib import Path
from typing import List, Optional
from config import Config


class MusicLibrary:
    """音乐库管理器"""

    def __init__(self):
        self.music_dir = Config.MUSIC_DIR
        self.music_files = self._scan_music_files()

    def get_music(self, mood: str = None) -> Optional[Path]:
        """
        获取背景音乐

        Args:
            mood: 根据情绪选择音乐（可选）

        Returns:
            音乐文件路径，如果没有找到则返回 None
        """
        if not self.music_files:
            print("⚠️ 音乐库为空")
            return None

        if mood:
            # 根据情绪选择音乐
            return self._select_by_mood(mood)
        else:
            # 随机选择
            import random
            return random.choice(self.music_files)

    def _select_by_mood(self, mood: str) -> Optional[Path]:
        """
        根据情绪选择音乐

        Args:
            mood: 情绪类型

        Returns:
            匹配的音乐文件路径
        """
        # 定义情绪到音乐关键词的映射
        mood_keywords = {
            'exciting': ['upbeat', 'energetic', 'fast', 'party', 'dance'],
            'happy': ['happy', 'joy', 'bright', 'cheerful', 'uplifting'],
            'sad': ['sad', 'melancholy', 'slow', 'gentle', 'piano'],
            'calm': ['calm', 'peaceful', 'relax', 'ambient', 'chill'],
            'nostalgic': ['nostalgic', 'retro', 'vintage', 'classic', 'acoustic'],
            'relaxed': ['relax', 'lo-fi', 'easy', 'soft', 'mellow'],
            'neutral': ['neutral', 'background', 'generic']
        }

        keywords = mood_keywords.get(mood, [])

        # 搜索匹配的音乐
        matches = []
        for music_file in self.music_files:
            filename = music_file.name.lower()
            if any(keyword in filename for keyword in keywords):
                matches.append(music_file)

        # 如果有匹配，随机选择一个
        if matches:
            import random
            return random.choice(matches)

        # 没有匹配，随机选择
        import random
        return random.choice(self.music_files)

    def _scan_music_files(self) -> List[Path]:
        """扫描音乐文件"""
        music_files = []

        if not self.music_dir.exists():
            return music_files

        # 支持的音频格式
        audio_extensions = {'.mp3', '.wav', '.m4a', '.aac', '.ogg', '.flac'}

        for file in self.music_dir.iterdir():
            if file.is_file() and file.suffix.lower() in audio_extensions:
                music_files.append(file)

        print(f"🎵 找到 {len(music_files)} 个音乐文件")

        return music_files

    def list_music(self) -> List[str]:
        """列出所有音乐文件"""
        return [f.name for f in self.music_files]

    def add_music(self, music_path: Path) -> bool:
        """
        添加音乐到库

        Args:
            music_path: 音乐文件路径

        Returns:
            是否成功
        """
        try:
            # 复制音乐文件
            import shutil
            dest = self.music_dir / music_path.name
            shutil.copy2(music_path, dest)

            # 重新扫描
            self.music_files = self._scan_music_files()

            print(f"✅ 已添加音乐: {music_path.name}")
            return True

        except Exception as e:
            print(f"❌ 添加音乐失败: {e}")
            return False


if __name__ == "__main__":
    # 测试
    library = MusicLibrary()

    print("\n🎵 音乐库:")
    if library.list_music():
        for music in library.list_music():
            print(f"  - {music}")

        print(f"\n🎲 随机选择:")
        music = library.get_music()
        if music:
            print(f"  {music.name}")

        print(f"\n😊 Happy 情绪选择:")
        music = library.get_music('happy')
        if music:
            print(f"  {music.name}")
    else:
        print("  （空）")
        print(f"\n💡 请将音乐文件放入 {Config.MUSIC_DIR} 目录")
