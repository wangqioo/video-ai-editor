#!/usr/bin/env python3
"""
MiniMax API 接口探索测试
"""
import requests
import base64
from pathlib import Path


API_KEY = "sk-api-5PzvPV6I8H36PMUsJ-R_Fsp2dOEvFeGBVgstHeSsJ2SDId0qj9cXGEDvB4q_8sUYeBj-TT0jnTdjsjer5miJsa9gAjIHkDKUyS7-3D-KIEglDzlOoxExvs0"

def test_endpoint(name, url, headers, payload, timeout=30):
    """测试单个接口"""
    print(f"\n{'='*60}")
    print(f"🔍 测试: {name}")
    print(f"{'='*60}")
    print(f"URL: {url}")
    print(f"Payload: {payload}")
    print()
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=timeout)
        print(f"状态码: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ 成功!")
            print(f"响应: {result}")
            return result
        else:
            print(f"❌ 失败 ({response.status_code})")
            print(f"响应: {response.text[:500]}")  # 只显示前500字符
            return None
            
    except Exception as e:
        print(f"❌ 错误: {e}")
        return None


def main():
    print("""
╔══════════════════════════════════════════════════╗
║      MiniMax API 接口探索                           ║
╚══════════════════════════════════════════════════╝

    """)
    
    base_url = "https://api.minimax.chat/v1"
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    # ========== 测试 1: 文本对话（已知的可工作接口） ==========
    print("\n\n【测试组 1: 文本相关接口】")
    
    test_endpoint(
        "文本对话 V2",
        f"{base_url}/text/chatcompletion_v2",
        headers,
        {
            "model": "abab6.5s-chat",
            "messages": [
                {"role": "user", "content": "你好！"}
            ],
            "temperature": 0.7
        }
    )
    
    # ========== 测试 2: 多模态接口尝试 ==========
    print("\n\n【测试组 2: 多模态接口】")
    
    # 尝试不同的多模态接口路径
    multimodal_endpoints = [
        "/multimodal/vision_analyze",
        "/multimodal/vision-chat",
        "/multimodal/chatcompletion_v2",
        "/vision/chatcompletion",
        "/vision/analyze"
    ]
    
    # 尝试找一张测试图片
    image_files = list(Path("/Users/wangqi/.openclaw/workspace/video-ai-editor/inputs").glob("*"))
    image_files = [f for f in image_files if f.suffix.lower() in ['.jpg', '.jpeg', '.png', '.webp', '.bmp']]
    
    if image_files:
        test_image = image_files[0]
        print(f"\n使用测试图片: {test_image.name}")
        
        with open(test_image, 'rb') as f:
            image_data = f.read()
            image_base64 = base64.b64encode(image_data).decode('utf-8')
        
        for endpoint in multimodal_endpoints:
            test_endpoint(
                f"多模态 - {endpoint}",
                f"{base_url}{endpoint}",
                headers,
                {
                    "model": "abab6.5s-chat",
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {"type": "image_url", "image_url": f"data:image/jpeg;base64,{image_base64}"},
                                {"type": "text", "text": "描述这张图片"}
                            ]
                        }
                    ]
                }
            )
    else:
        print("\n⚠️ 未找到测试图片")
    
    # ========== 测试 3: 音频生成接口尝试 ==========
    print("\n\n【测试组 3: 音频相关接口】")
    
    audio_endpoints = [
        "/audio/tts_generation_v2",
        "/audio/speech_synthesis",
        "/audio/generation",
        "/tts/generation"
    ]
    
    for endpoint in audio_endpoints:
        test_endpoint(
            f"音频生成 - {endpoint}",
            f"{base_url}{endpoint}",
            headers,
            {
                "text": "测试音频生成",
                "voice_id": "male-qn-qingse"
            }
        )
    
    # ========== 测试 4: 视频相关接口尝试 ==========
    print("\n\n【测试组 4: 视频相关接口】")
    
    video_endpoints = [
        "/video/analyze",
        "/multimodal/video_analyze",
        "/video/chatcompletion"
    ]
    
    video_files = list(Path("/Users/wangqi/.openclaw/workspace/video-ai-editor/inputs").glob("*.mp4")) + \
                 list(Path("/Users/wangqi/.openclaw/workspace/video-ai-editor/inputs").glob("*.mov")) + \
                 list(Path("/Users/wangqi/.openclaw/workspace/video-ai-editor/inputs").glob("*.MOV"))
    
    if video_files:
        test_video = video_files[0]
        print(f"\n使用测试视频: {test_video.name}")
        
        with open(test_video, 'rb') as f:
            video_data = f.read()
            video_base64 = base64.b64encode(video_data).decode('utf-8')
        
        for endpoint in video_endpoints:
            test_endpoint(
                f"视频分析 - {endpoint}",
                f"{base_url}{endpoint}",
                headers,
                {
                    "video": video_base64[:1000]  # 只发送前1000字符用于测试
                }
            )
    else:
        print("\n⚠️ 未找到测试视频")
    
    # ========== 总结 ==========
    print("\n" + "=" * 60)
    print("✅ 所有接口测试完成！")
    print("=" * 60)
    print("\n💡 建议：")
    print("1. 根据成功的接口，确定 MiniMax 支持的功能")
    print("2. 检查 MiniMax 官方文档获取正确的 API 路径")
    print("3. 多模态视频分析可能需要不同的接口格式")
    print("=" * 60)


if __name__ == "__main__":
    main()
