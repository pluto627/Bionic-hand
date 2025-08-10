#!/bin/bash

echo "========================================="
echo "   📤 上传新的Arduino代码"
echo "========================================="
echo ""
echo "新功能："
echo "✨ 手势8现在会左右摇晃60度（3次）"
echo "✨ 改进的手势识别算法"
echo "✨ 按钮6️⃣替换了✋"
echo ""
echo "请使用Arduino IDE上传新代码："
echo ""
echo "1. 打开Arduino IDE"
echo "2. 打开文件: hand_control.ino"
echo "3. 选择正确的开发板和端口"
echo "4. 点击上传按钮（→）"
echo ""
echo "或使用命令行（如果已安装arduino-cli）："
echo ""

# 检测Arduino端口
PORT=$(ls /dev/cu.usbserial* 2>/dev/null | head -1)
if [ -z "$PORT" ]; then
    PORT=$(ls /dev/cu.usbmodem* 2>/dev/null | head -1)
fi

if [ -n "$PORT" ]; then
    echo "检测到Arduino端口: $PORT"
    echo ""
    echo "运行以下命令上传："
    echo "arduino-cli compile --fqbn arduino:avr:uno hand_control.ino"
    echo "arduino-cli upload -p $PORT --fqbn arduino:avr:uno hand_control.ino"
else
    echo "未检测到Arduino端口，请确保Arduino已连接"
fi

echo ""
echo "========================================="
echo "上传完成后，您可以测试新功能："
echo "1. 手势8 - 手枪手势会左右摇晃"
echo "2. 改进的手势识别准确度"
echo "========================================="