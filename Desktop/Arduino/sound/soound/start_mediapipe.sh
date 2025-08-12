#!/bin/bash

# MediaPipe手势识别系统快速启动脚本

echo "🤖 MediaPipe手势识别系统启动中..."
echo "=================================="

# 检查Python环境
if ! command -v python3 &> /dev/null; then
    echo "❌ 未找到Python3，请先安装Python"
    exit 1
fi

# 检查依赖是否安装
echo "🔍 检查依赖包..."
python3 -c "import mediapipe, cv2, numpy" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "❌ 缺少必要的依赖包，正在安装..."
    chmod +x install_dependencies.sh
    ./install_dependencies.sh
fi

# 检查摄像头
echo "📹 检查摄像头..."
python3 -c "
import cv2
cap = cv2.VideoCapture(0)
if cap.isOpened():
    print('✅ 摄像头可用')
    cap.release()
else:
    print('❌ 摄像头不可用')
    exit(1)
"

# 显示菜单
echo ""
echo "🎯 请选择运行模式："
echo "1. 测试MediaPipe手势识别"
echo "2. 运行主控制系统"
echo "3. 退出"
echo ""

read -p "请输入选择 (1-3): " choice

case $choice in
    1)
        echo "🚀 启动MediaPipe测试..."
        python3 test_mediapipe.py
        ;;
    2)
        echo "🚀 启动主控制系统..."
        python3 main_control.py
        ;;
    3)
        echo "👋 再见！"
        exit 0
        ;;
    *)
        echo "❌ 无效选择"
        exit 1
        ;;
esac
