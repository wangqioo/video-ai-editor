"""
多模态 AI 集成模块 - 整合智谱 AI 的视觉和语音能力
"""
import os
import requests
from typing import Optional, Dict, Any
from pathlib import Path

# 智谱 API 配置
ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY", "787be76d318e48f58b8042132e1c105f.3jTrnqGNcouTqOX2")
ZHIPU_API_URL = "https://open.bigmodel.cn/api/paas/v4"

# 模型配置
GLM_4V_MODEL = "glm-4v"  # 视觉模型
GLM_TTS_MODEL = "glm-tts"  # TTS 模型


class ZhipuVisionAnalyzer:
    """智谱 GLM-4V 视觉分析器"""
    
    def __init__(self):
        self.api_key = ZHIPU_API_KEY
        self.model = GLM_4V_MODEL
        self.api_url = ZHIPU_API_URL
    
    def analyze_frame(self, image_base64: str, video_name: str = "", context: str = "") -> Dict[str, Any]:
        """
        使用 GLM-4V 分析单帧图像
        
        Args:
            image_base64: base64 编码的图像
            video_name: 视频文件名（上下文）
            context: 额外的上下文信息
        
        Returns:
            分析结果字典
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        # 构建提示词
        prompt = f"""你是一个专业的视频分析师。

当前任务：分析 Vlog 视频的关键帧

视频文件名：{video_name}

上下文信息：{context}

请分析这个画面，并以 JSON 格式返回：

{{
  "scene_type": "场景类型（indoor/outdoor/nature/urban/food/travel）",
  "mood": "情绪（happy/sad/calm/exciting/nostalgic/relaxed）",
  "lighting": "光线（bright/soft/dim/dark/natural）",
  "composition": "构图分析（主体位置、角度、平衡、层次）",
  "colors": "色调分析（主色调、色彩搭配、饱和度）",
  "quality": "画面质量评分（1-10）",
  "content": "画面中的主要内容和物体",
  "action": "画面中的动作或事件（如无则填无）",
  "aesthetic_score": "审美评分（1-10）",
  "vlog_suitability": "是否适合 Vlog 剪辑（yes/no）",
  "editing_suggestion": "剪辑建议（保持/裁剪/转场等）"
}}

分析重点：
1. 场景识别 - 判断是室内、室外、自然等场景
2. 情绪判断 - 识别画面传达的情感氛围
3. 光线分析 - 评估光照条件和效果
4. 构图评估 - 分析主体布局和角度
5. 色彩分析 - 识别主要色调和配色方案
6. 内容识别 - 识别画面中的主要物体和元素
7. 质量评分 - 综合评估画面的技术质量
8. Vlog 适用性 - 判断是否适合 Vlog 剪辑
9. 剪辑建议 - 给出专业的剪辑和后期建议

返回纯 JSON，不要任何额外文字或解释。
"""
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": f"data:image/jpeg;base64,{image_base64}"
                        },
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ]
                }
            ],
            "temperature": 0.7,
            "max_tokens": 800
        }
        
        try:
            response = requests.post(self.api_url, headers=headers, json=payload, timeout=30)
            
            if response.status_code != 200:
                raise Exception(f"API 请求失败: {response.status_code}")
            
            result = response.json()
            content = result['choices'][0]['message']['content']
            
            # 解析 JSON
            if '```' in content:
                start = content.find('```json') + 7
                end = content.find('```', start)
                if start > -1 and end > start:
                    content = content[start:end].strip()
                else:
                    start = content.find('```') + 3
                    end = content.find('```', start)
                    if start > -1 and end > start:
                        content = content[start:end].strip()
            
            import json
            parsed = json.loads(content)
            
            return parsed
            
        except Exception as e:
            print(f"⚠️ GLM-4V 分析失败: {e}")
            # 返回默认分析
            return {
                "scene_type": "unknown",
                "mood": "neutral",
                "lighting": "unknown",
                "composition": "unknown",
                "colors": "unknown",
                "quality": 5,
                "content": "无法分析",
                "action": "无",
                "aesthetic_score": 5,
                "vlog_suitability": "yes",
                "editing_suggestion": "使用默认剪辑参数"
            }


class ZhipuTTSGenerator:
    """智谱 GLM-TTS 音乐生成器"""
    
    def __init__(self):
        self.api_key = ZHIPU_API_KEY
        self.model = GLM_TTS_MODEL
        self.api_url = ZHIPU_API_URL
    
    def generate_music(
        self,
        mood: str = "calm",
        duration_seconds: int = 30,
        style: str = "instrumental",
        voice_id: str = "zhimei_xiaotianmo_pure",
        speed: float = 1.0
    ) -> Optional[str]:
        """
        生成背景音乐（注意：GLM-TTS 主要是文本转语音，生成完整音乐可能有限）
        
        Args:
            mood: 情绪类型
            duration_seconds: 时长（秒）
            style: 音乐风格
            voice_id: 语音 ID
            speed: 语速
        
        Returns:
            生成的音频文件 URL，失败返回 None
        """
        print(f"\n🎵 使用 GLM-TTS 生成音乐...")
        print(f"  情绪: {mood}")
        print(f"  时长: {duration_seconds} 秒")
        
        # 构建提示词 - 生成音乐描述而非直接生成音乐
        prompt = f"""请描述一段 {duration_seconds} 秒的{style}风格背景音乐，适合 Vlog 视频使用。

