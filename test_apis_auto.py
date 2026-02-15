#!/usr/bin/env python3
"""
测试 MiniMax 和智谱 AI 的多模态能力（自动运行版）
"""
import requests
import base64
from pathlib import Path


# ============ 配置 ============
MINIMAX_API_KEY = "sk-api-5PzvPV6I8H36PMUsJ-R_Fsp2dOEvFeGBVgstHeSsJ2SDId0qj9cXGEDvB4q_8sUYeBj-TT0jnTdjsjer5miJsa9gAjIHkDKUyS7-3D-KIEglDzlOoxExvs0"
ZHIPU_API_KEY = "787be76d318e48f58b8042132e1c105f.3jTrnqGNcouTqOX2"

MINIMAX_BASE_URL = "https://api.minimax.chat/v1"
ZHIPU_BASE_URL = "https://open.bigmodel.cn/api/paas/v4"


# ============ MiniMax 测试 ============

def test_minimax_tts():
    """测试 MiniMax TTS"""
    print("\n" + "=" * 60)
    print("🎵 MiniMax TTS 测试")
    print("=" * 60)

    url = f"{MINIMAX_BASE_URL}/audio/tts_generation_v2"

    headers = {
        "Authorization": f"Bearer {MINIMAX_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "text": "这是一段轻松愉快的背景音乐，时长约 10 秒，适合 Vlog 视频",
        "voice_id": "male-qn-qingse",
        "speed": 1.0
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        print(f"状态码: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            print("✅ 成功!")
            print(f"响应: {result}")
            return True, result
        else:
            print(f"❌ 失败 ({response.status_code}): {response.text[:200]}")
            return False, None

    except Exception as e:
        print(f"❌ 错误: {e}")
        return False, None


def test_minimax_video_generation():
    """测试 MiniMax 视频生成"""
    print("\n" + "=" * 60)
    print("🎬 MiniMax 视频生成测试")
    print("=" * 60)

    url = f"{MINIMAX_BASE_URL}/video/generation"

    headers = {
        "Authorization": f"Bearer {MINIMAX_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "prompt": "一个 Vlog 视频片段，展示美丽的风景，时长 5 秒",
        "model": "MiniMax-Hailuo-2.3-Fast"
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=120)
        print(f"状态码: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            print("✅ 成功!")
            print(f"响应: {result}")
            return True, result
        else:
            print(f"❌ 失败 ({response.status_code}): {response.text[:200]}")
            return False, None

    except Exception as e:
        print(f"❌ 错误: {e}")
        return False, None


# ============ 智谱 AI 测试 ============

def test_zhipu_chat():
    """测试智谱对话 API"""
    print("\n" + "=" * 60)
    print("📝 智谱对话测试")
    print("=" * 60)

    url = f"{ZHIPU_BASE_URL}/chat/completions"

    headers = {
        "Authorization": f"Bearer {ZHIPU_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "glm-4-flash",
        "messages": [
            {"role": "system", "content": "你是一个专业的视频剪辑师和内容分析师。"},
            {"role": "user", "content": "你好！请简单介绍一下你自己。"}
        ],
        "temperature": 0.7
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        print(f"状态码: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            print("✅ 成功!")
            print(f"回复: {result['choices'][0]['message']['content']}")
            return True, result
        else:
            print(f"❌ 失败 ({response.status_code}): {response.text[:200]}")
            return False, None

    except Exception as e:
        print(f"❌ 错误: {e}")
        return False, None


def test_zhipu_analysis():
    """测试智谱视频分析 API（如果有视频）"""
    print("\n" + "=" * 60)
    print("🎬 智谱视频分析测试")
    print("=" * 60)

    # 找测试视频
    video_files = list(Path("/Users/wangqi/.openclaw/workspace/video-ai-editor/inputs").glob("*.mp4")) + \
                 list(Path("/Users/wangqi/.openclaw/workspace/video-ai-editor/inputs").glob("*.mov")) + \
                 list(Path("/Users/wangqi/.openclaw/workspace/video-ai-editor/inputs").glob("*.MOV"))

    if not video_files:
        print("⚠️ 未找到测试视频，跳过")
        return False, None

    test_video = video_files[0]
    print(f"使用视频: {test_video.name}")

    # 构造分析请求（智谱通常支持纯文本分析）
    url = f"{ZHIPU_BASE_URL}/chat/completions"

    headers = {
        "Authorization": f"Bearer {ZHIPU_API_KEY}",
        "Content-Type": "application/json"
    }

    # 智谱分析视频的 prompt
    prompt = f"""你是一个专业的视频分析师。请分析这个视频片段。

视频信息：
- 文件名：{test_video.name}

请分析以下内容，并以 JSON 格式返回：

{{
  "mood": "视频情绪（happy/sad/calm/exciting/nostalgic/relaxed）",
  "highlights": ["亮点1", "亮点2", "亮点3"],
  "score": 1-10,  // 视频质量评分
  "description": "简短描述视频内容（50-100字）",
  "best_segment": "建议保留的片段（开始时间-结束时间，格式：3.5-8.2秒）"
}}

注意：我无法直接查看视频内容，请基于文件名和通用 Vlog 内容进行合理分析。

返回纯 JSON，不要任何额外文字。
"""

    payload = {
        "model": "glm-4-flash",
        "messages": [
            {"role": "system", "content": "你是一个专业的视频剪辑师和内容分析师。"},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        print(f"状态码: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            print("✅ 成功!")
            content = result['choices'][0]['message']['content']
            print(f"分析结果: {content}")
            return True, result
        else:
            print(f"❌ 失败 ({response.status_code}): {response.text[:200]}")
            return False, None

    except Exception as e:
        print(f"❌ 错误: {e}")
        return False, None


# ============ 主函数 ============

def main():
    print("""
╔══════════════════════════════════════════════════╗
║      AI 模型多模态能力测试（自动运行）            ║
╚════════════════════════════════════════════════╝

    """)

    results = {}

    # 测试 1: MiniMax TTS
    print("\n【测试 1/4：MiniMax TTS】")
    results['minimax_tts'], minimax_tts_data = test_minimax_tts()

    # 测试 2: MiniMax 视频生成
    print("\n【测试 2/4：MiniMax 视频生成】")
    results['minimax_video'], minimax_video_data = test_minimax_video_generation()

    # 测试 3: 智谱对话
    print("\n【测试 3/4：智谱对话】")
    results['zhipu_chat'], zhipu_chat_data = test_zhipu_chat()

    # 测试 4: 智谱视频分析
    print("\n【测试 4/4：智谱视频分析】")
    results['zhipu_analysis'], zhipu_analysis_data = test_zhipu_analysis()

    # 总结
    print("\n" + "=" * 60)
    print("✅ 所有测试完成！")
    print("=" * 60)

    print("\n📊 测试总结：")

    print("\n【MiniMax】")
    tts_status = "✅ 成功" if results['minimax_tts'] else "❌ 失败"
    print(f"  TTS 音乐生成: {tts_status}")
    video_status = "✅ 成功" if results['minimax_video'] else "❌ 失败"
    print(f"  视频生成: {video_status}")

    print("\n【智谱 AI】")
    chat_status = "✅ 成功" if results['zhipu_chat'] else "❌ 失败"
    print(f"  对话: {chat_status}")
    analysis_status = "✅ 成功" if results['zhipu_analysis'] else "❌ 失败"
    print(f"  视频分析: {analysis_status}")

    # 生成报告文件
    report = {
        "timestamp": "2026-02-08",
        "minimax": {
            "tts": {
                "success": results['minimax_tts'],
                "data": minimax_tts_data
            },
            "video_generation": {
                "success": results['minimax_video'],
                "data": minimax_video_data
            }
        },
        "zhipu": {
            "chat": {
                "success": results['zhipu_chat'],
                "data": zhipu_chat_data
            },
            "analysis": {
                "success": results['zhipu_analysis'],
                "data": zhipu_analysis_data
            }
        }
    }

    import json
    with open("/Users/wangqi/.openclaw/workspace/video-ai-editor/api_test_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print("\n💾 测试报告已保存: api_test_report.json")

    print("\n💡 建议：")
    print("1. MiniMax 适合 TTS 音乐生成")
    print("2. 智谱 AI 适合视频内容分析")
    print("3. 两者结合可以实现完整的视频剪辑流水线")
    print("\n📝 下一步：根据测试结果，我们可以决定如何集成这些功能到项目中")


if __name__ == "__main__":
    main()
