"""开发版 API 服务 - 端口 5002"""
import sys
sys.path.insert(0, '.')
from api_server import app, socketio

if __name__ == '__main__':
    print("\n" + "=" * 50)
    print("🔧 开发版 API 服务 (端口 5002)")
    print("   用于测试新功能，debug 模式")
    print("=" * 50 + "\n")
    socketio.run(app, host='0.0.0.0', port=5002, debug=True, allow_unsafe_werkzeug=True)
