"""稳定版 API 服务 - 端口 5001"""
import sys
sys.path.insert(0, '.')
from api_server import app, socketio

if __name__ == '__main__':
    print("\n" + "=" * 50)
    print("🟢 稳定版 API 服务 (端口 5001)")
    print("   给朋友用，不会因代码修改而重启")
    print("=" * 50 + "\n")
    socketio.run(app, host='0.0.0.0', port=5001, debug=False, allow_unsafe_werkzeug=True)
