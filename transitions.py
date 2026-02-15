"""
抖音风格转场效果模块
支持缩放、旋转、闪白等炫酷转场
"""
import numpy as np
from moviepy.editor import VideoFileClip, CompositeVideoClip, ColorClip, concatenate_videoclips


def zoom_in_transition(clip, duration=0.5):
    """
    缩放进入转场 - 从小变大（使用亮度模拟）
    
    Args:
        clip: 视频片段
        duration: 转场时长
    """
    def zoom_effect(get_frame, t):
        frame = get_frame(t)
        if t < duration:
            # 从暗到亮，模拟缩放进入效果
            progress = t / duration
            # 亮度从 0.3 到 1.0
            brightness = 0.3 + progress * 0.7
            result = (frame * brightness).astype(np.uint8)
            return result
        return frame
    
    return clip.fl(zoom_effect)


def zoom_out_transition(clip, duration=0.5):
    """
    缩放退出转场 - 从大变小（使用亮度模拟）
    
    Args:
        clip: 视频片段
        duration: 转场时长
    """
    clip_duration = clip.duration
    
    def zoom_effect(get_frame, t):
        frame = get_frame(t)
        time_left = clip_duration - t
        if time_left < duration and time_left > 0:
            # 从亮到暗，模拟缩放退出效果
            progress = (duration - time_left) / duration
            # 亮度从 1.0 到 0.3
            brightness = 1.0 - progress * 0.7
            result = (frame * brightness).astype(np.uint8)
            return result
        return frame
    
    return clip.fl(zoom_effect)


def flash_white_in(clip, duration=0.5):
    """
    闪白进入 - 从白色渐变到正常画面（增强版）
    
    Args:
        clip: 视频片段
        duration: 转场时长
    """
    def flash_effect(get_frame, t):
        frame = get_frame(t)
        if t < duration:
            # 非线性渐变，开头更白
            progress = t / duration
            # 使用平方函数让白色消退更快
            white_amount = (1 - progress) ** 2
            white = np.ones_like(frame) * 255
            result = (frame * (1 - white_amount) + white * white_amount).astype(np.uint8)
            return result
        return frame
    
    return clip.fl(flash_effect)


def flash_white_out(clip, duration=0.5):
    """
    闪白退出 - 从正常画面渐变到白色（增强版）
    
    Args:
        clip: 视频片段
        duration: 转场时长
    """
    clip_duration = clip.duration
    
    def flash_effect(get_frame, t):
        frame = get_frame(t)
        time_left = clip_duration - t
        if time_left < duration and time_left > 0:
            # 非线性渐变，结尾更白
            progress = (duration - time_left) / duration
            # 使用平方函数让白色出现更快
            white_amount = progress ** 0.5
            white = np.ones_like(frame) * 255
            result = (frame * (1 - white_amount) + white * white_amount).astype(np.uint8)
            return result
        return frame
    
    return clip.fl(flash_effect)


def spin_in_transition(clip, duration=0.5, rotations=0.5):
    """
    旋转进入转场
    
    Args:
        clip: 视频片段
        duration: 转场时长
        rotations: 旋转圈数
    """
    from moviepy.video.fx.all import rotate
    
    def make_frame(t):
        if t < duration:
            # 计算旋转角度（从 rotations*360 度到 0 度）
            progress = t / duration
            angle = (1 - progress) * rotations * 360
            
            # 旋转并缩放
            scale = 0.5 + progress * 0.5
            
            rotated = rotate(clip, angle, expand=False)
            frame = rotated.get_frame(t)
            
            return frame
        return clip.get_frame(t)
    
    return clip.fl(lambda gf, t: make_frame(t) if t < duration else gf(t))


def glitch_transition(clip, duration=0.6, intensity=30):
    """
    故障风格转场（抖音热门）- 增强版
    
    Args:
        clip: 视频片段
        duration: 转场时长
        intensity: 故障强度
    """
    def glitch_effect(get_frame, t):
        frame = get_frame(t)
        if t < duration:
            h, w = frame.shape[:2]
            result = frame.copy()
            
            # 计算效果强度（开头最强，逐渐减弱）
            progress = t / duration
            current_intensity = int(intensity * (1 - progress))
            
            # 随机位移多行（更明显的错位效果）
            for _ in range(current_intensity):
                row_start = np.random.randint(0, h - 10)
                row_end = min(row_start + np.random.randint(5, 20), h)
                shift = np.random.randint(-50, 50)  # 更大的偏移
                result[row_start:row_end] = np.roll(result[row_start:row_end], shift, axis=1)
            
            # RGB 分离效果（更明显）
            shift_r = np.random.randint(-15, 15)
            shift_b = np.random.randint(-15, 15)
            result[:, :, 0] = np.roll(result[:, :, 0], shift_r, axis=1)  # R
            result[:, :, 2] = np.roll(result[:, :, 2], shift_b, axis=1)  # B
            
            # 随机闪烁（亮度变化）
            if np.random.random() > 0.7:
                brightness = np.random.uniform(0.5, 1.5)
                result = np.clip(result * brightness, 0, 255).astype(np.uint8)
            
            return result
        return frame
    
    return clip.fl(glitch_effect)


