#!/usr/bin/env python3
"""
测试 MiniMax 多模态 API
"""
import requests
import base64
from pathlib import Path


class MiniMaxClient:
    """MiniMax 客户端"""

    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://api.minimax.chat/v1"

    def test_text_chat(self):
        """测试纯文本对话"""
        print("\n" + "=" * 60)
        print("📝 测试 1: 纯文本对话")
        print("=" * 60)

        url = f"{self.base_url}/text/chatcompletion_v2"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": "abab6.5s-chat",
            "messages": [
                {"role": "system", "content": "你是一个视频剪辑师。"},
                {"role": "user", "content": "你好！请介绍一下你自己。"}
            ],
            "temperature": 0.7
        }

        try:
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            print(f"状态码: {response.status_code}")

            if response.status_code == 200:
                result = response.json()
                print(f"✅ 成功!")
                print(f"完整响应: {result}")
                
                # 尝试不同的返回格式
                if 'choices' in result:
                    print(f"回复: {result['choices'][0]['message']['content']}")
                elif 'reply' in result:
                    print(f"回复: {result['reply']}")
                elif 'data' in result:
                    print(f"数据: {result['data']}")
                else:
                    print(f"原始结果: {result}")
                return True
            else:
                print(f"❌ 失败: {response.text}")
                return False

        except Exception as e:
            print(f"❌ 错误: {e}")
            return False

    def test_vision_analyze(self, image_path):
        """测试图片分析（视觉模型）"""
        print("\n" + "=" * 60)
        print("🖼️ 测试 2: 图片分析（视觉模型）")
        print("=" * 60)

        # 编码图片
        with open(image_path, 'rb') as f:
            image_data = f.read()
            image_base64 = base64.b64encode(image_data).decode('utf-8')

        url = f"{self.base_url}/multimodal/vision_analyze"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "image": image_base64
        }

        try:
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            print(f"状态码: {response.status_code}")

            if response.status_code == 200:
                result = response.json()
                print(f"✅ 成功!")
                print(f"分析结果: {result}")
                return True
            else:
                print(f"❌ 失败: {response.text}")
                return False

        except Exception as e:
            print(f"❌ 错误: {e}")
            return False

    def test_video_analyze(self, video_path):
        """测试视频分析（如果支持）"""
        print("\n" + "=" * 60)
        print("🎬 测试 3: 视频分析")
        print("=" * 60)

        # 先尝试视频分析接口
        url = f"{self.base_url}/multimodal/video_analyze"

        # 编码视频
        with open(video_path, 'rb') as f:
            video_data = f.read()
            video_base64 = base64.b64encode(video_data).decode('utf-8')

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "video": video_base64
        }

        try:
            response = requests.post(url, headers=headers, json=payload, timeout=60)
            print(f"状态码: {response.status_code}")

            if response.status_code == 200:
                result = response.json()
                print(f"✅ 成功!")
                print(f"分析结果: {result}")
                return True
            else:
                print(f"❌ 失败: {response.text}")
                return False

        except Exception as e:
            print(f"❌ 错误: {e}")
            return False

    def test_audio_generation(self, text_prompt):
        """测试音频生成（音乐/音效）"""
        print("\n" + "=" * 60)
        print("🎵 测试 4: 音频生成")
        print("=" * 60)

        # MiniMax 可能有 TTS 或音频生成接口
        url = f"{self.base_url}/audio/tts_generation_v2"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "text": text_prompt,
            "voice_id": "male-qn-qingse",
            "speed": 1.0
        }

        try:
            response = requests.post(url, headers=headers, json=payload, timeout=60)
            print(f"状态码: {response.status_code}")

            if response.status_code == 200:
                result = response.json()
                print(f"✅ 成功!")
                print(f"音频长度: {result.get('audio_length', 'unknown')}")
                print(f"音频URL: {result.get('audio_url', 'unknown')}")
                return True
            else:
                print(f"❌ 失败: {response.text}")
                return False

        except Exception as e:
            print(f"❌ 错误: {e}")
            return False

    def test_vision_with_text(self, image_path, question):
        """测试图文问答"""
        print("\n" + "=" * 60)
        print("🖼️ 测试 5: 图文问答（多模态）")
        print("=" * 60)

        # 编码图片
        with open(image_path, 'rb') as f:
            image_data = f.read()
            image_base64 = base64.b64encode(image_data).decode('utf-8')

        url = f"{self.base_url}/multimodal/chatcompletion_v2"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": "abab6.5s-chat",
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": f"data:image/jpeg;base64,{image_base64}"},
                        {"type": "text", "text": question}
                    ]
                }
            ],
            "temperature": 0.7
        }

        try:
            response = requests.post(url, headers=headers, json=payload, timeout=60)
            print(f"状态码: {response.status_code}")

            if response.status_code == 200:
                result = response.json()
                print(f"✅ 成功!")
                print(f"回复: {result['choices'][0]['message']['content']}")
                return True
            else:
                print(f"❌ 失败: {response.text}")
                return False

        except Exception as e:
            print(f"❌ 错误: {e}")
            return False


def main():
    """主测试函数"""
    api_key = "sk-api-5PzvPV6I8H36PMUsJ-R_Fsp2dOEvFeGBVgstHeSsJ2SDId0qj9cXGEDvB4q_8sUYeBj-TT0jnTdjsjer5miJsa9gAjIHkDKUyS7-3D-KIEglDzlOoxExvs0"

    client = MiniMaxClient(api_key)

    print("""
╔══════════════════════════════════════════════════╗
║      MiniMax 多模态 API 测试                        ║
╚══════════════════════════════════════════════════╝

API Key: (已隐藏)
    """)

    # 测试 1: 纯文本对话
    client.test_text_chat()

    # 测试 2: 找一张测试图片
    image_files = list(Path("/Users/wangqi/.openclaw/workspace/video-ai-editor/inputs").glob("*"))
    image_files = [f for f in image_files if f.suffix.lower() in ['.jpg', '.jpeg', '.png', '.webp']]

    if image_files:
        test_image = image_files[0]
        client.test_vision_analyze(test_image)
        
        # 测试 5: 图文问答
        client.test_vision_with_text(test_image, "描述这张图片的内容")
    else:
        print("⚠️ 未找到测试图片，跳过视觉测试")

    # 测试 3: 视频分析（如果有视频）
    video_files = list(Path("/Users/wangqi/.openclaw/workspace/video-ai-editor/inputs").glob("*.mp4")) + \
                 list(Path("/Users/wangqi/.openclaw/workspace/video-ai-editor/inputs").glob("*.mov")) + \
                 list(Path("/Users/wangqi/.openclaw/workspace/video-ai-editor/inputs").glob("*.MOV"))

    if video_files:
        test_video = video_files[0]
        client.test_video_analyze(test_video)
    else:
        print("⚠️ 未找到测试视频，跳过视频分析测试")

    # 测试 4: 音频生成
    client.test_audio_generation("生成一段轻松愉快的背景音乐，时长 10 秒")

    print("\n" + "=" * 60)
    print("✅ 所有测试完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
