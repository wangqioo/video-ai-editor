"""
AI 文案生成模块
根据视频分析结果自动生成抖音标题、描述和标签
"""
import json
import requests
from typing import Dict, Any, List, Optional
from config import Config


class AICopywriter:
    """AI 文案生成器"""

    def __init__(self):
        self.api_key = Config.ZHIPU_API_KEY
        self.model = Config.ZHIPU_MODEL
        self.api_url = Config.ZHIPU_API_URL

    def generate_copy(
        self,
        video_analyses: List[Dict[str, Any]],
        style: str = 'douyin',
        tone: str = 'casual'
    ) -> Dict[str, Any]:
        """
        根据视频分析结果生成文案

        Args:
            video_analyses: 视频分析结果列表
            style: 文案风格 ('douyin', 'xiaohongshu', 'formal')
            tone: 语气 ('casual', 'professional', 'humorous', 'emotional')

        Returns:
            包含标题、描述、标签的字典
        """
        # 汇总视频信息
        summary = self._summarize_videos(video_analyses)
        
        # 构建提示词
        prompt = self._build_prompt(summary, style, tone)
        
        # 调用 AI
        result = self._call_ai(prompt)
        
        return result

    def _summarize_videos(self, analyses: List[Dict[str, Any]]) -> Dict[str, Any]:
        """汇总视频分析信息"""
        moods = [a.get('mood', 'neutral') for a in analyses]
        descriptions = [a.get('description', '') for a in analyses]
        highlights = []
        for a in analyses:
            highlights.extend(a.get('highlights', []))
        
        total_duration = sum(a.get('duration', 0) for a in analyses)
        avg_score = sum(a.get('score', 5) for a in analyses) / len(analyses) if analyses else 5
        
        # 找出主要情绪
        primary_mood = max(set(moods), key=moods.count) if moods else 'neutral'
        
        return {
            'video_count': len(analyses),
            'total_duration': total_duration,
            'primary_mood': primary_mood,
            'all_moods': list(set(moods)),
            'descriptions': descriptions,
            'highlights': highlights[:10],  # 最多取10个亮点
            'avg_score': avg_score
        }

    def _build_prompt(self, summary: Dict[str, Any], style: str, tone: str) -> str:
        """构建 AI 提示词"""
        
        style_guides = {
            'douyin': """
抖音风格要求：
- 标题要吸引眼球，可以用emoji
- 开头用钩子吸引注意（疑问句、惊叹句）
- 描述简短有力，适合竖屏阅读
- 标签要热门且相关
- 可以加入流行梗或热词
""",
            'xiaohongshu': """
小红书风格要求：
- 标题要有"种草感"
- 多用emoji装饰
- 描述要真诚、有分享感
- 标签要精准定位人群
""",
            'formal': """
正式风格要求：
- 标题简洁专业
- 描述完整有条理
- 不使用emoji
- 标签准确描述内容
"""
        }

        tone_guides = {
            'casual': '语气轻松随意，像朋友聊天',
            'professional': '语气专业可靠，有权威感',
            'humorous': '语气幽默风趣，让人想笑',
            'emotional': '语气有感情，能引起共鸣'
        }

        mood_keywords = {
            'exciting': '激动、兴奋、热血、燃',
            'happy': '开心、快乐、治愈、美好',
            'sad': '感动、怀念、思念、不舍',
            'calm': '平静、舒适、放松、惬意',
            'nostalgic': '怀旧、回忆、青春、岁月',
            'relaxed': '放松、休闲、慢生活、享受',
            'neutral': '日常、记录、生活、分享'
        }

        prompt = f"""你是一个专业的短视频文案创作者。请根据以下视频信息生成文案。

## 视频信息
- 视频数量：{summary['video_count']} 个
- 总时长：{summary['total_duration']:.1f} 秒
- 主要情绪：{summary['primary_mood']} ({mood_keywords.get(summary['primary_mood'], '')})
- 情绪类型：{', '.join(summary['all_moods'])}
- 视频描述：{'; '.join(summary['descriptions'][:3])}
- 亮点：{', '.join(summary['highlights'][:5])}

## 风格要求
{style_guides.get(style, style_guides['douyin'])}

## 语气要求
{tone_guides.get(tone, tone_guides['casual'])}

## 输出格式
请以 JSON 格式输出：
{{
    "title": "视频标题（15-30字，吸引眼球）",
    "description": "视频描述（50-100字，引导互动）",
    "tags": ["标签1", "标签2", "标签3", "标签4", "标签5"],
    "hook": "开头一句话钩子（用于视频开头字幕）",
    "call_to_action": "互动引导语（如：双击关注不迷路）"
}}

只返回 JSON，不要其他内容。
"""
        return prompt

    def _call_ai(self, prompt: str) -> Dict[str, Any]:
        """调用智谱 AI"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.8,  # 稍高的温度让文案更有创意
            "max_tokens": 500
        }

        try:
            response = requests.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=30
            )

            if response.status_code != 200:
                raise Exception(f"API 请求失败: {response.status_code}")

            result = response.json()
            content = result['choices'][0]['message']['content']

            return self._parse_result(content)

        except Exception as e:
            print(f"⚠️ AI 文案生成失败: {e}")
            return self._fallback_copy()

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
                'title': parsed.get('title', '精彩 Vlog'),
                'description': parsed.get('description', '记录美好生活'),
                'tags': parsed.get('tags', ['vlog', '日常', '生活']),
                'hook': parsed.get('hook', ''),
                'call_to_action': parsed.get('call_to_action', '喜欢就点个赞吧~')
            }

        except Exception as e:
            print(f"⚠️ 解析文案失败: {e}")
            return self._fallback_copy()

    def _fallback_copy(self) -> Dict[str, Any]:
        """备用文案"""
        return {
            'title': '✨ 记录生活的美好瞬间',
            'description': '每一个平凡的日子都值得被记录。这是我的 Vlog，分享给你们~',
            'tags': ['vlog', '日常', '生活记录', '治愈', '分享'],
            'hook': '生活需要仪式感',
            'call_to_action': '喜欢的话记得点赞关注哦~'
        }

    def generate_multiple_versions(
        self,
        video_analyses: List[Dict[str, Any]],
        count: int = 3
    ) -> List[Dict[str, Any]]:
        """
        生成多个版本的文案供选择

        Args:
            video_analyses: 视频分析结果
            count: 生成数量

        Returns:
            多个文案版本列表
        """
        versions = []
        
        # 不同风格组合
        styles = [
            ('douyin', 'casual'),
            ('douyin', 'humorous'),
            ('douyin', 'emotional'),
        ]

        for i in range(min(count, len(styles))):
            style, tone = styles[i]
            copy = self.generate_copy(video_analyses, style, tone)
            copy['version'] = i + 1
            copy['style'] = style
            copy['tone'] = tone
            versions.append(copy)

        return versions


# 快捷函数
def generate_douyin_copy(video_analyses: List[Dict[str, Any]]) -> Dict[str, Any]:
    """快速生成抖音文案"""
    writer = AICopywriter()
    return writer.generate_copy(video_analyses, style='douyin', tone='casual')


def generate_xiaohongshu_copy(video_analyses: List[Dict[str, Any]]) -> Dict[str, Any]:
    """快速生成小红书文案"""
    writer = AICopywriter()
    return writer.generate_copy(video_analyses, style='xiaohongshu', tone='casual')


if __name__ == "__main__":
    # 测试
    test_analyses = [
        {
            'name': 'test.mp4',
            'duration': 30,
            'mood': 'happy',
            'score': 8,
            'description': '阳光明媚的一天，在公园散步',
            'highlights': ['蓝天白云', '绿树成荫', '小狗玩耍']
        }
    ]

    writer = AICopywriter()
    result = writer.generate_copy(test_analyses)

    print("\n📝 生成的文案:")
    print(f"标题: {result['title']}")
    print(f"描述: {result['description']}")
    print(f"标签: {', '.join(result['tags'])}")
    print(f"钩子: {result['hook']}")
    print(f"互动: {result['call_to_action']}")
