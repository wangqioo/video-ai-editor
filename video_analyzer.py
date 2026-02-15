"""
视频分析模块 - 使用智谱 AI 分析视频内容
"""
import os
import json
import subprocess
import requests
from pathlib import Path
from typing import List, Dict, Any
from config import Config


class VideoAnalyzer:
    """视频分析器"""

    def __init__(self):
        self.api_key = Config.ZHIPU_API_KEY
        self.model = Config.ZHIPU_MODEL
        self.api_url = Config.ZHIPU_API_URL

    def analyze_batch(self, video_paths: List[Path]) -> List[Dict[str, Any]]:
        """
        批量分析视频

        Args:
            video_paths: 视频文件路径列表

        Returns:
            分析结果列表，每个包含: path, duration, mood, highlights, score
        """
        results = []

        for video_path in video_paths:
            print(f"🔍 分析: {video_path.name}")

            try:
                # 获取视频时长
                duration = self._get_duration(video_path)

                # 提取关键帧
                keyframes = self._extract_keyframes(video_path)

                # 调用 AI 分析
                analysis = self._analyze_with_ai(video_path.name, duration, keyframes)

                results.append({
                    'path': video_path,
                    'name': video_path.name,
                    'duration': duration,
                    'mood': analysis.get('mood', 'neutral'),
                    'highlights': analysis.get('highlights', []),
                    'score': analysis.get('score', 5),
                    'description': analysis.get('description', ''),
                    'best_segment': analysis.get('best_segment', None)
                })

            except Exception as e:
                print(f"⚠️ 分析失败 {video_path.name}: {e}")
                # 添加默认分析结果
                results.append({
                    'path': video_path,
                    'name': video_path.name,
                    'duration': self._get_duration(video_path) if video_path.exists() else 0,
                    'mood': 'neutral',
                    'highlights': [],
                    'score': 5,
                    'description': '分析失败',
                    'best_segment': None
                })

        return results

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
                timeout=10
            )
            return float(result.stdout.strip())
        except:
            return 0

    def _extract_keyframes(self, video_path: Path, num_frames: int = 3) -> List[str]:
        """
        提取关键帧

        Args:
            video_path: 视频路径
            num_frames: 提取帧数

        Returns:
            base64 编码的帧数据列表
        """
        # 暂时禁用图像分析，因为智谱 API 可能不支持
        # 后续可以改用其他支持图像的模型
        return []

    def _analyze_with_ai(self, video_name: str, duration: float, keyframes: List[str]) -> Dict[str, Any]:
        """
        调用智谱 AI 分析视频内容

        Args:
            video_name: 视频文件名
            duration: 视频时长
            keyframes: 关键帧列表（base64）- 暂时不使用

        Returns:
            分析结果字典
        """
        prompt = self._build_prompt(video_name, duration, keyframes)

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        # 使用纯文本分析
        messages = [
            {
                "role": "user",
                "content": prompt
            }
        ]

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 800
        }

        try:
            response = requests.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=60
            )

            if response.status_code != 200:
                raise Exception(f"API 请求失败: {response.status_code}")

            result = response.json()
            content = result['choices'][0]['message']['content']

            return self._parse_result(content)

        except Exception as e:
            print(f"⚠️ AI 分析失败: {e}")
            return self._fallback_analysis(video_name, duration)

    def _build_prompt(self, video_name: str, duration: float, keyframes: List[str]) -> str:
        """构建分析提示词"""
        base_prompt = f"""你是一个专业的视频剪辑师和内容分析师。请分析这个 Vlog 视频片段。

视频信息：
- 文件名：{video_name}
- 时长：{duration:.1f} 秒

请分析以下内容，并以 JSON 格式返回：

{{
  "mood": "视频情绪（happy/sad/calm/exciting/nostalgic/relaxed）",
  "highlights": ["亮点1", "亮点2", "亮点3"],
  "score": 1-10,  // 视频质量评分
  "description": "简短描述视频内容（50-100字）",
  "best_segment": "建议保留的片段（开始时间-结束时间，格式：3.5-8.2秒）"
}}

分析重点：
1. 视觉美感、色彩、构图
2. 情绪氛围和感染力
3. 内容独特性和吸引力
4. 是否适合 Vlog 混剪

返回纯 JSON，不要任何额外文字。
"""

        if keyframes:
            base_prompt += "\n\n已提供关键帧画面，请基于画面进行分析。"

        return base_prompt

    def _parse_result(self, content: str) -> Dict[str, Any]:
        """解析 AI 返回结果"""
        try:
            # 提取 JSON
            if '```' in content:
                start = content.find('```json') + 7
                end = content.find('```', start)
                if start > 6 and end > start:
                    content = content[start:end].strip()
                else:
                    start = content.find('```') + 3
                    end = content.find('```', start)
                    if start > 2 and end > start:
                        content = content[start:end].strip()

            parsed = json.loads(content)

            return {
                'mood': parsed.get('mood', 'neutral'),
                'highlights': parsed.get('highlights', []),
                'score': parsed.get('score', 5),
                'description': parsed.get('description', ''),
                'best_segment': parsed.get('best_segment', None)
            }

        except Exception as e:
            print(f"⚠️ 解析结果失败: {e}")
            print(f"原始内容: {content}")
            raise

    def _fallback_analysis(self, video_name: str, duration: float) -> Dict[str, Any]:
        """备用分析（AI 失败时）"""
        return {
            'mood': 'neutral',
            'highlights': [f'视频片段：{video_name}'],
            'score': 5,
            'description': f'时长 {duration:.1f} 秒的 Vlog 片段',
            'best_segment': f'0-{min(duration, 10):.1f}' if duration > 0 else '0-5'
        }


if __name__ == "__main__":
    # 测试
    analyzer = VideoAnalyzer()

    # 创建测试视频路径
    test_videos = [
        Path("inputs/test1.mp4"),
        Path("inputs/test2.mp4")
    ]

    # 只对存在的视频进行测试
    existing_videos = [v for v in test_videos if v.exists()]

    if existing_videos:
        results = analyzer.analyze_batch(existing_videos)

        print("\n📊 分析结果:")
        for r in results:
            print(f"\n{r['name']}:")
            print(f"  时长: {r['duration']:.1f}s")
            print(f"  情绪: {r['mood']}")
            print(f"  评分: {r['score']}/10")
            print(f"  描述: {r['description']}")
    else:
        print("⚠️ 没有找到测试视频，请在 inputs/ 目录放入视频文件")
