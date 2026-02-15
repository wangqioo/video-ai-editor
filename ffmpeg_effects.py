"""
FFmpeg 效果库 - 所有可用的视频效果定义
"""

# 转场效果（xfade 支持的）
TRANSITIONS = {
    "fade": {
        "name": "淡入淡出",
        "mood": ["calm", "sad", "nostalgic", "romantic"],
        "scene": ["portrait", "landscape", "slow"],
        "description": "经典柔和过渡，适合抒情内容"
    },
    "fadeblack": {
        "name": "黑场过渡",
        "mood": ["dramatic", "sad", "mysterious"],
        "scene": ["night", "dark", "ending"],
        "description": "通过黑屏过渡，适合分段或结尾"
    },
    "fadewhite": {
        "name": "白场过渡",
        "mood": ["happy", "dreamy", "romantic"],
        "scene": ["bright", "wedding", "memory"],
        "description": "通过白屏过渡，梦幻回忆感"
    },
    "wipeleft": {
        "name": "左擦除",
        "mood": ["neutral", "energetic"],
        "scene": ["travel", "vlog", "presentation"],
        "description": "从右向左擦除，有推进感"
    },
    "wiperight": {
        "name": "右擦除",
        "mood": ["neutral", "energetic"],
        "scene": ["travel", "vlog", "presentation"],
        "description": "从左向右擦除，有推进感"
    },
    "slideright": {
        "name": "右滑入",
        "mood": ["energetic", "happy", "exciting"],
        "scene": ["action", "sport", "fast"],
        "description": "快速滑动，节奏感强"
    },
    "slideleft": {
        "name": "左滑入",
        "mood": ["energetic", "happy", "exciting"],
        "scene": ["action", "sport", "fast"],
        "description": "快速滑动，节奏感强"
    },
    "circleopen": {
        "name": "圆形展开",
        "mood": ["happy", "exciting", "playful"],
        "scene": ["reveal", "surprise", "focus"],
        "description": "从中心圆形展开，聚焦效果"
    },
    "circleclose": {
        "name": "圆形收缩",
        "mood": ["dramatic", "suspense", "focus"],
        "scene": ["ending", "focus", "highlight"],
        "description": "收缩到中心，强调效果"
    },
    "radial": {
        "name": "径向擦除",
        "mood": ["energetic", "dynamic"],
        "scene": ["action", "sport", "dance"],
        "description": "旋转擦除，动感十足"
    },
    "smoothleft": {
        "name": "平滑左移",
        "mood": ["calm", "professional"],
        "scene": ["corporate", "interview", "steady"],
        "description": "平滑专业过渡"
    },
    "smoothright": {
        "name": "平滑右移",
        "mood": ["calm", "professional"],
        "scene": ["corporate", "interview", "steady"],
        "description": "平滑专业过渡"
    },
    "dissolve": {
        "name": "溶解",
        "mood": ["dreamy", "nostalgic", "romantic"],
        "scene": ["memory", "flashback", "soft"],
        "description": "像素溶解效果，梦幻感"
    },
    "pixelize": {
        "name": "像素化",
        "mood": ["playful", "retro", "tech"],
        "scene": ["gaming", "tech", "creative"],
        "description": "像素风格过渡"
    },
    "diagtl": {
        "name": "对角线(左上)",
        "mood": ["dynamic", "creative"],
        "scene": ["creative", "artistic"],
        "description": "斜向过渡"
    },
    "diagtr": {
        "name": "对角线(右上)",
        "mood": ["dynamic", "creative"],
        "scene": ["creative", "artistic"],
        "description": "斜向过渡"
    },
    "hlslice": {
        "name": "水平切片",
        "mood": ["energetic", "glitch", "tech"],
        "scene": ["music", "tech", "action"],
        "description": "故障风切片效果"
    },
    "vlslice": {
        "name": "垂直切片",
        "mood": ["energetic", "glitch", "tech"],
        "scene": ["music", "tech", "action"],
        "description": "故障风切片效果"
    },
    "zoomin": {
        "name": "放大进入",
        "mood": ["exciting", "dramatic", "focus"],
        "scene": ["highlight", "action", "reveal"],
        "description": "放大聚焦效果"
    }
}

