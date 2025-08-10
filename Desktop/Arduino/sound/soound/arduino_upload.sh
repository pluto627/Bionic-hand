#!/bin/bash

# Arduino代码上传脚本
# 帮助用户上传手势控制代码到Arduino

echo "========================================="
echo "   Arduino代码上传助手"
echo "========================================="

# 检查Arduino CLI是否安装
if ! command -v arduino-cli &> /dev/null; then
    echo "Arduino CLI未安装"
    echo "请先安装Arduino CLI:"
    echo "brew install arduino-cli"
    echo ""
    echo "或使用Arduino IDE手动上传代码"
    exit 1
fi

# 列出可用的开发板
echo "正在搜索Arduino设备..."
arduino-cli board list

# 提示用户选择端口
echo ""
echo "请输入Arduino端口 (例如: /dev/cu.usbmodem14101):"
read PORT

# 提示用户选择开发板类型
echo ""
echo "请选择Arduino开发板类型:"
echo "1. Arduino Uno"
echo "2. Arduino Mega"
echo "3. Arduino Nano"
echo "4. 其他"
read -p "请输入选择 (1-4): " BOARD_CHOICE

case $BOARD_CHOICE in
    1)
        BOARD="arduino:avr:uno"
        ;;
    2)
        BOARD="arduino:avr:mega"
        ;;
    3)
        BOARD="arduino:avr:nano"
        ;;
    *)
        echo "请输入完整的开发板标识 (例如: arduino:avr:uno):"
        read BOARD
        ;;
esac

# 编译并上传代码
echo ""
echo "正在编译并上传代码..."
arduino-cli compile --fqbn $BOARD hand_control.ino
arduino-cli upload -p $PORT --fqbn $BOARD hand_control.ino

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ 代码上传成功！"
    echo "您现在可以运行 ./start_gui.sh 启动控制界面"
else
    echo ""
    echo "❌ 代码上传失败"
    echo "请检查："
    echo "1. Arduino连接是否正常"
    echo "2. 端口和开发板类型是否正确"
    echo "3. 或使用Arduino IDE手动上传"
fi