要求：
- 情绪风格：{mood}
- 音乐类型：纯音乐，无歌词
- 用途：作为 Vlog 背景音乐，不抢戏
- 节奏：稳定适中，便于剪辑
- 音质：清晰高质量

请返回音乐描述文本，我们后续将使用另一个 TTS 服务来生成音频。"""
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.7
        }
        
        try:
            response = requests.post(self.api_url, headers=headers, json=payload, timeout=60)
            
            if response.status_code != 200:
                raise Exception(f"API 请求失败: {response.status_code}")
            
            result = response.json()
            music_description = result['choices'][0]['message']['content']
            
            print(f"✅ 音乐描述生成完成!")
            print(f"  描述: {music_description[:200]}")
            
            # 注意：这里返回的是文本描述，不是音频
            # 如果需要生成实际音频，需要使用专业的音乐生成服务
            return music_description
            
        except Exception as e:
            print(f"⚠️ 音乐描述生成失败: {e}")
            return None


class MultimodalAI:
    """多模态 AI 集成类"""
    
    def __init__(self):
        self.vision_analyzer = ZhipuVisionAnalyzer()
        self.tts_generator = ZhipuTTSGenerator()
    
    def analyze_video_with_vision(self, video_path: Path, num_frames: int = 3) -> Dict[str, Any]:
        """
        使用视觉模型分析视频
        
        Args:
            video_path: 视频路径
            num_frames: 提取的帧数
        
        Returns:
            综合分析结果
        """
        print(f"\n🎬 开始视频分析: {video_path.name}")
        print(f"   提取 {num_frames} 个关键帧...")
        
        # 1. 提取关键帧
        frames = self._extract_keyframes(video_path, num_frames)
        
        if not frames:
            print("⚠️ 未提取到关键帧")
            return {
                'method': 'basic',  # 使用基础分析
                'mood': 'neutral',
                'highlights': [f'{video_path.name}'],
                'score': 5,
                'description': f'分析失败',
                'best_segment': f'0-{min(duration, 10):.1f}' if duration > 0 else '0-5'
            }
        
        # 2. 分析每一帧
        frames_analysis = []
        for i, frame_base64 in enumerate(frames):
            print(f"   分析帧 {i+1}/{len(frames)}...")
            analysis = self.vision_analyzer.analyze_frame(
                frame_base64,
                video_path.name,
                context=f"这是第 {i+1} 个关键帧，共 {num_frames} 帧"
            )
            frames_analysis.append(analysis)
        
        # 3. 综合分析
        # 获取视频时长
        duration = self._get_duration(video_path)
        
        # 计算情绪分布
        moods = [f.get('mood', 'neutral') for f in frames_analysis]
        mood_counts = {}
        for mood in moods:
            mood_counts[mood] = mood_counts.get(mood, 0) + 1
        
        main_mood = max(mood_counts.items(), key=lambda x: x[1])[0] if mood_counts else 'neutral'
        
        # 计算质量评分
        qualities = [f.get('quality', 5) for f in frames_analysis]
        avg_quality = sum(qualities) / len(qualities) if qualities else 5
        
        # 计算审美评分
        aesthetic_scores = [f.get('aesthetic_score', 5) for f in frames_analysis]
        avg_aesthetic = sum(aesthetic_scores) / len(aesthetic_scores) if aesthetic_scores else 5
        
        # 生成描述
        descriptions = []
        for f in frames_analysis:
            if f.get('content'):
                descriptions.append(f['content'])
            if f.get('action'):
                descriptions.append(f['action'])
        
        combined_description = ' '.join(descriptions[:3]) if descriptions else f"{video_path.name} 的视频内容"
        
        # 确定最佳片段
        if duration > 0:
            best_segment = f"0-{min(duration/2, 5):.1f}"
        else:
            best_segment = "0-5"
        
        # 生成综合评分
        final_score = int((avg_quality + avg_aesthetic) / 2)
        
        result = {
            'path': video_path,
            'name': video_path.name,
            'duration': duration,
            'mood': main_mood,
            'highlights': [f.get('content') for f in frames_analysis if f.get('content')][:3],
            'score': min(final_score, 10),
            'description': combined_description,
            'best_segment': best_segment,
            'method': 'vision',  # 标记为视觉分析
            'frames_count': len(frames),
            'avg_quality': avg_quality,
            'avg_aesthetic': avg_aesthetic
        }
        
        print(f"✅ 视觉分析完成!")
        print(f"   情绪: {main_mood}")
        print(f"   评分: {result['score']}/10")
        print(f"   亮点: {result['highlights']}")
        
        return result
    
    def _get_duration(self, video_path: Path) -> float:
        """获取视频时长（秒）"""
        import subprocess
        
        cmd = [
            'ffprobe',
            '-v', 'error',
            '-show_entries', 'format=duration',
            '-of', 'default=noprint_wrappers=1:nokey=1',
            str(video_path)
        ]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            return float(result.stdout.strip())
        except:
            return 0
    
    def _extract_keyframes(self, video_path: Path, num_frames: int = 3) -> list:
        """
        提取关键帧
        
        Args:
            video_path: 视频路径
            num_frames: 提取帧数
        
        Returns:
            base64 编码的帧列表
        """
        import base64
        import io
        from PIL import Image
        
        frames = []
        
        # 计算帧间隔
        try:
            duration = self._get_duration(video_path)
            if duration == 0:
                return frames
            
            interval = max(duration / (num_frames + 1), 0.5)
            
            for i in range(num_frames):
                timestamp = i * interval
                
                # 使用 ffmpeg 提取帧
                cmd = [
                    'ffmpeg',
                    '-i', str(video_path),
                    '-ss', str(timestamp),
                    '-vframes', '1',
                    '-f', 'image2pipe',
                    '-vcodec', 'png',
                    '-'
                ]
                
                try:
                    result = subprocess.run(
                        cmd,
                        capture_output=True,
                        timeout=10
                    )
                    
                    # 读取帧数据
                    frame_data = result.stdout
                    
                    # 转换为 PIL Image
                    image = Image.open(io.BytesIO(frame_data))
                    
                    # 调整大小（避免太大）
                    if image.width > 800 or image.height > 600:
                        image.thumbnail((800, 600), Image.Resampling.LANCZOS)
                    
                    # 转换为 base64
                    img_byte_arr = io.BytesIO()
                    image.save(img_byte_arr, format='PNG')
                    img_byte_arr = img_byte_arr.getvalue()
                    frame_base64 = base64.b64encode(img_byte_arr.getvalue()).decode('utf-8')
                    
                    frames.append(frame_base64)
                    print(f"  帧 {i+1}/{num_frames}: ✅")
                    
                except Exception as e:
                    print(f"  帧 {i+1}/{num_frames}: ⚠️ ({e})")
                    continue
            
            print(f"✅ 成功提取 {len(frames)} 个关键帧")
            return frames
            
        except Exception as e:
            print(f"⚠️ 提取关键帧失败: {e}")
            return []
    
    def generate_background_music(self, mood: str, duration: int = 30) -> Optional[str]:
        """
        生成背景音乐（使用文本描述 + TTS）
        
        Args:
            mood: 情绪类型
            duration: 时长（秒）
        
        Returns:
            生成的音乐文件路径，失败返回 None
        """
        # 1. 生成音乐描述
        music_description = self.tts_generator.generate_music(
            mood=mood,
            duration_seconds=duration,
            style="instrumental",
            voice_id="zhimei_xiaotianmo_pure",
            speed=1.0
        )
        
        if not music_description:
            return None
        
        # 2. 注意：GLM-TTS 主要用于文本转语音
        # 完整的音乐生成需要专门的服务
        # 这里暂时返回说明
        print(f"\n💡 注意：完整的音乐生成需要专门的音乐生成服务")
        print(f"   当前 GLM-TTS 生成的是音乐描述文本")
        print(f"   如需生成实际音乐文件，建议使用专业的音乐生成 API")
        
        return None


# 导出便捷函数
def get_multimodal_ai():
    """获取多模态 AI 实例"""
    return MultimodalAI()


if __name__ == "__main__":
    # 测试代码
    ai = get_multimodal_ai()
    
    # 测试视觉分析（需要视频文件）
    print("🧪 测试多模态 AI...")
    print("\n💡 使用说明：")
    print("1. GLM-4V 视觉分析：可以分析视频关键帧")
    print("2. GLM-TTS 音乐生成：生成音乐描述，完整音乐生成需要其他服务")
