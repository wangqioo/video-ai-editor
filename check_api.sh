#!/bin/bash
# API 服务健康检查脚本

echo "🔍 检查 API 服务状态..."
echo ""

# 检查服务是否运行
if lsof -i :5001 > /dev/null 2>&1; then
    echo "✅ 服务正在运行 (端口 5001)"
    
    # 获取本机IP
    LOCAL_IP=$(python3 -c "import socket; s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(('8.8.8.8', 80)); print(s.getsockname()[0]); s.close()" 2>/dev/null || echo "127.0.0.1")
    
    echo ""
    echo "📡 访问地址:"
    echo "   本地: http://localhost:5001"
    echo "   局域网: http://${LOCAL_IP}:5001"
    echo ""
    
    # 测试API端点
    echo "🧪 测试 API 端点..."
    STATUS=$(curl -s --connect-timeout 2 http://localhost:5001/api/status 2>&1)
    
    if echo "$STATUS" | grep -q "running"; then
        echo "✅ API 响应正常"
        echo "$STATUS" | python3 -m json.tool 2>/dev/null || echo "$STATUS"
    else
        echo "⚠️  API 响应异常:"
        echo "$STATUS"
    fi
else
    echo "❌ 服务未运行"
    echo ""
    echo "💡 启动服务:"
    echo "   ./start_api.sh"
    echo "   或"
    echo "   source venv/bin/activate && python api_server.py"
fi
