#!/bin/bash

# 机械手主控制系统 - 启动脚本

echo "======================================"
echo "    机械手主控制系统 v2.0"
echo "======================================"
echo ""

# 激活虚拟环境
source venv/bin/activate

# 检查Arduino连接
echo "检查Arduino连接..."
if ls /dev/cu.* | grep -E "(usbmodem|usbserial)" > /dev/null; then
    echo "✓ Arduino已连接"
else
    echo "⚠ 警告：未检测到Arduino设备"
    echo "请确保Arduino已正确连接到电脑"
fi

echo ""
echo "启动主控制系统..."
echo "功能特性："
echo "- 手势控制：通过摄像头识别手势 (0-5)"
echo "- 语音控制：通过语音识别数字 (0-9)"
echo ""

# 运行主控制系统
python3 main_control.py