# 色彩风格
COLOR_STYLES = {
    "normal": {
        "name": "原色",
        "filter": "",
        "mood": ["neutral"],
        "description": "保持原始色彩"
    },
    "warm": {
        "name": "暖色调",
        "filter": "colorbalance=rs=0.1:gs=0:bs=-0.1:rm=0.1:gm=0:bm=-0.1",
        "mood": ["happy", "romantic", "nostalgic", "cozy"],
        "description": "温暖舒适感"
    },
    "cool": {
        "name": "冷色调",
        "filter": "colorbalance=rs=-0.1:gs=0:bs=0.1:rm=-0.1:gm=0:bm=0.1",
        "mood": ["calm", "sad", "professional", "tech"],
        "description": "冷静专业感"
    },
    "vintage": {
        "name": "复古",
        "filter": "curves=vintage",
        "mood": ["nostalgic", "romantic", "artistic"],
        "description": "复古胶片感"
    },
    "cinematic": {
        "name": "电影感",
        "filter": "eq=contrast=1.1:brightness=0.05:saturation=0.9,colorbalance=rs=0.05:bs=-0.05",
        "mood": ["dramatic", "professional", "cinematic"],
        "description": "电影级色彩"
    },
    "vibrant": {
        "name": "鲜艳",
        "filter": "eq=saturation=1.4:contrast=1.1",
        "mood": ["happy", "exciting", "energetic", "playful"],
        "description": "色彩鲜明活泼"
    },
    "moody": {
        "name": "情绪感",
        "filter": "eq=saturation=0.8:contrast=1.2:brightness=-0.05",
        "mood": ["sad", "dramatic", "mysterious"],
        "description": "低饱和高对比"
    },
    "blackwhite": {
        "name": "黑白",
        "filter": "eq=saturation=0",
        "mood": ["dramatic", "nostalgic", "artistic", "sad"],
        "description": "经典黑白"
    },
    "sepia": {
        "name": "怀旧棕",
        "filter": "colorchannelmixer=.393:.769:.189:0:.349:.686:.168:0:.272:.534:.131",
        "mood": ["nostalgic", "vintage", "old"],
        "description": "老照片效果"
    },
    "highcontrast": {
        "name": "高对比",
        "filter": "eq=contrast=1.5:brightness=0.05",
        "mood": ["dramatic", "energetic", "bold"],
        "description": "强烈视觉冲击"
    }
}

# 视觉特效
VISUAL_EFFECTS = {
    "none": {
        "name": "无特效",
        "filter": "",
        "mood": ["neutral", "professional"],
        "description": "保持原始画面"
    },
    "vignette": {
        "name": "暗角",
        "filter": "vignette=PI/4",
        "mood": ["cinematic", "dramatic", "focus"],
        "description": "边缘变暗，聚焦中心"
    },
    "blur_edges": {
        "name": "边缘模糊",
        "filter": "split[main][blur];[blur]boxblur=10[blurred];[main][blurred]overlay",
        "mood": ["dreamy", "romantic", "soft"],
        "description": "柔焦效果"
    },
    "sharpen": {
        "name": "锐化",
        "filter": "unsharp=5:5:1.0:5:5:0.0",
        "mood": ["professional", "clear", "detailed"],
        "description": "增强细节"
    },
    "glow": {
        "name": "发光",
        "filter": "split[a][b];[b]boxblur=5[blurred];[a][blurred]blend=all_mode=screen",
        "mood": ["dreamy", "romantic", "magical"],
        "description": "柔和发光效果"
    },
    "film_grain": {
        "name": "胶片颗粒",
        "filter": "noise=alls=15:allf=t",
        "mood": ["vintage", "cinematic", "nostalgic"],
        "description": "模拟胶片质感"
    },
    "old_film": {
        "name": "老电影",
        "filter": "noise=alls=30:allf=t,eq=brightness=sin(n/3)*0.05:saturation=0.7",
        "mood": ["vintage", "nostalgic", "old"],
        "description": "老旧电影效果"
    },
    "rgb_shift": {
        "name": "RGB分离",
        "filter": "rgbashift=rh=-5:bh=5",
        "mood": ["glitch", "tech", "energetic", "creative"],
        "description": "故障风格"
    },
    "edge_glow": {
        "name": "边缘发光",
        "filter": "edgedetect=mode=colormix:high=0",
        "mood": ["artistic", "creative", "tech"],
        "description": "艺术边缘效果"
    },
    "emboss": {
        "name": "浮雕",
        "filter": "convolution='0 -1 0 -1 4 -1 0 -1 0'",
        "mood": ["artistic", "creative"],
        "description": "浮雕质感"
    }
}

