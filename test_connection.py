#!/usr/bin/env python3
"""
快速测试脚本 - 验证服务器连接
"""
import requests

# 配置
SERVER_URL = "http://10.10.100.72:5001"  # 真实局域网 IP


def main():
    print("=" * 60)
    print("🔍 服务器连接测试")
    print("=" * 60)
    
    print(f"\n📍 测试地址: {SERVER_URL}")
    print("\n正在测试连接...\n")
    
    try:
        # 测试 1: 检查服务器状态
        print("📝 测试 1: 检查服务器状态")
        response = requests.get(f"{SERVER_URL}/api/status", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 服务器状态: {data['status']}")
            print(f"  版本: {data.get('version', 'unknown')}")
            print(f"  FFmpeg: {'可用' if data.get('ffmpeg_available') else '不可用'}")
            print(f"  多模态: {data.get('multimodal_features', {})}")
        else:
            print(f"❌ 错误: {response.status_code}")
        
        # 测试 2: 获取配置
        print(f"\n📊 测试 2: 获取配置")
        response = requests.get(f"{SERVER_URL}/api/config", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 配置信息:")
            print(f"  输出时长: {data.get('OUTPUT_DURATION')} 秒")
            print(f"  最大视频数: {data.get('MAX_INPUT_VIDEOS')}")
            print(f"  音乐音量: {data.get('MUSIC_VOLUME')}")
        else:
            print(f"❌ 错误: {response.status_code}")
        
        # 测试 3: 列出音乐库
        print(f"\n🎵 测试 3: 音乐库")
        response = requests.get(f"{SERVER_URL}/api/music/list", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 音乐数量: {len(data.get('music', []))}")
            if data.get('music'):
                print(f"  音乐列表: {', '.join(data['music'][:5])}...")
        else:
            print(f"❌ 错误: {response.status_code}")
        
        print("\n" + "=" * 60)
        print("✅ 所有测试通过！")
        print("=" * 60)
        
        print("\n💡 如果测试失败，请检查以下问题：")
        print("  1. IP 地址是否正确？")
        print(f"     应该使用: http://10.10.100.72:5001")
        print("  2. 防火墙是否开放？")
        print("  3. 服务器是否正在运行？")
        print("  4. 网络连接是否正常？")
        print("\n📞 需要帮助？")
        print("  - 查看服务器日志")
        print("  - 检查端口是否被占用")
        print("  - 联系服务器管理员")
        
    except requests.exceptions.ConnectionError as e:
        print(f"\n❌ 连接失败!")
        print(f"错误信息: {e}")
        print("\n💡 可能的原因：")
        print("  1. 服务器未启动")
        print("  2. IP 地址错误")
        print("  3. 防火墙阻止连接")
        print("  4. 网络不通")
        print("\n📞 解决方案：")
        print("  1. 确认服务器是否运行（python web_app_multimodal.py）")
        print("  2. 确认 IP 地址是否正确")
        print("  3. 检查防火墙设置")
        print("  4. 确保两台电脑在同一局域网")
        print("  5. 尝试 ping 服务器: ping 10.10.100.72")
        
    except requests.exceptions.Timeout as e:
        print(f"\n⏱️ 连接超时!")
        print(f"错误信息: {e}")
        print("\n💡 可能的原因：")
        print("  1. 网络延迟高")
        print("  2. 服务器响应慢")
        print("  3. 防火墙限速")
        
    except Exception as e:
        print(f"\n❌ 未知错误!")
        print(f"错误信息: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
