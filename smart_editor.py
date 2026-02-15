"""
智能剪辑器 - 完整的 AI 驱动视频剪辑流水线

使用方法：
    from smart_editor import SmartEditor
    
    editor = SmartEditor()
    result = editor.auto_edit(
        video_paths=["video1.mp4", "video2.mp4"],
        style="douyin"
    )
"""

import os
import json
from typing import Dict, List, Any, Optional
from datetime import datetime

# 导入各模块
from video_analyzer import VideoAnalyzer
from ai_director import AIDirector
from ffmpeg_editor import FFmpegEditor
from ffmpeg_effects import get_all_effects


class SmartEditor:
    """
    智能剪辑器 - AI 全自动视频剪辑
    
    流程：
    1. 视频分析 (VideoAnalyzer) - 理解视频内容
    2. AI 决策 (AIDirector) - 智能选择效果
    3. FFmpeg 执行 (FFmpegEditor) - 渲染最终视频
    """
    
    def __init__(self, output_dir: str = "outputs"):
        self.output_dir = output_dir
        self.analyzer = VideoAnalyzer()
        self.director = AIDirector()
        self.editor = FFmpegEditor(output_dir)
        
        os.makedirs(output_dir, exist_ok=True)
        
        print("🎬 智能剪辑器初始化完成")
    
    def auto_edit(
        self,
        video_paths: List[str],
        style: str = "auto",
        target_duration: Optional[float] = None,
        user_preference: Optional[str] = None,
        output_name: Optional[str] = None,
        save_plan: bool = True,
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """
        全自动 AI 剪辑
        
        Args:
            video_paths: 输入视频路径列表
            style: 风格 (auto/douyin/cinematic/vlog/professional/vintage/energetic)
            target_duration: 目标时长（秒），None 为自动
            user_preference: 用户偏好描述（如 "要更有节奏感"）
            output_name: 输出文件名
            save_plan: 是否保存剪辑方案
            progress_callback: 进度回调 callback(progress: float, message: str)
            
        Returns:
            {
                "output_path": str,  # 输出视频路径
                "plan": dict,        # 剪辑方案
                "analyses": list,    # 视频分析结果
                "stats": dict        # 统计信息
            }
        """
        start_time = datetime.now()
        
        def report(progress, message):
            print(f"📊 {progress:.0f}% - {message}")
            if progress_callback:
                progress_callback(progress, message)
        
        # ===== 阶段 1: 视频分析 =====
        report(10, "正在分析视频内容...")
        
        from pathlib import Path
        video_path_objs = [Path(p) for p in video_paths]
        
        analyses = self.analyzer.analyze_batch(video_path_objs)
        
        for i, analysis in enumerate(analyses):
            report(10 + ((i+1) / len(video_paths)) * 20, f"分析视频 {i+1}/{len(video_paths)}")
            print(f"  📹 视频 {i+1}: {analysis.get('mood', 'unknown')} 情绪, "
                  f"评分 {analysis.get('score', 0)}")
        
        # ===== 阶段 2: AI 决策 =====
        report(35, "AI 导演正在设计剪辑方案...")
        
        plan = self.director.create_editing_plan(
            analyses,
            style=style,
            target_duration=target_duration,
            user_preference=user_preference
        )
        
        # 显示 AI 的决策
        if plan.get('detected_content'):
            print(f"  📹 识别内容: {plan.get('detected_content')}")
        if plan.get('detected_mood'):
            print(f"  💭 识别情绪: {plan.get('detected_mood')}")
        if plan.get('chosen_style'):
            print(f"  🎯 选择风格: {plan.get('chosen_style')}")
            if plan.get('style_reason'):
                print(f"     原因: {plan.get('style_reason')}")
        print(f"  🎨 色彩风格: {plan.get('global_color_style', 'normal')}")
        print(f"  🎬 片段数量: {len(plan.get('clips', []))}")
        
        # 保存剪辑方案
        if save_plan:
            plan_path = os.path.join(self.output_dir, "editing_plan.json")
            with open(plan_path, "w", encoding="utf-8") as f:
                json.dump(plan, f, ensure_ascii=False, indent=2)
            print(f"  💾 剪辑方案已保存: {plan_path}")
        
        # ===== 阶段 2.5: 生成 BGM（可选）=====
        generated_music = None
        audio_plan = plan.get("audio_plan", {})
        chosen_style = plan.get("chosen_style", style)
        
        # 如果方案建议生成 BGM
        if audio_plan.get("generate_bgm", False):
            try:
                report(45, "正在生成背景音乐...")
                from music_generator import MiniMaxMusicGenerator
                
                generator = MiniMaxMusicGenerator()
                music_result = generator.generate_bgm_for_video(
                    analyses,
                    style=chosen_style,
                    target_duration=target_duration
                )
                
                generated_music = music_result["audio_path"]
                print(f"  🎵 BGM 生成成功: {music_result['duration']:.1f}秒")
                print(f"     路径: {generated_music}")
                
                # 更新方案，添加生成的音乐路径
                plan["generated_music"] = {
                    "path": generated_music,
                    "duration": music_result["duration"],
                    "prompt": music_result["prompt"]
                }
                
            except Exception as e:
                print(f"  ⚠️ BGM 生成失败: {e}，将使用原始音频")
                generated_music = None
        
        # ===== 阶段 3: 执行剪辑 =====
        report(50, "正在执行剪辑...")
        
        if not output_name:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_name = f"smart_edit_{style}_{timestamp}.mp4"
        
        output_path = os.path.join(self.output_dir, output_name)
        
        def editor_progress(progress, message):
            # 将编辑器进度映射到 50-95%
            mapped_progress = 50 + (progress / 100) * 45
            report(mapped_progress, message)
        
        output_path = self.editor.execute_plan(
            video_paths,
            plan,
            output_path,
            progress_callback=editor_progress
        )
        
        # ===== 完成 =====
        report(100, "剪辑完成！")
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        result = {
            "output_path": output_path,
            "plan": plan,
            "analyses": analyses,
            "stats": {
                "total_time": duration,
                "input_videos": len(video_paths),
                "style": style,
                "timestamp": end_time.isoformat()
            }
        }
        
        print(f"\n✅ 智能剪辑完成！")
        print(f"   输出: {output_path}")
        print(f"   耗时: {duration:.1f} 秒")
        print(f"   导演备注: {plan.get('director_notes', '无')}")
        
        return result
    
    def interactive_edit(
        self,
        video_paths: List[str],
        style: str = "auto"
    ) -> Dict[str, Any]:
        """
        交互式剪辑 - 先生成方案，允许用户调整后再执行
        
        Returns:
            {
                "plan": dict,      # 剪辑方案
                "analyses": list,  # 分析结果
            }
        """
        print("🎬 交互式剪辑模式")
        print("=" * 50)
        
        # 分析视频
        print("\n📹 第一步：分析视频...")
        from pathlib import Path
        video_path_objs = [Path(p) for p in video_paths]
        analyses = self.analyzer.analyze_batch(video_path_objs)
        for i, analysis in enumerate(analyses):
            print(f"  分析 {i+1}/{len(video_paths)}: {os.path.basename(video_paths[i])}")
        
        # 生成方案
        print("\n🎨 第二步：生成剪辑方案...")
        plan = self.director.create_editing_plan(analyses, style=style)
        
        # 显示方案
        print("\n📋 剪辑方案预览：")
        print(f"  整体风格: {plan.get('overall_style')}")
        print(f"  色彩风格: {plan.get('global_color_style')}")
        print(f"\n  片段配置:")
        
        for clip in plan.get("clips", []):
            print(f"    片段 {clip.get('clip_index')}:")
            print(f"      - 速度: {clip.get('speed_effect')}")
            print(f"      - 特效: {clip.get('visual_effect')}")
            print(f"      - 转场: {clip.get('transition_to_next')}")
            print(f"      - 原因: {clip.get('reason', '无')}")
        
        print(f"\n  导演备注: {plan.get('director_notes', '无')}")
        
        return {
            "plan": plan,
            "analyses": analyses,
            "video_paths": video_paths
        }
    
    def execute_plan(
        self,
        video_paths: List[str],
        plan: Dict[str, Any],
        output_name: Optional[str] = None
    ) -> str:
        """执行已有的剪辑方案"""
        
        if not output_name:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_name = f"edited_{timestamp}.mp4"
        
        output_path = os.path.join(self.output_dir, output_name)
        
        return self.editor.execute_plan(video_paths, plan, output_path)
    
    def refine_and_edit(
        self,
        video_paths: List[str],
        plan: Dict[str, Any],
        feedback: str,
        output_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        根据反馈优化方案并执行
        
        Args:
            video_paths: 视频路径
            plan: 原剪辑方案
            feedback: 用户反馈（如 "转场太慢了，要更有节奏感"）
            output_name: 输出文件名
        """
        print(f"🔄 根据反馈优化方案: {feedback}")
        
        # AI 优化方案
        new_plan = self.director.refine_plan(plan, feedback)
        
        # 执行新方案
        output_path = self.execute_plan(video_paths, new_plan, output_name)
        
        return {
            "output_path": output_path,
            "plan": new_plan
        }
    
    @staticmethod
    def list_styles() -> Dict[str, str]:
        """列出可用的风格"""
        return {
            "auto": "根据内容自动判断最佳风格",
            "douyin": "抖音/TikTok 风格：快节奏、强转场、高饱和",
            "cinematic": "电影风格：慢节奏、暗角、电影色调、黑边",
            "vlog": "Vlog 风格：自然色彩、平滑转场、轻松节奏",
            "professional": "专业风格：简洁转场、清晰画面、稳定节奏",
            "vintage": "复古风格：怀旧色调、胶片颗粒、淡入淡出",
            "energetic": "活力风格：快节奏、鲜艳色彩、动感转场"
        }
    
    @staticmethod
    def list_effects() -> Dict[str, Any]:
        """列出所有可用效果"""
        return get_all_effects()


# 命令行入口
def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="AI 智能视频剪辑器")
    parser.add_argument("videos", nargs="+", help="输入视频文件")
    parser.add_argument("-s", "--style", default="auto", 
                       choices=["auto", "douyin", "cinematic", "vlog", "professional", "vintage", "energetic"],
                       help="剪辑风格")
    parser.add_argument("-o", "--output", help="输出文件名")
    parser.add_argument("-p", "--preference", help="用户偏好描述")
    parser.add_argument("--interactive", action="store_true", help="交互式模式")
    
    args = parser.parse_args()
    
    editor = SmartEditor()
    
    if args.interactive:
        result = editor.interactive_edit(args.videos, args.style)
        print("\n请检查方案后，使用 execute_plan() 执行")
    else:
        result = editor.auto_edit(
            args.videos,
            style=args.style,
            output_name=args.output,
            user_preference=args.preference
        )
        print(f"\n🎉 视频已生成: {result['output_path']}")


if __name__ == "__main__":
    main()