# 速度效果
SPEED_EFFECTS = {
    "normal": {
        "name": "正常速度",
        "video_filter": "",
        "audio_filter": "",
        "mood": ["neutral"],
        "description": "保持原始速度"
    },
    "slow_smooth": {
        "name": "平滑慢动作",
        "video_filter": "minterpolate=fps=60:mi_mode=mci,setpts=2*PTS",
        "audio_filter": "atempo=0.5",
        "mood": ["dramatic", "romantic", "emotional", "highlight"],
        "description": "AI补帧慢动作，适合精彩瞬间"
    },
    "slow": {
        "name": "慢动作",
        "video_filter": "setpts=2*PTS",
        "audio_filter": "atempo=0.5",
        "mood": ["dramatic", "romantic", "emotional"],
        "description": "2倍慢放"
    },
    "fast": {
        "name": "快进",
        "video_filter": "setpts=0.5*PTS",
        "audio_filter": "atempo=2",
        "mood": ["energetic", "exciting", "montage"],
        "description": "2倍快进"
    },
    "timelapse": {
        "name": "延时",
        "video_filter": "setpts=0.1*PTS",
        "audio_filter": "",
        "mood": ["scenic", "travel", "process"],
        "description": "10倍快进，适合风景/过程"
    },
    "reverse": {
        "name": "倒放",
        "video_filter": "reverse",
        "audio_filter": "areverse",
        "mood": ["creative", "playful", "magical"],
        "description": "时间倒流效果"
    },
    "speed_ramp": {
        "name": "变速",
        "video_filter": "setpts='if(lt(T,1),PTS,if(lt(T,2),PTS*2,PTS))'",
        "audio_filter": "",
        "mood": ["dramatic", "highlight", "action"],
        "description": "动态变速，强调高潮"
    }
}

# 画面构图
FRAMING_EFFECTS = {
    "original": {
        "name": "原始比例",
        "filter": "",
        "description": "保持原始画面"
    },
    "cinematic_bars": {
        "name": "电影黑边",
        "filter": "pad=iw:iw*9/16:(ow-iw)/2:(oh-ih)/2:black",
        "mood": ["cinematic", "dramatic"],
        "description": "添加电影感黑边"
    },
    "vertical_blur_bg": {
        "name": "竖屏模糊背景",
        "filter": "split[original][blur];[blur]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20[bg];[original]scale=-1:1920:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2",
        "mood": ["social", "mobile"],
        "description": "横屏转竖屏，模糊背景填充"
    },
    "pip_corner": {
        "name": "画中画",
        "filter": "",  # 需要两个输入
        "mood": ["tutorial", "reaction", "gaming"],
        "description": "小窗口叠加"
    }
}

# 音频效果
AUDIO_EFFECTS = {
    "normal": {
        "name": "原始音频",
        "filter": "",
        "description": "保持原始音频"
    },
    "fade_in_out": {
        "name": "淡入淡出",
        "filter": "afade=t=in:st=0:d=0.5,afade=t=out:st={duration}:d=0.5",
        "description": "平滑音频过渡"
    },
    "boost_bass": {
        "name": "增强低音",
        "filter": "equalizer=f=100:t=h:width=200:g=5",
        "mood": ["energetic", "exciting", "dance"],
        "description": "增强低频，更有力量感"
    },
    "clarity": {
        "name": "人声清晰",
        "filter": "highpass=f=200,lowpass=f=3000,equalizer=f=2000:t=h:width=500:g=3",
        "mood": ["speech", "interview", "tutorial"],
        "description": "优化人声清晰度"
    },
    "ambient": {
        "name": "环境音",
        "filter": "lowpass=f=1000,volume=0.7",
        "mood": ["calm", "relaxed", "background"],
        "description": "柔和背景音效果"
    }
}

def get_all_effects():
    """获取所有效果的摘要，用于 AI 决策"""
    return {
        "transitions": {k: {"name": v["name"], "mood": v["mood"], "description": v["description"]} 
                       for k, v in TRANSITIONS.items()},
        "color_styles": {k: {"name": v["name"], "mood": v["mood"], "description": v["description"]} 
                        for k, v in COLOR_STYLES.items()},
        "visual_effects": {k: {"name": v["name"], "mood": v["mood"], "description": v["description"]} 
                          for k, v in VISUAL_EFFECTS.items()},
        "speed_effects": {k: {"name": v["name"], "mood": v["mood"], "description": v["description"]} 
                         for k, v in SPEED_EFFECTS.items()},
        "audio_effects": {k: {"name": v["name"], "description": v["description"]} 
                         for k, v in AUDIO_EFFECTS.items()}
    }

def get_effect_filter(category: str, effect_name: str) -> str:
    """获取效果对应的 FFmpeg filter"""
    categories = {
        "transitions": TRANSITIONS,
        "color_styles": COLOR_STYLES,
        "visual_effects": VISUAL_EFFECTS,
        "speed_effects": SPEED_EFFECTS,
        "audio_effects": AUDIO_EFFECTS,
        "framing": FRAMING_EFFECTS
    }
    
    if category in categories and effect_name in categories[category]:
        return categories[category][effect_name].get("filter", "")
    return ""
