# API 服务状态检查指南

## 🔍 快速检查服务是否运行

### 方法一：使用检查脚本（推荐）

```bash
./check_api.sh
```

### 方法二：手动检查

```bash
# 检查端口是否被占用
lsof -i :5001

# 测试API端点
curl http://localhost:5001/api/status
```

---

## 🚀 启动服务

### 方式一：使用启动脚本（推荐）

```bash
./start_api.sh
```

### 方式二：手动启动

```bash
# 1. 激活虚拟环境
source venv/bin/activate

# 2. 启动服务
python api_server.py
```

启动成功后会显示：
```
🌐 本地访问:
   http://127.0.0.1:5001
   http://localhost:5001

🌐 局域网访问:
   http://10.10.100.72:5001   ← 别人用这个地址访问
```

---

## ✅ 验证服务可用性

### 1. 检查服务状态

```bash
curl http://10.10.100.72:5001/api/status
```

**期望返回：**
```json
{
  "status": "running",
  "version": "2.0.0",
  "ffmpeg_available": true,
  "active_tasks": 0
}
```

### 2. 查看API文档

浏览器访问：`http://10.10.100.72:5001/`

---

## 🌐 局域网访问配置

### 获取本机IP地址

**macOS/Linux:**
```bash
ifconfig | grep "inet " | grep -v 127.0.0.1
# 或
python3 -c "import socket; s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(('8.8.8.8', 80)); print(s.getsockname()[0]); s.close()"
```

**Windows:**
```bash
ipconfig
```

### 确保防火墙允许访问

**macOS:**
- 系统偏好设置 → 安全性与隐私 → 防火墙
- 允许 Python 入站连接

**Linux:**
```bash
sudo ufw allow 5001
```

---

## 📋 别人调用API的步骤

### 1. 确认服务运行

在你的电脑上运行：
```bash
./check_api.sh
```

### 2. 告诉对方你的IP地址

服务启动时会显示局域网IP，例如：
```
http://10.10.100.72:5001
```

### 3. 对方测试连接

```bash
# 测试连接
curl http://10.10.100.72:5001/api/status

# 如果返回 JSON，说明连接成功
```

### 4. 对方调用API

参考 `REMOTE_API_GUIDE.md` 中的示例代码。

---

## ❓ 常见问题

### Q: 服务启动失败？

**检查：**
1. 虚拟环境是否激活：`source venv/bin/activate`
2. 依赖是否安装：`pip install -r requirements.txt`
3. 端口是否被占用：`lsof -i :5001`
4. API Key 是否配置：检查 `.env` 文件

### Q: 别人无法连接？

**检查：**
1. 服务是否监听 `0.0.0.0`（不是 `127.0.0.1`）
2. 防火墙是否开放 5001 端口
3. 两台电脑是否在同一局域网
4. IP 地址是否正确

### Q: API 返回错误？

**检查：**
1. 查看服务日志（终端输出）
2. 检查 `.env` 配置
3. 确认 FFmpeg 已安装：`ffmpeg -version`

---

## 📞 联系

如有问题，检查：
- 服务日志输出
- `REMOTE_API_GUIDE.md` 文档
- API 端点文档：`http://你的IP:5001/`
