#!/bin/bash
# 启动 API 服务器 - 支持局域网远程调用

echo ""
echo "╔════════════════════════════════════════════════════╗"
echo "║      Vlog 智能混剪工具 API v2.0                    ║"
echo "║      Remote Video Editing Service                  ║"
echo "╚════════════════════════════════════════════════════╝"
echo ""

# 激活虚拟环境
echo "📦 激活虚拟环境..."
source venv/bin/activate

# 检查依赖
echo "🔍 检查依赖..."
python -c "import flask, flask_cors, flask_socketio" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "⚠️  依赖未安装，正在安装..."
    pip install -r requirements.txt
fi

# 启动服务器
echo ""
echo "🚀 启动 API 服务器..."
echo ""
python api_server.py
