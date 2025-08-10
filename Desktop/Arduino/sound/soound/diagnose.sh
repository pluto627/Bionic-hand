#!/bin/bash

echo "========================================="
echo "   🔍 系统诊断"
echo "========================================="

# 检查Web服务器
echo ""
echo "1. 检查Web服务器..."
if curl -s http://localhost:5050 > /dev/null 2>&1; then
    echo "   ✅ Web服务器运行正常"
else
    echo "   ❌ Web服务器未运行"
    echo "   运行: ./start_web.sh"
fi

# 检查Arduino连接
echo ""
echo "2. 检查Arduino连接..."
if ls /dev/cu.usbserial* 2>/dev/null | grep -q usbserial; then
    echo "   ✅ 找到Arduino设备"
    ls /dev/cu.usbserial* | while read port; do
        echo "      - $port"
    done
else
    echo "   ⚠️  未找到Arduino设备"
fi

# 检查Python包
echo ""
echo "3. 检查Python依赖..."
source venv/bin/activate 2>/dev/null

packages=("flask" "flask_cors" "cv2" "numpy" "serial")
for pkg in "${packages[@]}"; do
    if python3 -c "import $pkg" 2>/dev/null; then
        echo "   ✅ $pkg 已安装"
    else
        echo "   ❌ $pkg 未安装"
    fi
done

# 检查摄像头
echo ""
echo "4. 检查摄像头权限..."
if python3 -c "import os; os.environ['OPENCV_AVFOUNDATION_SKIP_AUTH']='1'; import cv2; cap=cv2.VideoCapture(0); exit(0 if cap.isOpened() else 1)" 2>/dev/null; then
    echo "   ✅ 摄像头可访问"
else
    echo "   ❌ 摄像头无法访问"
    echo "   请在系统偏好设置中授予终端摄像头权限"
fi

echo ""
echo "========================================="
echo "诊断完成"
echo "========================================="