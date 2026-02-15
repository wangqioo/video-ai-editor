"""
视频分析模块 v2 - 使用 GLM-4V 视觉推理模型进行真正的视频内容分析
"""
import os
import json
import base64
import subprocess
import requests
from pathlib import Path
from typing import List, Dict, Any, Optional
from PIL import Image
import io

from ai_client import AIConfig


class VideoAnalyzerV2:
    """视频分析器 v2 - 使用 GLM-4V 视觉模型"""
    
    def __init__(self):
        self.api_key = AIConfig.ZHIPU_API_KEY
        self.model = AIConfig.VISION_MODEL  # glm-4v
        self.api_url = AIConfig.ZHIPU_API_URL
    
    def _get_duration(self, video_path: Path) -> float:
        """获取视频时长（秒）"""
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
            duration = float(result.stdout.strip())
            return duration
        except Exception as e:
            print(f"⚠️ 无法获取视频时长: {e}")
            return 0
    
    def _extract_keyframes(self, video_path: Path, num_frames: int = 5) -> List[str]:
        """
        提取关键帧并转换为 base64
        
        Args:
            video_path: 视频路径
            num_frames: 提取帧数
        
        Returns:
            base64 编码的帧列表
        """
        print(f"🖼️  提取 {num_frames} 个关键帧...")
        
        frames = []
        
        # 计算帧间隔
        try:
            duration = self._get_duration(video_path)
            if duration == 0:
                return frames
            
            interval = max(duration / (num_frames + 1), 0.5)  # 至少 0.5 秒
            
            for i in range(num_frames):
                timestamp = i * interval
                
                # 提取帧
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
                    
                    # 转换为 base64
                    frame_base64 = base64.b64encode(frame_data).decode('utf-8')
                    
                    # 验证帧大小（避免太大）
                    if len(frame_base64) < 10 * 1024 * 1024:  # 小于 10MB
                        frames.append(frame_base64)
                        print(f"  帧 {i+1}/{num_frames}: ✅")
                    else:
                        print(f"  帧 {i+1}/{num_frames}: ⚠️ 过大，跳过")
                        
                except Exception as e:
                    print(f"  帧 {i+1}/{num_frames}: ❌ {e}")
                    continue
            
            print(f"✅ 成功提取 {len(frames)} 个关键帧")
            return frames
            
        except Exception as e:
            print(f"⚠️ 提取关键帧失败: {e}")
            return []
    
    def _analyze_frame_with_vlm(self, frame_base64: str, video_name: str, frame_index: int, total_frames: int) -> Dict[str, Any]:
        """
        使用 GLM-4V 分析单帧
        
        Args:
            frame_base64: base64 编码的帧
            video_name: 视频名称
            frame_index: 帧序号
            total_frames: 总帧数
        
        Returns:
            分析结果
        """
        url = f"{self.api_url}/chat/completions"
        
        headers = AIConfig.get_api_headers()
        
        prompt = f"""你是一个专业的视频分析师和剪辑师。

当前任务：分析视频的第 {frame_index}/{total_frames} 帧
视频文件：{video_name}

请分析这个画面，并以 JSON 格式返回：

{{
  "scene_description": "场景描述（50-100字）",
  "mood": "情绪类型（happy/sad/calm/exciting/nostalgic/relaxed/neutral）",
  "quality": "画面质量评分（1-10）",
  "lighting": "光线描述（明暗、逆光等）",
  "composition": "构图分析（主体位置、角度、平衡）",
  "colors": "主色调和色彩搭配",
  "content": "画面中的主要内容和物体",
  "action": "画面中的动作或事件（如无则填无）",
  "aesthetic_score": "审美评分（1-10，综合美观度）"
}}

分析重点：
1. 视觉美感和构图
2. 光线和色彩
3. 场景和氛围
4. 是否适合 Vlog 剪辑

返回纯 JSON，不要任何额外文字或解释。
"""
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "你是一个专业的视频分析师和剪辑师。"
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": f"data:image/png;base64,{frame_base64}"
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
            response = requests.post(url, headers=headers, json=payload, timeout=60)
            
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
            
            parsed = json.loads(content)
            return parsed
            
        except Exception as e:
            print(f"⚠️ 分析帧 {frame_index+1} 失败: {e}")
            # 返回默认分析
            return {
                "scene_description": f"Frame {frame_index+1}",
                "mood": "neutral",
                "quality": 5,
                "lighting": "未知",
                "composition": "未知",
                "colors": "未知",
                "content": "无法分析",
                "action": "无",
                "aesthetic_score": 5
            }
    
    def analyze_batch(self, video_paths: List[Path]) -> List[Dict[str, Any]]:
        """
        批量分析视频（使用 GLM-4V）
        
        Args:
            video_paths: 视频文件路径列表
        
        Returns:
            分析结果列表
        """
        results = []
        
        for video_path in video_paths:
            print(f"\n🎬 分析视频: {video_path.name}")
            
            try:
                # 1. 获取视频时长
                duration = self._get_duration(video_path)
                
                # 2. 提取关键帧（3-5 帧）
                num_frames = min(5, int(duration) + 1)
                frames = self._extract_keyframes(video_path, num_frames=num_frames)
                
                if not frames:
                    print("⚠️ 未提取到关键帧，使用基础分析")
                    # 基础分析
                    results.append({
                        'path': video_path,
                        'name': video_path.name,
                        'duration': duration,
                        'mood': 'neutral',
                        'highlights': [f'{video_path.name} - 视频'],
                        'score': 5,
                        'description': f'时长 {duration:.1f} 秒的视频片段',
                        'best_segment': f'0-{min(duration, 10):.1f}' if duration > 0 else '0-5',
                        'method': 'basic'  # 标记为基本分析
                    })
                    continue
                
                # 3. 分析每一帧
                frames_analysis = []
                for i, frame_base64 in enumerate(frames):
                    print(f"  分析帧 {i+1}/{len(frames)}...")
                    frame_result = self._analyze_frame_with_vlm(
                        frame_base64,
                        video_path.name,
                        i,
                        len(frames)
                    )
                    frames_analysis.append(frame_result)
                
                # 4. 汇总分析结果
                analysis = self._summarize_frames(frames_analysis, duration, video_path.name)
                
                results.append({
                    'path': video_path,
                    'name': video_path.name,
                    'duration': duration,
                    'mood': analysis['mood'],
                    'highlights': analysis['highlights'],
                    'score': analysis['score'],
                    'description': analysis['description'],
                    'best_segment': analysis['best_segment'],
                    'method': 'vision',  # 标记为视觉分析
                    'frames_count': len(frames)
                })
                
            except Exception as e:
                print(f"❌ 分析失败 {video_path.name}: {e}")
                # 添加默认分析
                results.append({
                    'path': video_path,
                    'name': video_path.name,
                    'duration': self._get_duration(video_path) if video_path.exists() else 0,
                    'mood': 'neutral',
                    'highlights': [f'{video_path.name}'],
                    'score': 5,
                    'description': '分析失败',
                    'best_segment': '0-5',
                    'method': 'error'
                })
        
        print(f"\n✅ 分析完成: {len(results)}/{len(video_paths)} 个视频")
        return results
    
    def _summarize_frames(self, frames_analysis: List[Dict[str, Any]], duration: float, video_name: str) -> Dict[str, Any]:
        """
        汇总多帧分析结果
        
        Args:
            frames_analysis: 各帧分析结果
            duration: 视频时长
            video_name: 视频名称
        
        Returns:
            汇总分析结果
        """
        # 提取情绪（取众数或平均）
        moods = [f['mood'] for f in frames_analysis]
        mood_counts = {}
        for mood in moods:
            mood_counts[mood] = mood_counts.get(mood, 0) + 1
        
        main_mood = max(mood_counts.items(), key=lambda x: x[1])[0] if mood_counts else 'neutral'
        
        # 提取质量评分（平均）
        qualities = [f['quality'] for f in frames_analysis]
        avg_quality = sum(qualities) / len(qualities) if qualities else 5
        
        # 提取审美评分（平均）
        aesthetic_scores = [f['aesthetic_score'] for f in frames_analysis]
        avg_aesthetic = sum(aesthetic_scores) / len(aesthetic_scores) if aesthetic_scores else 5
        
        # 提取场景描述
        descriptions = [f['scene_description'] for f in frames_analysis if f.get('scene_description')]
        combined_description = ' '.join(descriptions[:3]) if descriptions else f"{video_name} 的视频内容"
        
        # 提取亮点
        all_content = []
        for f in frames_analysis:
            if f.get('content'):
                all_content.append(f['content'])
            if f.get('action'):
                all_content.append(f['action'])
        
        highlights = list(set(all_content))[:3] if all_content else [f'{video_name} 画面']
        
        # 生成综合评分
        final_score = int((avg_quality + avg_aesthetic) / 2)
        
        # 确定最佳片段（基于综合评分）
        if duration > 0:
            best_segment = f"0-{min(duration/2, 5):.1f}"
        else:
            best_segment = "0-5"
        
        return {
            'mood': main_mood,
            'highlights': highlights,
            'score': min(final_score, 10),
            'description': combined_description,
            'best_segment': best_segment,
            'avg_quality': avg_quality,
            'avg_aesthetic': avg_aesthetic
        }


if __name__ == "__main__":
    # 测试
    analyzer = VideoAnalyzerV2()
    
    # 检查测试视频
    test_videos = [
        Path("inputs/IMG_3313.MOV"),
        Path("inputs/IMG_3314.MOV")
    ]
    
    existing_videos = [v for v in test_videos if v.exists()]
    
    if existing_videos:
        print("🧪 开始分析视频...")
        results = analyzer.analyze_batch(existing_videos)
        
        print("\n📊 分析结果:")
        for r in results:
            print(f"\n{r['name']}:")
            print(f"  方法: {r['method']}")
            print(f"  时长: {r['duration']:.1f}s")
            print(f"  情绪: {r['mood']}")
            print(f"  评分: {r['score']}/10")
            print(f"  描述: {r['description']}")
            print(f"  最佳片段: {r['best_segment']}")
    else:
        print("⚠️ 未找到测试视频")
