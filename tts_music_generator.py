"""
TTS 音乐生成模块 - 使用智谱 GLM-TTS 生成背景音乐
"""
import os
import requests
from pathlib import Path
from typing import Optional
from ai_client import AIConfig


class TTSMusicGenerator:
    """TTS 音乐生成器"""
    
    def __init__(self):
        self.api_key = AIConfig.ZHIPU_API_KEY
        self.model = AIConfig.TTS_MODEL  # glm-tts
        self.api_url = AIConfig.ZHIPU_API_URL
        self.output_dir = AIConfig.PROJECT_ROOT / 'music'
        self.output_dir.mkdir(exist_ok=True)
    
    def generate_music(
        self,
        mood: str = "calm",
        duration_seconds: int = 30,
        style: str = "instrumental",
        voice_id: str = "zhimei_xiaotianmo_pure",
        speed: float = 1.0
    ) -> Optional[Path]:
        """
        生成背景音乐
        
        Args:
            mood: 情绪类型
                - calm: 平静舒缓
                - happy: 欢快愉悦
                - exciting: 激情活力
                - sad: 悲伤忧郁
                - nostalgic: 怀旧复古
                - relaxed: 轻松休闲
            duration_seconds: 期望时长（秒）
            style: 音乐风格
                - instrumental: 纯音乐
                - ambient: 环境音乐
                - pop: 流行
                - electronic: 电子
            voice_id: 语音 ID（智谱 TTS 支持）
                - zhimei_xiaotianmo_pure: 晓默甜美女（推荐）
                - zhimei_xiaotianmo_emotional: 晓默情感
                - yunjieze_emotional: 云希情感
                - yunjieze_pure: 云希纯净
                - 其他声音请参考智谱文档
            speed: 语速（0.5-2.0）
        
        Returns:
            生成的音乐文件路径，失败返回 None
        """
        print(f"\n🎵 生成背景音乐...")
        print(f"  情绪: {mood}")
        print(f"  时长: {duration_seconds} 秒")
        print(f"  风格: {style}")
        
        # 构建提示词
        prompt = self._build_music_prompt(mood, duration_seconds, style)
        
        # 调用 TTS API
        url = f"{self.api_url}/audio/speech"
        
        headers = AIConfig.get_api_headers()
        
        payload = {
            "model": self.model,
            "input": prompt,
            "voice": voice_id,
            "speed": speed
        }
        
        try:
            print(f"  发送请求到智谱 TTS...")
            response = requests.post(url, headers=headers, json=payload, timeout=120)
            
            if response.status_code != 200:
                raise Exception(f"TTS API 请求失败: {response.status_code}")
            
            result = response.json()
            
            # 保存音频
            audio_url = result.get('audio_url')
            
            if not audio_url:
                print(f"❌ 未返回音频 URL")
                return None
            
            print(f"  音频 URL: {audio_url}")
            
            # 下载音频
            print(f"  正在下载音频...")
            audio_response = requests.get(audio_url, timeout=60)
            
            if audio_response.status_code != 200:
                print(f"❌ 下载失败: {audio_response.status_code}")
                return None
            
            # 生成文件名
            filename = f"{mood}_{style}_music_{duration}s.mp3"
            output_path = self.output_dir / filename
            
            # 保存音频
            with open(output_path, 'wb') as f:
                f.write(audio_response.content)
            
            file_size = output_path.stat().st_size / 1024 / 1024
            print(f"✅ 音乐生成完成!")
            print(f"  文件: {output_path}")
            print(f"  大小: {file_size:.2f} MB")
            
            return output_path
            
        except Exception as e:
            print(f"❌ 生成失败: {e}")
            return None
    
    def _build_music_prompt(self, mood: str, duration: int, style: str) -> str:
        """
        构建音乐生成提示词
        
        Args:
            mood: 情绪
            duration: 时长
            style: 风格
        
        Returns:
            提示词
        """
        mood_descriptions = {
            "calm": "平静舒缓的纯音乐，适合 Vlog 背景，轻松不抢戏",
            "happy": "欢快愉悦的音乐，节奏轻快，适合日常生活记录",
            "exciting": "充满活力的音乐，节奏感强，适合展示和旅行 Vlog",
            "sad": "悲伤忧郁的音乐，适合情感回忆和深思时刻",
            "nostalgic": "怀旧复古的音乐，具有温暖和回忆感",
            "relaxed": "轻松休闲的音乐，氛围自然，适合美食和日常 Vlog"
        }
        
        style_descriptions = {
            "instrumental": "纯音乐，无歌词",
            "ambient": "环境音乐，营造氛围感",
            "pop": "流行音乐风格，朗朗上口",
            "electronic": "电子音乐，现代感强"
        }
        
        mood_desc = mood_descriptions.get(mood, mood_descriptions["calm"])
        style_desc = style_descriptions.get(style, style_descriptions["instrumental"])
        
        prompt = f"""请生成一段{duration}秒的背景音乐。

要求：
1. 情绪风格：{mood_desc}
2. 音乐类型：{style_desc}
3. 用途：Vlog 视频背景音乐
4. 特点：
   - 节奏稳定，便于剪辑
   - 音质清晰
   - 不抢戏，作为背景
   - 适合混剪和转场

请直接生成音乐，不要任何文字描述或人声，只需要纯音乐音频。"""
        
        return prompt
    
    def generate_mood_based(self, video_moods: list, total_duration: int) -> Optional[Path]:
        """
        根据视频情绪生成匹配的背景音乐
        
        Args:
            video_moods: 视频情绪列表
            total_duration: 总时长
        
        Returns:
            生成的音乐文件路径
        """
        if not video_moods:
            return None
        
        # 计算主要情绪（取众数）
        mood_counts = {}
        for mood in video_moods:
            mood_counts[mood] = mood_counts.get(mood, 0) + 1
        
        main_mood = max(mood_counts.items(), key=lambda x: x[1])[0][0]
        
        print(f"\n🎵 根据视频情绪生成音乐...")
        print(f"  视频情绪分布: {mood_counts}")
        print(f"  主要情绪: {main_mood}")
        print(f"  总时长: {total_duration} 秒")
        
        # 生成音乐（时长略长于总时长，便于淡入淡出）
        return self.generate_music(
            mood=main_mood,
            duration_seconds=total_duration + 5,  # 额外5秒用于淡入淡出
            style="instrumental"
        )
    
    def list_available_voices(self):
        """列出可用的 TTS 声音"""
        # 智谱 TTS 支持的声音
        voices = [
            {"id": "zhimei_xiaotianmo_pure", "name": "晓默甜美女（推荐）", "type": "female"},
            {"id": "zhimei_xiaotianmo_emotional", "name": "晓默情感", "type": "female"},
            {"id": "yunjieze_emotional", "name": "云希情感", "type": "female"},
            {"id": "yunjieze_pure", "name": "云希纯净", "type": "female"},
            {"id": "longxiaochun_emotional", "name": "龙小椿情感", "type": "female"},
            {"id": "longxiaochun_pure", "name": "龙小椿纯净", "type": "female"},
            {"id": "longxiaowen_emotional", "name": "龙小雯情感", "type": "female"},
            {"id": "longxiaowen_pure", "name": "龙小雯纯净", "type": "female"},
            {"id": "aisuan_pure", "name": "爱算纯净", "type": "female"},
            {"id": "aisuan_emotional", "name": "爱算情感", "type": "female"}
            {"id": "yunfeng_pure", "name": "云风纯净", "type": "male"},
            {"id": "yunfeng_emotional", "name": "云风情感", "type": "male"},
            {"id": "yunzhai_pure", "name": "云在纯净", "type": "male"},
            {"id": "yunzhai_emotional", "name": "云在情感", "type": "male"},
            {"id": "longxiaobao_pure", "name": "龙小宝纯净", "type": "male"},
            {"id": "longxiaobao_emotional", "name": "龙小宝情感", "type": "male"},
            {"id": "longxiaobao_emotional", "name": "龙小宝情感", "type": "male"}
            {"id": "longxiaobao_pure", "name": "龙小宝纯净", "type": "male"},
            {"id": "yunyang_pure", "name": "云扬纯净", "type": "male"},
            {"id": "yunyang_emotional", "name": "云扬情感", "type": "male"}
            {"id": "yunze_pure", "name": "云泽纯净", "type": "male"},
            {"id": "yunze_emotional", "name": "云泽情感", "type": "male"},
            {"id": "yunkai_pure", "name": "云凯纯净", "type": "male"},
            {"id": "yunkai_emotional", "name": "云凯情感", "type": "male"}
            {"id": "yunxiao_pure", "name": "云小纯净", "type": "male"},
            {"id": "yunxiao_emotional", "name": "云小情感", "type": "male"},
        ]
        
        print("\n🎵 可用声音列表:")
        print("-" * 60)
        for voice in voices:
            marker = "👩" if voice["type"] == "female" else "👨"
            print(f"{marker} {voice['name']} ({voice['id']})")
        print("-" * 60)
        
        return voices


if __name__ == "__main__":
    # 测试
    generator = TTSMusicGenerator()
    
    print("=" * 60)
    print("🎵 TTS 音乐生成测试")
    print("=" * 60)
    
    # 列出可用声音
    generator.list_available_voices()
    
    # 生成测试音乐
    print("\n🎬 生成测试音乐...")
    result = generator.generate_music(
        mood="calm",
        duration_seconds=15,
        style="instrumental"
    )
    
    if result:
        print(f"\n✅ 测试成功！音乐已保存到: {result}")
    else:
        print("\n❌ 测试失败")
