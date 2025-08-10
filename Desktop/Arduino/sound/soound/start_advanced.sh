#!/bin/bash

# 高级机械手控制系统启动脚本
echo "🚀 启动高级机械手控制系统..."

# 检查Python环境
if ! command -v python3 &> /dev/null; then
    echo "❌ 错误: 未找到Python3"
    exit 1
fi

# 检查必要的Python包
echo "📦 检查Python依赖..."
python3 -c "import serial, cv2, numpy, tkinter" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "⚠️  缺少必要的Python包，正在安装..."
    pip3 install pyserial opencv-python numpy
fi

# 检查Arduino连接
echo "🔌 检查Arduino连接..."
if ls /dev/tty.usbmodem* 1> /dev/null 2>&1; then
    echo "✅ 发现Arduino设备"
    ARDUINO_PORT=$(ls /dev/tty.usbmodem* | head -1)
    echo "📡 Arduino端口: $ARDUINO_PORT"
else
    echo "⚠️  未发现Arduino设备，请检查连接"
fi

# 启动高级控制系统
echo "🎮 启动高级机械手控制系统..."
python3 advanced_hand_control.py

echo "👋 系统已退出"
