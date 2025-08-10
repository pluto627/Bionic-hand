#!/bin/bash

echo "🚀 启动智能手势控制系统..."
echo "================================"

# 检查Python环境
echo "📦 检查Python环境..."
if ! command -v python3 &> /dev/null; then
    echo "❌ 未找到Python3，请先安装Python3"
    exit 1
fi

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "🔧 创建虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
echo "🔄 激活虚拟环境..."
source venv/bin/activate

# 安装依赖
echo "📥 安装依赖包..."
pip install -r requirements.txt 2>/dev/null || {
    echo "⚠️ 部分依赖安装失败，尝试继续..."
}

# 检查Arduino连接
echo "🔌 检查Arduino连接..."
ARDUINO_PORT=$(ls /dev/cu.usbmodem* 2>/dev/null | head -n 1)
if [ -z "$ARDUINO_PORT" ]; then
    echo "⚠️ 未检测到Arduino，将使用模拟模式"
else
    echo "✅ 检测到Arduino端口: $ARDUINO_PORT"
fi

# 启动服务器
echo ""
echo "🌟 启动手势控制服务器..."
echo "================================"
echo "📱 Web界面地址: http://localhost:8080"
echo "🔌 WebSocket地址: ws://localhost:8765"
echo ""
echo "使用说明:"
echo "  1. 在浏览器中打开 http://localhost:8080"
echo "  2. 点击数字按钮发送手势命令"
echo "  3. 点击'6'显示普通数字6手势"
echo "  4. 点击'6️⃣'显示数字6并快速旋转手腕"
echo "  5. 点击'启动摄像头'开始实时手势识别"
echo ""
echo "按 Ctrl+C 退出系统"
echo "================================"
echo ""

# 启动Python服务器
python3 gesture_control_server.py
