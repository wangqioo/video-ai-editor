"""
AI 导演模块 - 根据视频分析结果，智能选择剪辑效果
"""

import json
import os
from typing import Dict, List, Any, Optional
from zhipuai import ZhipuAI
from dotenv import load_dotenv
from ffmpeg_effects import get_all_effects, TRANSITIONS, COLOR_STYLES, VISUAL_EFFECTS, SPEED_EFFECTS

load_dotenv()

class AIDirector:
    """AI 导演 - 智能决策剪辑方案"""
    
    def __init__(self):
        self.client = ZhipuAI(api_key=os.getenv("ZHIPU_API_KEY"))
        self.model = "glm-4-flash"
        self.available_effects = get_all_effects()
    
    def create_editing_plan(
        self, 
        video_analyses: List[Dict[str, Any]],
        style: str = "auto",
        target_duration: Optional[float] = None,
        user_preference: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        根据视频分析结果，创建完整的剪辑方案
        
        Args:
            video_analyses: 视频分析结果列表 (来自 video_analyzer)
            style: 风格 (auto/douyin/cinematic/vlog/professional)
            target_duration: 目标时长（秒）
            user_preference: 用户额外偏好描述
            
        Returns:
            剪辑方案 JSON
        """
        prompt = self._build_prompt(video_analyses, style, target_duration, user_preference)
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self._get_system_prompt()},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7
            )
            
            result = response.choices[0].message.content
            plan = self._parse_result(result)
            
            # 验证并补充默认值
            plan = self._validate_and_fill(plan, video_analyses)
            
            return plan
            
        except Exception as e:
            print(f"⚠️ AI 决策失败: {e}")
            return self._fallback_plan(video_analyses, style)
    
    def _get_system_prompt(self) -> str:
        """系统提示词"""
        return """你是一个专业的视频剪辑 AI 导演，拥有多年短视频和电影剪辑经验。

你的核心能力：
1. **内容理解** - 看懂视频在拍什么（人物、风景、美食、运动、日常等）
2. **情绪感知** - 感受视频的情绪基调（激情、温馨、悲伤、搞笑等）
3. **风格判断** - 根据内容和情绪，自动选择最合适的剪辑风格
4. **效果匹配** - 为每个片段选择最能增强表达的效果

你的剪辑哲学：
- 运动/舞蹈/激情内容 → 快节奏、强转场、高饱和（抖音风格）
- 风景/旅行/慢生活 → 慢节奏、暗角、电影色调（电影风格）
- 日常/记录/分享 → 自然色彩、平滑转场（Vlog风格）
- 怀旧/回忆/老照片 → 复古色调、胶片颗粒（复古风格）
- 美食/产品/展示 → 清晰锐利、专业色彩（专业风格）

你必须输出有效的 JSON 格式剪辑方案。"""

    def _build_prompt(
        self, 
        analyses: List[Dict[str, Any]], 
        style: str,
        target_duration: Optional[float],
        user_preference: Optional[str]
    ) -> str:
        """构建提示词"""
        
        # 视频分析摘要
        video_summaries = []
        for i, analysis in enumerate(analyses):
            summary = {
                "clip_index": i + 1,
                "duration": analysis.get("duration", 3),
                "mood": analysis.get("mood", "neutral"),
                "highlights": analysis.get("highlights", []),
                "score": analysis.get("score", 50),
                "description": analysis.get("description", "")
            }
            video_summaries.append(summary)
        
        # 可用效果
        effects_summary = json.dumps(self.available_effects, ensure_ascii=False, indent=2)
        
        # 根据是否自动模式，生成不同的提示
        if style == "auto":
            style_instruction = """
## 你的任务（自动模式）

**第一步：判断最合适的风格**
根据视频内容和情绪，从以下风格中选择最合适的一个：
- **douyin**: 运动/舞蹈/激情/搞笑/节奏感强的内容
- **cinematic**: 风景/旅行/慢生活/有故事感的内容
- **vlog**: 日常记录/生活分享/人物为主的内容
- **professional**: 产品展示/教程/正式场合的内容
- **vintage**: 怀旧/回忆/老照片风格的内容
- **energetic**: 派对/庆祝/充满活力的内容

**第二步：根据选定风格，选择匹配的效果组合**

风格与效果的对应关系：
- douyin → vibrant色彩 + circleopen/slideright/radial转场 + 可能用fast速度
- cinematic → cinematic色彩 + vignette特效 + fade/fadeblack转场 + 可能用slow速度
- vlog → warm/normal色彩 + smoothright/fade转场 + normal速度
- professional → normal色彩 + fade/wipeleft转场 + sharpen特效
- vintage → vintage/sepia色彩 + film_grain/old_film特效 + fadewhite转场
- energetic → vibrant色彩 + radial/circleopen转场 + 可能用fast速度"""
        else:
            style_guides = {
                "douyin": "抖音/TikTok 风格：快节奏、强转场、高饱和",
                "cinematic": "电影风格：慢节奏、暗角、电影色调、淡转场",
                "vlog": "Vlog 风格：自然色彩、平滑转场、轻松节奏",
                "professional": "专业风格：简洁转场、清晰画面、稳定节奏",
                "vintage": "复古风格：怀旧色调、胶片颗粒、淡入淡出",
                "energetic": "活力风格：快节奏、鲜艳色彩、动感转场"
            }
            style_instruction = f"""
## 你的任务（指定风格：{style}）

用户指定了 **{style}** 风格：{style_guides.get(style, '')}

请严格按照这个风格选择效果组合。"""
        
        prompt = f"""## 视频分析结果

{json.dumps(video_summaries, ensure_ascii=False, indent=2)}

## 可用的剪辑效果

{effects_summary}
{style_instruction}

## 额外要求
- **目标时长**: {target_duration if target_duration else '保持原始时长'}秒
- **用户偏好**: {user_preference if user_preference else '无特殊要求'}

## 输出格式

请输出以下 JSON 格式的剪辑方案：

```json
{{
  "detected_content": "视频内容类型（如：运动/风景/日常/美食等）",
  "detected_mood": "整体情绪（如：激情/温馨/平静/搞笑等）",
  "chosen_style": "选择的风格（douyin/cinematic/vlog/professional/vintage/energetic）",
  "style_reason": "为什么选择这个风格（一句话）",
  "overall_style": "整体风格的详细描述",
  "global_color_style": "全局色彩风格 key",
  "clips": [
    {{
      "clip_index": 1,
      "speed_effect": "速度效果 key",
      "visual_effect": "视觉特效 key",
      "audio_effect": "音频效果 key",
      "transition_to_next": "转场效果 key",
      "transition_duration": 0.5,
      "reason": "为什么这样选择（简短）"
    }}
  ],
  "audio_plan": {{
    "use_original_audio": true,
    "generate_bgm": false,
    "background_music_style": "如果需要 BGM，描述风格（如：快节奏电子乐/轻松民谣/电影配乐）",
    "audio_ducking": false
  }},
  "director_notes": "导演备注，解释整体创意思路"
}}
```

重要：
1. 所有效果 key 必须来自上面提供的可用效果列表
2. 根据视频内容和情绪做出合理的选择
3. 保持整体风格的统一性
4. 在 reason 中简要说明选择理由
5. **BGM 生成建议**：
   - 如果视频原声质量好/有重要对话，设置 generate_bgm: false，保留原声
   - 如果视频是纯画面/需要氛围感，设置 generate_bgm: true，并在 background_music_style 中描述需要的音乐风格
   - 抖音/活力风格通常需要 BGM，电影/Vlog 风格根据内容决定"""

        return prompt
    
    def _parse_result(self, result: str) -> Dict[str, Any]:
        """解析 AI 返回的 JSON"""
        # 提取 JSON
        try:
            # 尝试找到 JSON 块
            if "```json" in result:
                json_str = result.split("```json")[1].split("```")[0]
            elif "```" in result:
                json_str = result.split("```")[1].split("```")[0]
            else:
                json_str = result
            
            return json.loads(json_str.strip())
        except:
            # 尝试直接解析
            try:
                return json.loads(result)
            except:
                return {}
    
    def _validate_and_fill(self, plan: Dict[str, Any], analyses: List[Dict]) -> Dict[str, Any]:
        """验证并填充默认值"""
        
        # 全局默认值
        if "global_color_style" not in plan:
            plan["global_color_style"] = "normal"
        if "overall_style" not in plan:
            plan["overall_style"] = "auto"
        
        # 验证全局色彩风格
        if plan["global_color_style"] not in COLOR_STYLES:
            plan["global_color_style"] = "normal"
        
        # 验证每个片段
        if "clips" not in plan or not plan["clips"]:
            plan["clips"] = []
            for i, analysis in enumerate(analyses):
                plan["clips"].append(self._default_clip_plan(i, analysis))
        else:
            for i, clip in enumerate(plan["clips"]):
                clip = self._validate_clip(clip, i, analyses[i] if i < len(analyses) else {})
                plan["clips"][i] = clip
        
        # 音频计划
        if "audio_plan" not in plan:
            plan["audio_plan"] = {
                "use_original_audio": True,
                "generate_bgm": False,
                "background_music_style": None,
                "audio_ducking": False
            }
        else:
            # 确保 generate_bgm 字段存在
            if "generate_bgm" not in plan["audio_plan"]:
                plan["audio_plan"]["generate_bgm"] = bool(plan["audio_plan"].get("background_music_style"))
        
        return plan
    
    def _validate_clip(self, clip: Dict, index: int, analysis: Dict) -> Dict:
        """验证单个片段配置"""
        
        # 必需字段
        clip["clip_index"] = index + 1
        
        # 速度效果
        if clip.get("speed_effect") not in SPEED_EFFECTS:
            clip["speed_effect"] = "normal"
        
        # 视觉特效
        if clip.get("visual_effect") not in VISUAL_EFFECTS:
            clip["visual_effect"] = "none"
        
        # 转场
        if clip.get("transition_to_next") not in TRANSITIONS:
            clip["transition_to_next"] = "fade"
        
        # 转场时长
        if "transition_duration" not in clip:
            clip["transition_duration"] = 0.5
        
        return clip
    
    def _default_clip_plan(self, index: int, analysis: Dict) -> Dict:
        """生成默认片段方案"""
        mood = analysis.get("mood", "neutral")
        
        # 根据情绪选择默认效果
        mood_defaults = {
            "exciting": {"transition": "circleopen", "speed": "normal", "visual": "vignette"},
            "happy": {"transition": "slideright", "speed": "normal", "visual": "none"},
            "sad": {"transition": "fade", "speed": "slow", "visual": "vignette"},
            "calm": {"transition": "fade", "speed": "normal", "visual": "none"},
            "nostalgic": {"transition": "fadewhite", "speed": "normal", "visual": "film_grain"},
            "dramatic": {"transition": "fadeblack", "speed": "slow_smooth", "visual": "vignette"},
            "energetic": {"transition": "radial", "speed": "fast", "visual": "none"},
        }
        
        defaults = mood_defaults.get(mood, {"transition": "fade", "speed": "normal", "visual": "none"})
        
        return {
            "clip_index": index + 1,
            "speed_effect": defaults["speed"],
            "visual_effect": defaults["visual"],
            "audio_effect": "fade_in_out" if index == 0 else "normal",
            "transition_to_next": defaults["transition"],
            "transition_duration": 0.5,
            "reason": f"根据 {mood} 情绪自动选择"
        }
    
    def _fallback_plan(self, analyses: List[Dict], style: str) -> Dict[str, Any]:
        """降级方案"""
        
        # 根据风格选择默认配置
        style_configs = {
            "douyin": {"color": "vibrant", "transition": "circleopen"},
            "cinematic": {"color": "cinematic", "transition": "fade"},
            "vlog": {"color": "warm", "transition": "smoothright"},
            "professional": {"color": "normal", "transition": "fade"},
            "vintage": {"color": "vintage", "transition": "fadewhite"},
        }
        
        config = style_configs.get(style, {"color": "normal", "transition": "fade"})
        
        clips = []
        for i, analysis in enumerate(analyses):
            clips.append(self._default_clip_plan(i, analysis))
        
        return {
            "overall_style": style,
            "global_color_style": config["color"],
            "clips": clips,
            "audio_plan": {
                "use_original_audio": True,
                "generate_bgm": False,
                "background_music_style": None,
                "audio_ducking": False
            },
            "director_notes": "使用降级方案，基于视频情绪自动选择效果"
        }
    
    def refine_plan(self, plan: Dict[str, Any], feedback: str) -> Dict[str, Any]:
        """
        根据用户反馈优化剪辑方案
        
        Args:
            plan: 当前剪辑方案
            feedback: 用户反馈
            
        Returns:
            优化后的方案
        """
        prompt = f"""## 当前剪辑方案

{json.dumps(plan, ensure_ascii=False, indent=2)}

## 用户反馈

{feedback}

## 可用效果

{json.dumps(self.available_effects, ensure_ascii=False, indent=2)}

请根据用户反馈，修改剪辑方案。输出完整的新 JSON 方案。"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self._get_system_prompt()},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7
            )
            
            result = response.choices[0].message.content
            new_plan = self._parse_result(result)
            return self._validate_and_fill(new_plan, plan.get("clips", []))
            
        except Exception as e:
            print(f"⚠️ 方案优化失败: {e}")
            return plan


# 便捷函数
def auto_plan(video_analyses: List[Dict], style: str = "auto") -> Dict[str, Any]:
    """快速生成剪辑方案"""
    director = AIDirector()
    return director.create_editing_plan(video_analyses, style=style)


if __name__ == "__main__":
    # 测试
    test_analyses = [
        {"duration": 3, "mood": "exciting", "highlights": ["动作场景"], "score": 85, "description": "激烈的运动画面"},
        {"duration": 4, "mood": "calm", "highlights": ["风景"], "score": 70, "description": "平静的自然风光"},
        {"duration": 3, "mood": "happy", "highlights": ["笑容"], "score": 90, "description": "欢快的人物特写"}
    ]
    
    director = AIDirector()
    plan = director.create_editing_plan(test_analyses, style="douyin")
    
    print("🎬 AI 剪辑方案：")
    print(json.dumps(plan, ensure_ascii=False, indent=2))
