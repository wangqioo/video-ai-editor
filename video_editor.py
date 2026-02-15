"""
视频剪辑模块 - 使用 MoviePy 自动剪辑视频
"""
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
from moviepy.editor import VideoFileClip, CompositeVideoClip, AudioFileClip, concatenate_videoclips, vfx
from moviepy.audio.fx import volumex, audio_fadein, audio_fadeout
from config import Config
import random

# 导入抖音风格转场效果
from transitions import (
    flash_white_in, flash_white_out,
    zoom_in_transition, zoom_out_transition,
    glitch_transition, shake_transition,
    AVAILABLE_TRANSITIONS
)


class VideoEditor:
    """视频剪辑器"""

    def __init__(self):
        self.output_dir = Config.OUTPUT_DIR
        self.temp_dir = Config.TEMP_DIR
        self.output_duration = Config.OUTPUT_DURATION
        self.transition_types = Config.TRANSITION_TYPES

    def _print_plan(self, plan: Dict[str, Any]):
        """打印剪辑计划"""
        print("\n" + "=" * 50)
        print("📋 剪辑计划")
        print("=" * 50)
        print(f"🎬 视频数量: {plan['total_videos']}")
        print(f"✂️  转场类型: {plan['transition_type']}")
        print(f"⏱️  每个视频时长: {plan['target_duration_per_video']:.1f}s")
        print(f"📊 情绪分布: {plan['mood_distribution']}")
        print(f"🎨 特效: {', '.join(plan['effects']) if plan['effects'] else '无'}")
        print(f"📋 视频顺序: {' → '.join(plan['order'])}")
        print("=" * 50)

    def edit(self, video_analyses: List[Dict[str, Any]], music_path: Optional[Path] = None) -> Path:
        """
        根据分析结果剪辑视频

        Args:
            video_analyses: 视频分析结果列表
            music_path: 背景音乐路径（可选）

        Returns:
            输出视频路径
        """
        print("\n🎬 开始剪辑视频...")

        # 1. 策略规划
        plan = self._plan_edit(video_analyses)
        self._print_plan(plan)

        # 2. 准备视频片段
        clips = self._prepare_clips(video_analyses, plan)

        # 3. 添加转场效果
        final_video = self._add_transitions(clips, plan['transition_type'])

        # 4. 添加特效
        final_video = self._add_effects(final_video, plan)

        # 5. 添加背景音乐
        if music_path and music_path.exists():
            final_video = self._add_music(final_video, music_path)
        else:
            print("⚠️ 未添加背景音乐")

        # 6. 导出视频
        output_path = self._export_video(final_video)

        # 清理临时文件
        self._cleanup_temp(clips)

        return output_path

    def _plan_edit(self, analyses: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        AI 规划剪辑策略

        Args:
            analyses: 视频分析结果

        Returns:
            剪辑计划字典
        """
        # 按评分排序，优先使用高质量片段
        sorted_analyses = sorted(analyses, key=lambda x: x['score'], reverse=True)

        # 计算每个视频应该保留的时长
        total_duration = sum(a['duration'] for a in sorted_analyses)
        if total_duration == 0:
            target_duration_per_video = self.output_duration / len(sorted_analyses)
        else:
            target_duration_per_video = self.output_duration / len(sorted_analyses)

        # 分析情绪分布
        moods = [a['mood'] for a in sorted_analyses]
        mood_counts = {}
        for mood in moods:
            mood_counts[mood] = mood_counts.get(mood, 0) + 1

        # 选择转场类型
        transition_type = self._select_transition_type(moods)

        # 确定视频顺序
        # 策略：高评分 + 情绪交替
        ordered_analyses = self._order_videos(sorted_analyses)

        plan = {
            'transition_type': transition_type,
            'target_duration_per_video': target_duration_per_video,
            'total_videos': len(ordered_analyses),
            'mood_distribution': mood_counts,
            'order': [a['name'] for a in ordered_analyses],
            'effects': self._select_effects(moods)
        }

        return plan

    def _select_transition_type(self, moods: List[str]) -> str:
        """根据情绪选择转场类型 - 抖音风格"""
        # 抖音风格转场映射
        mood_transitions = {
            'exciting': ['flash_white', 'glitch', 'shake'],  # 激情用闪白/故障
            'happy': ['flash_white', 'zoom'],                 # 快乐用闪白/缩放
            'sad': ['fade', 'crossfade'],                     # 悲伤用淡入淡出
            'calm': ['fade', 'crossfade'],                    # 平静用淡入淡出
            'nostalgic': ['fade', 'zoom'],                    # 怀旧用淡入/缩放
            'relaxed': ['crossfade', 'fade'],                 # 放松用交叉溶解
            'neutral': ['fade', 'zoom']                       # 中性用淡入/缩放
        }

        # 统计主要情绪
        if not moods:
            return 'fade'
        
        primary_mood = max(set(moods), key=moods.count)
        
        # 从该情绪对应的转场中随机选择
        transitions = mood_transitions.get(primary_mood, ['fade'])
        selected = random.choice(transitions)
        
        return selected

    def _order_videos(self, analyses: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        规划视频顺序

        策略：
        1. 高评分优先
        2. 情绪交替（避免单调）
        """
        # 按评分分组
        by_score = sorted(analyses, key=lambda x: x['score'], reverse=True)

        # 简单策略：按评分排序，AI 已经给了评分
        # 更复杂的策略可以添加情绪交替逻辑
        return by_score

    def _select_effects(self, moods: List[str]) -> List[str]:
        """选择视频特效 - 适合抖音的炫酷特效"""
        effects = []

        # 抖音风格特效组合
        mood_effects = {
            'exciting': [
                'speed_up',           # 加速
                'vibrant',            # 鲜艳
                'brightness(1.1)',     # 高亮
                'contrast(1.15)'       # 高对比
            ],
            'happy': [
                'vibrant',            # 鲜艳
                'brightness(1.08)',   # 提亮
                'speed(1.05)'         # 轻微加速
            ],
            'sad': [
                'vintage',            # 复古
                'brightness(0.9)',    # 稍暗
                'slow_motion'         # 慢动作
            ],
            'calm': [
                'cold',               # 冷色调
                'brightness(0.95)'    # 稍暗
            ],
            'nostalgic': [
                'sepia(0.4)',         # 复古棕
                'vintage',            # 复古滤镜
                'slow_motion'         # 慢动作
            ],
            'relaxed': [
                'warm',               # 暖色调
                'brightness(1.02)'    # 轻微提亮
            ],
            'neutral': [
                'vibrant',            # 鲜艳（让中性视频更生动）
                'contrast(1.05)'     # 轻微对比
            ]
        }

        # 随机特效池（抖音常见效果）
        random_effects = [
            'blur(1.5)',            # 轻微模糊
            'sharpen',              # 锐化
            'brightness(1.05)',     # 提亮
            'contrast(1.1)',        # 对比度
            'vibrant',              # 鲜艳
            'vintage',              # 复古
            'warm',                 # 暖色
            'cold',                 # 冷色
            'black_white',          # 黑白
            'speed_up',             # 加速
            'slow_motion'           # 慢动作
        ]

        # 取主要情绪的特效
        if moods:
            primary_mood = max(set(moods), key=moods.count)
            base_effects = mood_effects.get(primary_mood, [])

            # 基础特效
            effects = base_effects[:2]  # 选择前2个基础特效

            # 随机添加1-2个额外特效，让视频更花哨
            import random
            extra_count = random.randint(1, 2)
            extra_effects = random.sample(
                [e for e in random_effects if e not in effects],
                min(extra_count, len(random_effects) - len(effects))
            )
            effects.extend(extra_effects)

        return effects

    def _prepare_clips(self, analyses: List[Dict[str, Any]], plan: Dict[str, Any]) -> List[VideoFileClip]:
        """
        准备视频片段

        Args:
            analyses: 视频分析结果
            plan: 剪辑计划

        Returns:
            视频片段列表
        """
        clips = []
        target_duration = plan['target_duration_per_video']

        for i, analysis in enumerate(plan['order']):
            video_data = next(a for a in analyses if a['name'] == analysis)
            video_path = video_data['path']

            print(f"  处理: {video_data['name']}")

            try:
                # 加载视频
                clip = VideoFileClip(str(video_path))

                # 截取片段
                best_segment = video_data.get('best_segment')
                if best_segment:
                    try:
                        start, end = map(float, best_segment.split('-'))
                        duration = end - start

                        # 限制最大时长
                        if duration > target_duration:
                            end = start + target_duration

                        clip = clip.subclip(start, min(end, clip.duration))
                        print(f"    使用最佳片段: {start:.1f}s-{end:.1f}s")
                    except:
                        # 如果解析失败，从头截取
                        clip = clip.subclip(0, min(target_duration, clip.duration))
                else:
                    # 从头截取
                    clip = clip.subclip(0, min(target_duration, clip.duration))

                # 调整尺寸（统一分辨率）
                # 这里简化处理，使用原始尺寸
                # 实际使用时可能需要 resize

                clips.append(clip)

            except Exception as e:
                print(f"    ⚠️ 处理失败: {e}")

        print(f"\n✅ 准备了 {len(clips)} 个片段")
        return clips

    def _add_transitions(self, clips: List[VideoFileClip], transition_type: str) -> VideoFileClip:
        """
        添加转场效果 - 支持抖音风格转场

        Args:
            clips: 视频片段列表
            transition_type: 转场类型

        Returns:
            合并后的视频
        """
        if len(clips) <= 1:
            return clips[0] if clips else None

        transition_duration = 0.6  # 转场时长（增加到0.6秒让效果更明显）

        # 抖音风格转场
        if transition_type == 'flash_white':
            # 闪白转场（抖音热门）
            for i, clip in enumerate(clips):
                if i == 0:
                    clips[i] = flash_white_in(clip, transition_duration)
                elif i == len(clips) - 1:
                    clips[i] = flash_white_out(clip, transition_duration)
                else:
                    clips[i] = flash_white_in(flash_white_out(clip, transition_duration), transition_duration)
            print(f"✅ 添加了 闪白转场（抖音风格）")

        elif transition_type == 'zoom':
            # 缩放转场（抖音热门）
            for i, clip in enumerate(clips):
                if i == 0:
                    clips[i] = zoom_in_transition(clip, transition_duration)
                elif i == len(clips) - 1:
                    clips[i] = zoom_out_transition(clip, transition_duration)
                else:
                    clips[i] = zoom_in_transition(zoom_out_transition(clip, transition_duration), transition_duration)
            print(f"✅ 添加了 缩放转场（抖音风格）")

        elif transition_type == 'glitch':
            # 故障风格转场（抖音热门）
            for i, clip in enumerate(clips):
                if i > 0:  # 每个片段开头加故障效果
                    clips[i] = glitch_transition(clip, transition_duration)
            print(f"✅ 添加了 故障转场（抖音风格）")

        elif transition_type == 'shake':
            # 抖动转场
            for i, clip in enumerate(clips):
                if i > 0:
                    clips[i] = shake_transition(clip, transition_duration)
            print(f"✅ 添加了 抖动转场（抖音风格）")

        elif transition_type == 'crossfade':
            # 交叉溶解
            for i, clip in enumerate(clips):
                if i == 0:
                    clips[i] = clip.crossfadein(transition_duration)
                elif i == len(clips) - 1:
                    clips[i] = clip.crossfadeout(transition_duration)
                else:
                    clips[i] = clip.crossfadein(transition_duration).crossfadeout(transition_duration)
            print(f"✅ 添加了 交叉溶解转场")

        else:
            # 默认淡入淡出
            for i, clip in enumerate(clips):
                if i == 0:
                    clips[i] = clip.fadein(transition_duration)
                elif i == len(clips) - 1:
                    clips[i] = clip.fadeout(transition_duration)
                else:
                    clips[i] = clip.fadein(transition_duration).fadeout(transition_duration)
            print(f"✅ 添加了 淡入淡出转场")

        # 合并片段
        final = concatenate_videoclips(clips, method='compose')

        return final

    def _add_effects(self, video: VideoFileClip, plan: Dict[str, Any]) -> VideoFileClip:
        """
        添加视频特效

        Args:
            video: 视频对象
            plan: 剪辑计划

        Returns:
            添加特效后的视频
        """
        effects = plan.get('effects', [])

        for effect in effects:
            if effect.startswith('speed('):
                # 速度调整
                speed = float(effect.split('(')[1].rstrip(')'))
                video = video.fx(vfx.speedx, speed)
                print(f"✅ 添加速度特效: {speed}x")

            elif effect.startswith('brightness('):
                # 亮度调整
                brightness = float(effect.split('(')[1].rstrip(')'))
                video = video.fx(vfx.colorx, brightness)
                print(f"✅ 添加亮度特效: {brightness}")

            elif effect.startswith('contrast('):
                # 对比度调整
                contrast = float(effect.split('(')[1].rstrip(')'))
                video = video.fx(vfx.colorx, contrast)
                print(f"✅ 添加对比度特效: {contrast}")

            elif effect.startswith('colorx('):
                # 色彩调整
                colorx = float(effect.split('(')[1].rstrip(')'))
                video = video.fx(vfx.colorx, colorx)
                print(f"✅ 添加色彩特效: {colorx}")

            elif effect.startswith('sepia('):
                # 复古效果
                video = video.fx(vfx.blackwhite)
                print(f"✅ 添加复古特效")

            elif effect == 'blur':
                # 模糊效果 - 跳过（CompositeVideoClip 不支持）
                print(f"⚠️ 跳过模糊特效")

            elif effect.startswith('blur('):
                # 可调节模糊 - 跳过（CompositeVideoClip 不支持）
                print(f"⚠️ 跳过模糊特效")

            elif effect == 'sharpen':
                # 锐化效果 - MoviePy 1.0.3 不支持，跳过
                print(f"⚠️ 跳过锐化特效（MoviePy 版本不支持）")

            elif effect == 'mirror_x':
                # 水平镜像
                video = video.fx(vfx.mirror_x)
                print(f"✅ 添加水平镜像特效")

            elif effect == 'mirror_y':
                # 垂直镜像
                video = video.fx(vfx.mirror_y)
                print(f"✅ 添加垂直镜像特效")

            elif effect.startswith('rotate('):
                # 旋转效果
                angle = float(effect.split('(')[1].rstrip(')'))
                from moviepy.video.fx.all import rotate
                video = video.fx(rotate, angle)
                print(f"✅ 添加旋转特效: {angle}°")

            elif effect == 'time_mirror':
                # 倒放效果
                video = video.fx(vfx.time_mirror)
                print(f"✅ 添加倒放特效")

            elif effect.startswith('crop('):
                # 裁剪效果
                params = effect.split('(')[1].rstrip(')').split(',')
                from moviepy.video.fx.all import crop
                video = video.fx(crop, *[float(p) for p in params])
                print(f"✅ 添加裁剪特效")

            elif effect == 'vintage':
                # 复古滤镜
                video = video.fx(vfx.colorx, 0.8)
                print(f"✅ 添加复古滤镜")

            elif effect == 'vibrant':
                # 鲜艳滤镜
                video = video.fx(vfx.colorx, 1.2)
                print(f"✅ 添加鲜艳滤镜")

            elif effect == 'cold':
                # 冷色调滤镜
                video = video.fx(vfx.colorx, 0.9)
                print(f"✅ 添加冷色调滤镜")

            elif effect == 'warm':
                # 暖色调滤镜
                video = video.fx(vfx.colorx, 1.1)
                print(f"✅ 添加暖色调滤镜")

            elif effect == 'black_white':
                # 黑白效果
                video = video.fx(vfx.blackwhite)
                print(f"✅ 添加黑白特效")

            elif effect == 'speed_up':
                # 加速效果
                video = video.fx(vfx.speedx, 1.3)
                print(f"✅ 添加加速特效")

            elif effect == 'slow_motion':
                # 慢动作效果
                video = video.fx(vfx.speedx, 0.7)
                print(f"✅ 添加慢动作特效")

        return video

    def _add_music(self, video: VideoFileClip, music_path: Path) -> VideoFileClip:
        """
        添加背景音乐

        Args:
            video: 视频对象
            music_path: 音乐文件路径

        Returns:
            添加音乐后的视频
        """
        print(f"🎵 添加背景音乐: {music_path.name}")

        try:
            # 加载音乐
            music = AudioFileClip(str(music_path))

            # 裁剪或循环音乐以匹配视频长度
            if music.duration < video.duration:
                # 循环音乐
                music = music.loop(duration=video.duration)
            elif music.duration > video.duration:
                # 裁剪音乐
                music = music.subclip(0, video.duration)

            # 调整音量
            music = music.fx(volumex, Config.MUSIC_VOLUME)

            # 淡入淡出
            music = music.fx(audio_fadein, Config.MUSIC_FADE_IN)
            music = music.fx(audio_fadeout, Config.MUSIC_FADE_OUT)

            # 混合音频（保留原音频或仅用背景音乐）
            if video.audio:
                # 混合原音频和背景音乐
                final_audio = CompositeAudioClip([video.audio, music])
            else:
                final_audio = music

            # 设置音频
            video = video.set_audio(final_audio)

            print(f"✅ 背景音乐已添加（音量: {Config.MUSIC_VOLUME}）")

        except Exception as e:
            print(f"⚠️ 添加背景音乐失败: {e}")

        return video

    def _export_video(self, video: VideoFileClip) -> Path:
        """
        导出视频

        Args:
            video: 视频对象

        Returns:
            输出文件路径
        """
        # 生成输出文件名
        timestamp = self._get_timestamp()
        output_filename = f"vlog_mix_{timestamp}.mp4"
        output_path = self.output_dir / output_filename

        print(f"\n📤 导出视频: {output_filename}")
        print(f"   预计大小: {self._estimate_filesize(video):.1f} MB")

        # 导出参数
        export_params = {
            'codec': 'libx264',
            'audio_codec': 'aac',
            'bitrate': '8000k',
            'preset': 'medium',
            'threads': 4
        }

        try:
            video.write_videofile(
                str(output_path),
                **export_params,
                verbose=False,
                logger=None
            )

            print(f"✅ 视频导出成功！")
            print(f"   路径: {output_path}")

            # 显示文件大小
            if output_path.exists():
                size_mb = output_path.stat().st_size / 1024 / 1024
                print(f"   大小: {size_mb:.1f} MB")

        except Exception as e:
            print(f"❌ 导出失败: {e}")
            raise

        return output_path

    def _get_timestamp(self) -> str:
        """获取时间戳"""
        from datetime import datetime
        return datetime.now().strftime("%Y%m%d_%H%M%S")

    def _estimate_filesize(self, video: VideoFileClip) -> float:
        """估算文件大小（MB）"""
        # 简单估算：8000kbps * duration / 8 / 1024 / 1024
        bitrate = 8000  # kbps
        return bitrate * video.duration / 8 / 1024

    def _cleanup_temp(self, clips: List[VideoFileClip]):
        """清理临时资源"""
        print("\n🧹 清理临时资源...")
        for clip in clips:
            try:
                clip.close()
            except:
                pass
        print("✅ 清理完成")


if __name__ == "__main__":
    # 测试
    editor = VideoEditor()
    print("✅ 视频剪辑器初始化成功")
    print(f"输出目录: {editor.output_dir}")
    print(f"支持转场: {', '.join(editor.transition_types)}")
