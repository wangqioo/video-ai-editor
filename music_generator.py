"""
MiniMax 音乐生成模块
根据视频内容自动生成匹配的 BGM
"""

import os
import json
import requests
import base64
from typing import Dict, List, Any, Optional
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


class MiniMaxMusicGenerator:
    """MiniMax 音乐生成器"""
    
    def __init__(self):
        self.api_key = os.getenv("MINIMAX_API_KEY")
        self.api_url = "https://api.minimaxi.com/v1/music_generation"
        self.model = "music-2.5"
        
        if not self.api_key:
            raise ValueError("请设置 MINIMAX_API_KEY 环境变量")
    
    def generate_bgm(
        self,
        prompt: str,
        duration: Optional[int] = None,
        output_path: Optional[str] = None,
        lyrics: Optional[str] = None,
        instrumental: bool = True
    ) -> Dict[str, Any]:
        """
        生成背景音乐
        
        Args:
            prompt: 音乐描述（风格、情绪、场景）
            duration: 目标时长（秒），用于生成合适长度的歌词
            output_path: 输出路径
            lyrics: 歌词（可选，如果不提供则生成纯音乐）
            instrumental: 是否纯音乐（True=无歌词，False=有歌词）
            
        Returns:
            {
                "audio_path": str,
                "duration": float,
                "format": str,
                "prompt": str
            }
        """
        # 如果没有提供歌词，生成纯音乐描述
        if instrumental and not lyrics:
            # 纯音乐模式：使用 [Inst] 标签
            lyrics = "[Inst]\n纯音乐"
        
        # 构建请求
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "lyrics": lyrics or "[Inst]\n纯音乐",
            "output_format": "hex",  # 返回 hex 编码
            "audio_setting": {
                "sample_rate": 44100,
                "bitrate": 256000,
                "format": "mp3"
            },
            "aigc_watermark": False
        }
        
        try:
            response = requests.post(self.api_url, headers=headers, json=payload, timeout=120)
            response.raise_for_status()
            
            result = response.json()
            
            if result.get("base_resp", {}).get("status_code") != 0:
                error_msg = result.get("base_resp", {}).get("status_msg", "未知错误")
                raise Exception(f"MiniMax API 错误: {error_msg}")
            
            # 提取音频数据
            audio_hex = result.get("data", {}).get("audio")
            if not audio_hex:
                raise Exception("未返回音频数据")
            
            # 解码 hex 音频
            audio_bytes = bytes.fromhex(audio_hex)
            
            # 保存文件
            if not output_path:
                from datetime import datetime
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_path = f"outputs/generated_music_{timestamp}.mp3"
            
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_path, "wb") as f:
                f.write(audio_bytes)
            
            # 获取音频信息
            extra_info = result.get("extra_info", {})
            duration_ms = extra_info.get("music_duration", 0)
            duration_sec = duration_ms / 1000.0
            
            return {
                "audio_path": str(output_path),
                "duration": duration_sec,
                "format": "mp3",
                "prompt": prompt,
                "lyrics": lyrics,
                "file_size": len(audio_bytes)
            }
            
        except requests.exceptions.RequestException as e:
            raise Exception(f"请求失败: {str(e)}")
        except Exception as e:
            raise Exception(f"生成音乐失败: {str(e)}")
    
    def generate_bgm_for_video(
        self,
        video_analyses: List[Dict[str, Any]],
        style: str = "auto",
        target_duration: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        根据视频分析结果生成匹配的 BGM
        
        Args:
            video_analyses: 视频分析结果列表
            style: 剪辑风格
            target_duration: 目标时长
            
        Returns:
            生成的音乐信息
        """
        # 分析视频内容，生成音乐描述
        prompt = self._build_music_prompt(video_analyses, style)
        
        # 生成歌词（可选，纯音乐可以不生成）
        lyrics = None  # 纯音乐模式
        
        # 生成音乐
        return self.generate_bgm(
            prompt=prompt,
            duration=target_duration,
            lyrics=lyrics,
            instrumental=True
        )
    
    def _build_music_prompt(
        self,
        analyses: List[Dict[str, Any]],
        style: str
    ) -> str:
        """根据视频分析构建音乐描述"""
        
        # 提取整体情绪和内容
        moods = [a.get("mood", "neutral") for a in analyses]
        descriptions = [a.get("description", "") for a in analyses]
        
        # 统计最常见的情绪
        from collections import Counter
        mood_counter = Counter(moods)
        dominant_mood = mood_counter.most_common(1)[0][0] if mood_counter else "neutral"
        
        # 根据风格和情绪生成音乐描述
        style_prompts = {
            "douyin": {
                "exciting": "快节奏电子音乐, 动感, 充满活力, 适合短视频",
                "happy": "欢快流行音乐, 轻松, 活泼, 适合短视频",
                "energetic": "电子舞曲, 强烈节拍, 充满能量, 适合运动视频",
                "neutral": "现代流行音乐, 节奏感强, 适合短视频"
            },
            "cinematic": {
                "calm": "电影配乐, 舒缓, 氛围感, 适合风景视频",
                "dramatic": "史诗级配乐, 宏大, 有张力, 适合电影片段",
                "nostalgic": "怀旧电影配乐, 温暖, 回忆感, 适合情感视频",
                "neutral": "电影原声, 氛围感, 适合视频配乐"
            },
            "vlog": {
                "happy": "轻松民谣, 温暖, 生活感, 适合日常记录",
                "calm": "轻音乐, 舒缓, 自然, 适合生活分享",
                "neutral": "轻松背景音乐, 自然, 适合Vlog"
            },
            "professional": {
                "neutral": "专业背景音乐, 简洁, 专业感, 适合商务视频",
                "calm": "优雅背景音乐, 稳重, 适合专业内容"
            },
            "vintage": {
                "nostalgic": "复古爵士乐, 怀旧, 经典, 适合怀旧视频",
                "calm": "老式轻音乐, 温暖, 适合复古风格"
            },
            "energetic": {
                "exciting": "电子音乐, 快节奏, 充满活力, 适合运动视频",
                "happy": "流行摇滚, 动感, 适合活力视频"
            }
        }
        
        # 获取风格对应的音乐描述
        style_music = style_prompts.get(style, style_prompts.get("auto", {}))
        music_desc = style_music.get(dominant_mood, style_music.get("neutral", "背景音乐, 适合视频配乐"))
        
        # 组合完整描述
        prompt = f"{music_desc}, 纯音乐, 无歌词, 适合作为视频背景音乐"
        
        return prompt
    
    def generate_with_lyrics(
        self,
        lyrics: str,
        prompt: Optional[str] = None,
        output_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        生成带歌词的音乐
        
        Args:
            lyrics: 歌词内容（支持结构标签）
            prompt: 音乐风格描述（可选）
            output_path: 输出路径
            
        Returns:
            生成的音乐信息
        """
        if not prompt:
            prompt = "流行音乐, 适合演唱"
        
        return self.generate_bgm(
            prompt=prompt,
            lyrics=lyrics,
            instrumental=False,
            output_path=output_path
        )


# 便捷函数
def generate_bgm_for_video(
    video_analyses: List[Dict],
    style: str = "auto",
    duration: Optional[float] = None
) -> Dict[str, Any]:
    """快速生成视频BGM"""
    generator = MiniMaxMusicGenerator()
    return generator.generate_bgm_for_video(video_analyses, style, duration)


if __name__ == "__main__":
    # 测试
    generator = MiniMaxMusicGenerator()
    
    # 测试纯音乐生成
    print("🎵 生成测试音乐...")
    result = generator.generate_bgm(
        prompt="轻松民谣, 温暖, 适合Vlog背景音乐",
        lyrics="[Inst]\n纯音乐"
    )
    
    print(f"✅ 音乐生成成功:")
    print(f"   路径: {result['audio_path']}")
    print(f"   时长: {result['duration']:.1f} 秒")
    print(f"   大小: {result['file_size'] / 1024:.1f} KB")
