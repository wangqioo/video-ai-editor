#!/usr/bin/env python3
"""
测试 v2 功能 - 按顺序测试
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from video_analyzer_v2 import VideoAnalyzerV2
from tts_music_generator import TTSMusicGenerator
from ai_client import AIConfig


def test_vision_analysis():
    """测试 1: GLM-4V 视频分析"""
    print("\n" + "=" * 60)
    print("🎬 测试 1: GLM-4V 视频分析")
    print("=" * 60)
    
    analyzer = VideoAnalyzerV2()
    
    # 查找测试视频
    video_files = list(Path("inputs").glob("*.mp4")) + \
                 list(Path("inputs").glob("*.mov")) + \
                 list(Path("inputs").glob("*.MOV"))
    
    if not video_files:
        print("⚠️ 未找到测试视频")
        return False
    
    test_video = video_files[0]
    print(f"使用测试视频: {test_video.name}")
    print(f"注意: 这会提取关键帧并分析，可能需要几分钟...")
    
    # 分析
    result = analyzer.analyze_batch([test_video])
    
    if result:
        r = result[0]
        print(f"\n✅ 分析成功!")
        print(f"  方法: {r['method']}")
        print(f"  时长: {r['duration']:.1f}s")
        print(f"  情绪: {r['mood']}")
        print(f"  评分: {r['score']}/10")
        print(f"  描述: {r['description']}")
        print(f"  最佳片段: {r['best_segment']}")
        print(f"  分析帧数: {r['frames_count']}")
        return True
    else:
        print(f"\n❌ 分析失败")
        return False


def test_tts_music():
    """测试 2: TTS 音乐生成"""
    print("\n" + "=" * 60)
    print("🎵 测试 2: TTS 音乐生成")
    print("=" * 60)
    
    generator = TTSMusicGenerator()
    
    # 测试不同情绪
    moods = ["calm", "happy", "exciting"]
    
    print("将生成 3 段不同情绪的音乐，每段 15 秒...")
    
    for mood in moods:
        print(f"\n🎬 生成 {mood} 音乐...")
        result = generator.generate_music(
            mood=mood,
            duration_seconds=15,
            style="instrumental"
        )
        
        if result:
            print(f"✅ {mood} 音乐: {result}")
        else:
            print(f"❌ {mood} 音乐: 生成失败")
    
    print("\n✅ 音乐生成测试完成!")
    return True


def test_ai_config():
    """测试 AI 配置"""
    print("\n" + "=" * 60)
    print("🔧 测试 0: AI 配置")
    print("=" * 60)
    
    print(f"默认提供商: {AIConfig.DEFAULT_AI_PROVIDER}")
    print(f"视觉模型: {AIConfig.VISION_MODEL}")
    print(f"TTS 模型: {AIConfig.TTS_MODEL}")
    print(f"OCR 模型: {AIConfig.OCR_MODEL}")
    
    return True


def main():
    """主函数"""
    print("""
╔══════════════════════════════════════════════╗
║      视频剪辑 AI 功能测试 v2                    ║
╚══════════════════════════════════════════════╝

    """)
    
    # 测试顺序
    tests = [
        ("测试 0: AI 配置", test_ai_config),
        ("测试 1: GLM-4V 视频分析", test_vision_analysis),
        ("测试 2: TTS 音乐生成", test_tts_music),
    ]
    
    results = {}
    for test_name, test_func in tests:
        print(f"\n准备运行: {test_name}")
        input("按 Enter 开始测试（或输入 'skip' 跳过）...")
        
        choice = input().strip().lower()
        if choice == 'skip':
            print(f"⏭️ 跳过 {test_name}")
            continue
        
        success = test_func()
        results[test_name] = success
    
    # 总结
    print("\n" + "=" * 60)
    print("✅ 测试完成！")
    print("=" * 60)
    
    print("\n📊 测试总结：")
    for test_name, success in results.items():
        status = "✅ 通过" if success else "❌ 失败"
        print(f"  {status} {test_name}")
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    print(f"\n总计: {passed}/{total} 通过")
    
    print("\n💡 下一步：")
    print("1. 根据测试结果调整实现")
    print("2. 集成到现有剪辑流程")
    print("3. 添加更多高级功能")


if __name__ == "__main__":
    main()
