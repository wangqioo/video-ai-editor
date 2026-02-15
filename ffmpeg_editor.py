"""
FFmpeg 编辑器 - 执行 AI 剪辑方案
"""

import os
import subprocess
import json
from typing import Dict, List, Any, Optional
from ffmpeg_effects import (
    TRANSITIONS, COLOR_STYLES, VISUAL_EFFECTS, 
    SPEED_EFFECTS, AUDIO_EFFECTS, get_effect_filter
)


class FFmpegEditor:
    """FFmpeg 视频编辑器 - 执行剪辑方案"""
    
    def __init__(self, output_dir: str = "outputs"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        self.temp_dir = os.path.join(output_dir, "temp_ffmpeg")
        os.makedirs(self.temp_dir, exist_ok=True)
    
    def execute_plan(
        self, 
        video_paths: List[str], 
        plan: Dict[str, Any],
        output_path: Optional[str] = None,
        progress_callback: Optional[callable] = None
    ) -> str:
        """
        执行完整的剪辑方案
        
        Args:
            video_paths: 输入视频路径列表
            plan: AI 生成的剪辑方案
            output_path: 输出路径
            progress_callback: 进度回调函数
            
        Returns:
            输出视频路径
        """
        if not output_path:
            output_path = os.path.join(self.output_dir, "ai_edited_video.mp4")
        
        total_steps = len(video_paths) + 2  # 处理每个片段 + 合成 + 最终处理
        current_step = 0
        
        def report_progress(step_name):
            nonlocal current_step
            current_step += 1
            if progress_callback:
                progress_callback(current_step / total_steps * 100, step_name)
            print(f"📹 [{current_step}/{total_steps}] {step_name}")
        
        # 1. 处理每个片段
        processed_clips = []
        clips_config = plan.get("clips", [])
        global_color = plan.get("global_color_style", "normal")
        
        for i, video_path in enumerate(video_paths):
            clip_plan = clips_config[i] if i < len(clips_config) else {}
            
            report_progress(f"处理片段 {i+1}/{len(video_paths)}")
            
            processed_path = self._process_single_clip(
                video_path, 
                clip_plan, 
                global_color,
                i
            )
            processed_clips.append(processed_path)
        
        # 2. 添加转场并合成
        report_progress("添加转场效果")
        
        if len(processed_clips) == 1:
            merged_path = processed_clips[0]
        else:
            merged_path = self._merge_with_transitions(processed_clips, clips_config)
        
        # 3. 最终处理（音频淡入淡出等）
        report_progress("最终处理")
        
        self._final_process(merged_path, output_path, plan)
        
        # 清理临时文件
        self._cleanup_temp()
        
        print(f"✅ 视频剪辑完成: {output_path}")
        return output_path
    
    def _process_single_clip(
        self, 
        input_path: str, 
        clip_plan: Dict, 
        global_color: str,
        index: int
    ) -> str:
        """处理单个视频片段"""
        
        output_path = os.path.join(self.temp_dir, f"clip_{index:03d}.mp4")
        
        # 构建滤镜链
        video_filters = []
        audio_filters = []
        
        # 1. 速度效果
        speed_effect = clip_plan.get("speed_effect", "normal")
        if speed_effect in SPEED_EFFECTS and SPEED_EFFECTS[speed_effect]["video_filter"]:
            video_filters.append(SPEED_EFFECTS[speed_effect]["video_filter"])
            if SPEED_EFFECTS[speed_effect]["audio_filter"]:
                audio_filters.append(SPEED_EFFECTS[speed_effect]["audio_filter"])
        
        # 2. 全局色彩风格
        if global_color in COLOR_STYLES and COLOR_STYLES[global_color]["filter"]:
            video_filters.append(COLOR_STYLES[global_color]["filter"])
        
        # 3. 视觉特效
        visual_effect = clip_plan.get("visual_effect", "none")
        if visual_effect in VISUAL_EFFECTS and VISUAL_EFFECTS[visual_effect]["filter"]:
            # 某些复杂滤镜需要特殊处理
            effect_filter = VISUAL_EFFECTS[visual_effect]["filter"]
            if "split" not in effect_filter:  # 简单滤镜
                video_filters.append(effect_filter)
        
        # 构建命令
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
        cmd.extend(["-i", input_path])
        
        if video_filters:
            cmd.extend(["-vf", ",".join(video_filters)])
        
        if audio_filters:
            cmd.extend(["-af", ",".join(audio_filters)])
        
        cmd.extend(["-c:v", "libx264", "-preset", "fast", "-crf", "23"])
        cmd.extend(["-c:a", "aac", "-b:a", "128k"])
        cmd.append(output_path)
        
        try:
            subprocess.run(cmd, check=True, capture_output=True)
        except subprocess.CalledProcessError as e:
            print(f"⚠️ 片段处理失败，使用原始视频: {e.stderr.decode() if e.stderr else ''}")
            # 降级：直接复制
            subprocess.run([
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", input_path, "-c", "copy", output_path
            ], check=True)
        
        return output_path
    
    def _merge_with_transitions(
        self, 
        clip_paths: List[str], 
        clips_config: List[Dict]
    ) -> str:
        """使用 xfade 合并视频并添加转场"""
        
        if len(clip_paths) < 2:
            return clip_paths[0]
        
        # 获取每个视频的时长
        durations = []
        for path in clip_paths:
            duration = self._get_video_duration(path)
            durations.append(duration)
        
        # 逐步合并（两两合并）
        current_video = clip_paths[0]
        current_duration = durations[0]
        
        for i in range(1, len(clip_paths)):
            next_video = clip_paths[i]
            next_duration = durations[i]
            
            # 获取转场配置
            clip_config = clips_config[i-1] if i-1 < len(clips_config) else {}
            transition_type = clip_config.get("transition_to_next", "fade")
            transition_duration = clip_config.get("transition_duration", 0.5)
            
            # 验证转场类型
            if transition_type not in TRANSITIONS:
                transition_type = "fade"
            
            # 确保转场时长不超过任一视频
            transition_duration = min(
                transition_duration, 
                current_duration - 0.1, 
                next_duration - 0.1
            )
            transition_duration = max(0.2, transition_duration)  # 最小 0.2 秒
            
            # 计算偏移（第二个视频开始的时间点）
            offset = current_duration - transition_duration
            
            output_path = os.path.join(self.temp_dir, f"merged_{i:03d}.mp4")
            
            # xfade 命令
            cmd = [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", current_video,
                "-i", next_video,
                "-filter_complex",
                f"[0:v][1:v]xfade=transition={transition_type}:duration={transition_duration}:offset={offset}[v];"
                f"[0:a][1:a]acrossfade=d={transition_duration}[a]",
                "-map", "[v]",
                "-map", "[a]",
                "-c:v", "libx264", "-preset", "fast", "-crf", "23",
                "-c:a", "aac", "-b:a", "128k",
                output_path
            ]
            
            try:
                subprocess.run(cmd, check=True, capture_output=True)
                current_video = output_path
                current_duration = current_duration + next_duration - transition_duration
            except subprocess.CalledProcessError as e:
                print(f"⚠️ 转场失败，使用简单拼接: {e.stderr.decode() if e.stderr else ''}")
                # 降级：简单拼接
                current_video = self._simple_concat([current_video, next_video], f"concat_{i:03d}.mp4")
                current_duration = current_duration + next_duration
        
        return current_video
    
    def _simple_concat(self, video_paths: List[str], output_name: str) -> str:
        """简单拼接（不带转场）"""
        
        output_path = os.path.join(self.temp_dir, output_name)
        
        # 创建拼接列表
        list_path = os.path.join(self.temp_dir, "concat_list.txt")
        with open(list_path, "w") as f:
            for path in video_paths:
                f.write(f"file '{os.path.abspath(path)}'\n")
        
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", list_path,
            "-c:v", "libx264", "-preset", "fast",
            "-c:a", "aac",
            output_path
        ]
        
        subprocess.run(cmd, check=True, capture_output=True)
        return output_path
    
    def _final_process(
        self, 
        input_path: str, 
        output_path: str, 
        plan: Dict[str, Any]
    ):
        """最终处理（音频淡入淡出、BGM混合等）"""
        
        audio_plan = plan.get("audio_plan", {})
        generated_music = plan.get("generated_music", {}).get("path")
        
        # 获取视频时长
        duration = self._get_video_duration(input_path)
        
        # 如果有生成的 BGM，混合音频
        if generated_music and os.path.exists(generated_music):
            # 混合视频原声和 BGM
            cmd = [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", input_path,
                "-i", generated_music,
                "-filter_complex",
                f"[0:a]volume=0.3[v0];[1:a]volume=0.7[v1];[v0][v1]amix=inputs=2:duration=first:dropout_transition=2[out]",
                "-map", "0:v",
                "-map", "[out]",
                "-c:v", "copy",
                "-c:a", "aac", "-b:a", "128k",
                "-shortest",  # 以最短的流为准
                output_path
            ]
            
            # 添加淡入淡出
            if audio_plan.get("fade_audio", True):
                fade_out_start = max(0, duration - 1)
                cmd = [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", input_path,
                    "-i", generated_music,
                    "-filter_complex",
                    f"[0:a]volume=0.3,afade=t=in:st=0:d=0.5,afade=t=out:st={fade_out_start}:d=1[v0];"
                    f"[1:a]volume=0.7,afade=t=in:st=0:d=0.5,afade=t=out:st={fade_out_start}:d=1[v1];"
                    f"[v0][v1]amix=inputs=2:duration=first:dropout_transition=2[out]",
                    "-map", "0:v",
                    "-map", "[out]",
                    "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "128k",
                    "-shortest",
                    output_path
                ]
            
            subprocess.run(cmd, check=True, capture_output=True)
        else:
            # 没有 BGM，只处理原声
            cmd = [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", input_path
            ]
            
            # 音频处理
            audio_filters = []
            
            # 淡入淡出
            if audio_plan.get("fade_audio", True):
                fade_out_start = max(0, duration - 1)
                audio_filters.append(f"afade=t=in:st=0:d=0.5,afade=t=out:st={fade_out_start}:d=1")
            
            if audio_filters:
                cmd.extend(["-af", ",".join(audio_filters)])
            
            cmd.extend([
                "-c:v", "copy",  # 视频直接复制
                "-c:a", "aac", "-b:a", "128k",
                output_path
            ])
            
            subprocess.run(cmd, check=True, capture_output=True)
    
    def _get_video_duration(self, video_path: str) -> float:
        """获取视频时长"""
        cmd = [
            "ffprobe", "-v", "quiet",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            video_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        try:
            return float(result.stdout.strip())
        except:
            return 3.0  # 默认 3 秒
    
    def _cleanup_temp(self):
        """清理临时文件"""
        import shutil
        try:
            shutil.rmtree(self.temp_dir)
            os.makedirs(self.temp_dir, exist_ok=True)
        except:
            pass
    
    def preview_effect(
        self, 
        video_path: str, 
        effect_type: str, 
        effect_name: str,
        duration: float = 3.0
    ) -> str:
        """
        预览单个效果
        
        Args:
            video_path: 输入视频
            effect_type: 效果类型 (color_styles/visual_effects/speed_effects)
            effect_name: 效果名称
            duration: 预览时长
            
        Returns:
            预览视频路径
        """
        output_path = os.path.join(self.output_dir, f"preview_{effect_type}_{effect_name}.mp4")
        
        filter_str = get_effect_filter(effect_type, effect_name)
        
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", video_path,
            "-t", str(duration)
        ]
        
        if filter_str:
            if effect_type == "speed_effects":
                # 速度效果需要特殊处理
                effect_config = SPEED_EFFECTS.get(effect_name, {})
                if effect_config.get("video_filter"):
                    cmd.extend(["-vf", effect_config["video_filter"]])
                if effect_config.get("audio_filter"):
                    cmd.extend(["-af", effect_config["audio_filter"]])
            else:
                cmd.extend(["-vf", filter_str])
        
        cmd.extend([
            "-c:v", "libx264", "-preset", "fast",
            "-c:a", "aac",
            output_path
        ])
        
        subprocess.run(cmd, check=True, capture_output=True)
        return output_path


# 便捷函数
def quick_edit(video_paths: List[str], plan: Dict[str, Any], output_path: str = None) -> str:
    """快速执行剪辑"""
    editor = FFmpegEditor()
    return editor.execute_plan(video_paths, plan, output_path)


if __name__ == "__main__":
    # 测试
    test_plan = {
        "global_color_style": "cinematic",
        "clips": [
            {"speed_effect": "normal", "visual_effect": "vignette", "transition_to_next": "fade", "transition_duration": 0.5},
            {"speed_effect": "slow", "visual_effect": "none", "transition_to_next": "circleopen", "transition_duration": 0.5},
        ],
        "audio_plan": {"fade_audio": True}
    }
    
    # 需要实际视频文件测试
    print("FFmpegEditor 初始化成功")