def shake_transition(clip, duration=0.3, intensity=10):
    """
    抖动转场
    
    Args:
        clip: 视频片段
        duration: 转场时长
        intensity: 抖动强度（像素）
    """
    def shake_effect(get_frame, t):
        frame = get_frame(t)
        if t < duration:
            h, w = frame.shape[:2]
            
            # 随机偏移
            dx = np.random.randint(-intensity, intensity)
            dy = np.random.randint(-intensity, intensity)
            
            # 创建偏移后的图像
            result = np.zeros_like(frame)
            
            # 计算有效区域
            src_x1 = max(0, -dx)
            src_y1 = max(0, -dy)
            src_x2 = min(w, w - dx)
            src_y2 = min(h, h - dy)
            
            dst_x1 = max(0, dx)
            dst_y1 = max(0, dy)
            dst_x2 = min(w, w + dx)
            dst_y2 = min(h, h + dy)
            
            result[dst_y1:dst_y2, dst_x1:dst_x2] = frame[src_y1:src_y2, src_x1:src_x2]
            
            return result
        return frame
    
    return clip.fl(shake_effect)


# 转场效果映射
TRANSITION_EFFECTS = {
    # 基础转场
    'fade': lambda clip, d: clip.fadein(d),
    'fade_out': lambda clip, d: clip.fadeout(d),
    'crossfade': lambda clip, d: clip.crossfadein(d),
    'crossfade_out': lambda clip, d: clip.crossfadeout(d),
    
    # 抖音风格转场
    'zoom_in': zoom_in_transition,
    'zoom_out': zoom_out_transition,
    'flash_white_in': flash_white_in,
    'flash_white_out': flash_white_out,
    'glitch': glitch_transition,
    'shake': shake_transition,
}


def apply_transition(clip, transition_type, duration=0.5, position='in'):
    """
    应用转场效果
    
    Args:
        clip: 视频片段
        transition_type: 转场类型
        duration: 转场时长
        position: 'in' 进入转场, 'out' 退出转场, 'both' 两端都加
    
    Returns:
        添加转场后的视频片段
    """
    if transition_type not in TRANSITION_EFFECTS and f"{transition_type}_in" not in TRANSITION_EFFECTS:
        # 默认使用 fade
        transition_type = 'fade'
    
    if position == 'in' or position == 'both':
        effect_name = f"{transition_type}_in" if f"{transition_type}_in" in TRANSITION_EFFECTS else transition_type
        if effect_name in TRANSITION_EFFECTS:
            clip = TRANSITION_EFFECTS[effect_name](clip, duration)
    
    if position == 'out' or position == 'both':
        effect_name = f"{transition_type}_out" if f"{transition_type}_out" in TRANSITION_EFFECTS else f"{transition_type}_out"
        if effect_name in TRANSITION_EFFECTS:
            clip = TRANSITION_EFFECTS[effect_name](clip, duration)
        elif transition_type == 'fade':
            clip = clip.fadeout(duration)
    
    return clip


def create_transition_clip(clip1, clip2, transition_type='flash_white', duration=0.5):
    """
    在两个片段之间创建转场
    
    Args:
        clip1: 第一个视频片段
        clip2: 第二个视频片段
        transition_type: 转场类型
        duration: 转场时长
    
    Returns:
        带转场的合并视频
    """
    # 给第一个片段添加退出转场
    if transition_type == 'flash_white':
        clip1 = flash_white_out(clip1, duration)
        clip2 = flash_white_in(clip2, duration)
    elif transition_type == 'zoom':
        clip1 = zoom_out_transition(clip1, duration)
        clip2 = zoom_in_transition(clip2, duration)
    elif transition_type == 'glitch':
        clip1 = glitch_transition(clip1, duration)
    elif transition_type == 'shake':
        clip1 = shake_transition(clip1, duration)
    else:
        # 默认 fade
        clip1 = clip1.fadeout(duration)
        clip2 = clip2.fadein(duration)
    
    return concatenate_videoclips([clip1, clip2], method='compose')


# 可用转场列表
AVAILABLE_TRANSITIONS = [
    'fade',        # 淡入淡出（经典）
    'crossfade',   # 交叉溶解
    'zoom',        # 缩放转场（抖音热门）
    'flash_white', # 闪白转场（抖音热门）
    'glitch',      # 故障风格（抖音热门）
    'shake',       # 抖动转场
]


if __name__ == "__main__":
    print("🎬 可用转场效果:")
    for t in AVAILABLE_TRANSITIONS:
        print(f"   - {t}")
