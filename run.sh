#!/bin/bash
# 面部追踪机械臂快速启动脚本

echo "=== 树莓派面部追踪机械臂系统启动脚本 ==="
echo

# 检查Python版本
echo "检查Python版本..."
python3 --version

# 检查依赖包
echo "检查依赖包..."
python3 -c "import cv2, mediapipe, serial; print('所有依赖包已安装')" 2>/dev/null || {
    echo "警告: 缺少依赖包，请运行以下命令安装:"
    echo "pip3 install -r requirements.txt"
    echo
}

# 检查串口设备
echo "检查串口设备..."
if [ -e "/dev/ttyAMA0" ]; then
    echo "找到串口: /dev/ttyAMA0"
elif [ -e "/dev/ttyS0" ]; then
    echo "找到串口: /dev/ttyS0"
else
    echo "警告: 未找到串口设备，请检查串口配置"
fi

# 检查摄像头
echo "检查摄像头..."
if lsusb | grep -i camera > /dev/null || ls /dev/video* > /dev/null 2>&1; then
    echo "找到摄像头设备"
else
    echo "警告: 未找到摄像头设备"
fi

echo
echo "即将启动面部追踪系统..."
echo "请确保:"
echo "1. 舵机已正确连接并供电"
echo "2. 摄像头已连接"
echo "3. 各舵机ID已正确设置"
echo
echo "按任意键继续，或按Ctrl+C取消..."
read -n 1

echo
echo "启动系统..."
python3 face_tracking_arm.py