#!/usr/bin/env python3
"""
简单的API连接测试脚本 - 给别人用
"""
import requests
import sys

# 默认服务器地址（根据实际情况修改）
SERVER_URL = "http://10.10.100.72:5001"

def test_connection():
    """测试API连接"""
    print(f"🔍 测试连接到: {SERVER_URL}")
    print("-" * 50)
    
    try:
        # 测试状态端点
        print("1️⃣  测试 /api/status...")
        response = requests.get(f"{SERVER_URL}/api/status", timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            print("✅ 连接成功！")
            print(f"   状态: {data.get('status')}")
            print(f"   版本: {data.get('version')}")
            print(f"   FFmpeg: {'可用' if data.get('ffmpeg_available') else '不可用'}")
            print(f"   活跃任务: {data.get('active_tasks', 0)}")
            return True
        else:
            print(f"❌ 连接失败: HTTP {response.status_code}")
            print(f"   响应: {response.text}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ 无法连接到服务器")
        print("   可能原因:")
        print("   1. 服务未启动")
        print("   2. IP地址错误")
        print("   3. 防火墙阻止连接")
        print("   4. 不在同一局域网")
        return False
    except requests.exceptions.Timeout:
        print("❌ 连接超时")
        return False
    except Exception as e:
        print(f"❌ 错误: {e}")
        return False

if __name__ == "__main__":
    # 允许通过命令行参数指定服务器地址
    if len(sys.argv) > 1:
        SERVER_URL = sys.argv[1]
    
    print("=" * 50)
    print("API 连接测试工具")
    print("=" * 50)
    print()
    
    success = test_connection()
    
    print()
    print("-" * 50)
    if success:
        print("✅ 测试通过！可以开始调用API了")
        print(f"📖 API文档: {SERVER_URL}/")
    else:
        print("❌ 测试失败，请检查:")
        print("   1. 服务器是否已启动")
        print("   2. IP地址是否正确")
        print("   3. 网络连接是否正常")
    print("=" * 50)
    
    sys.exit(0 if success else 1)
