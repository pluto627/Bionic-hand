#!/bin/bash

# Web控制界面启动脚本

echo "========================================="
echo "   🌐 机械手Web控制系统"
echo "========================================="

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "创建虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
echo "检查依赖..."
pip install -q flask flask-cors opencv-python numpy pyserial

# 设置环境变量（macOS摄像头权限）
export OPENCV_AVFOUNDATION_SKIP_AUTH=1

# 启动服务器
echo ""
echo "✅ 服务器启动中..."
echo "========================================="
echo "请在浏览器中打开以下地址："
echo ""
echo "  🌐 http://localhost:5050"
echo ""
echo "========================================="
echo "按 Ctrl+C 停止服务器"
echo ""

python3 web_control.py