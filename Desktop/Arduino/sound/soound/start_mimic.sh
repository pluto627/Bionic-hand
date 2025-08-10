#!/bin/bash

# 实时手势模仿系统启动脚本
echo "🤖 启动实时手势模仿系统..."

# 检查Python环境
if ! command -v python3 &> /dev/null; then
    echo "❌ 错误: 未找到Python3"
    exit 1
fi

# 检查必要的Python包
echo "📦 检查Python依赖..."
python3 -c "import cv2, mediapipe, serial, numpy" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "⚠️  缺少必要的Python包，正在安装..."
    pip3 install opencv-python mediapipe pyserial numpy
fi

# 检查Arduino连接
echo "🔌 检查Arduino连接..."
if ls /dev/tty.usbmodem* 1> /dev/null 2>&1; then
    echo "✅ 发现Arduino设备"
    ARDUINO_PORT=$(ls /dev/tty.usbmodem* | head -1)
    echo "📡 Arduino端口: $ARDUINO_PORT"
else
    echo "⚠️  未发现Arduino设备，请检查连接"
    echo "💡 提示: 确保Arduino已连接并上传了 hand_control.ino 代码"
fi

# 检查摄像头
echo "📹 检查摄像头..."
python3 -c "import cv2; cap = cv2.VideoCapture(0); print('✅ 摄像头可用' if cap.isOpened() else '❌ 摄像头不可用'); cap.release()" 2>/dev/null

echo ""
echo "🎮 启动实时手势模仿系统..."
echo "📝 使用说明:"
echo "  - 将手放在摄像头前"
echo "  - 机械手会实时复制您的手势"
echo "  - 按 'd' 切换调试模式"
echo "  - 按 'q' 退出"
echo ""

# 启动实时模仿系统
python3 real_time_mimic.py

echo "👋 实时手势模仿系统已退出"
