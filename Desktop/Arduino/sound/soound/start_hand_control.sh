#!/bin/bash

# 机械手控制系统一键启动脚本
echo "🤖 机械手控制系统启动器"
echo "================================"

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
echo "🎮 请选择运行模式:"
echo "1) 简化实时模仿 - 基于手指数量的实时模仿（推荐）"
echo "2) 高级实时模仿 - 基于MediaPipe的精确模仿"
echo "3) 高级手势识别 - 识别特定手势并执行对应动作"
echo "4) 高级GUI控制 - 图形界面控制"
echo "5) 退出"
echo ""

while true; do
    read -p "请输入选择 (1-5): " choice
    
    case $choice in
        1)
            echo ""
            echo "🚀 启动简化实时手势模仿系统..."
            echo "📝 使用说明:"
            echo "  - 将手放在摄像头前"
            echo "  - 机械手会根据检测到的手指数量模仿手势"
            echo "  - 按 'd' 切换调试模式"
            echo "  - 按 'q' 退出"
            echo ""
            source hand_control_env/bin/activate
            python3 simple_mimic.py
            break
            ;;
        2)
            echo ""
            echo "🚀 启动高级实时手势模仿系统..."
            echo "📝 使用说明:"
            echo "  - 将手放在摄像头前"
            echo "  - 机械手会实时复制您的手势"
            echo "  - 按 'd' 切换调试模式"
            echo "  - 按 'q' 退出"
            echo ""
            source hand_control_env/bin/activate
            python3 real_time_mimic.py
            break
            ;;
        3)
            echo ""
            echo "🎯 启动高级手势识别系统..."
            echo "📝 使用说明:"
            echo "  - 将手放在摄像头前"
            echo "  - 系统会识别您的手势并控制机械手"
            echo "  - 支持手势: 握拳、剪刀手、电话手势等"
            echo "  - 按 'd' 切换调试模式"
            echo "  - 按 'q' 退出"
            echo ""
            source hand_control_env/bin/activate
            python3 advanced_gesture_recognition.py
            break
            ;;
        4)
            echo ""
            echo "🖥️  启动高级GUI控制系统..."
            echo "📝 使用说明:"
            echo "  - 图形界面控制"
            echo "  - 支持手动控制、手势识别、实时模仿"
            echo "  - 组合模式功能"
            echo ""
            source hand_control_env/bin/activate
            python3 advanced_hand_control.py
            break
            ;;
        5)
            echo "👋 退出系统"
            exit 0
            ;;
        *)
            echo "❌ 无效选择，请输入 1-5"
            ;;
    esac
done

echo "👋 系统已退出"
