#!/bin/bash

# 机械手控制系统 - GUI启动脚本
# 自动激活虚拟环境并启动GUI界面

echo "========================================="
echo "   机械手控制系统 - GUI界面"
echo "========================================="

# 检查虚拟环境是否存在
if [ ! -d "venv" ]; then
    echo "虚拟环境不存在，正在创建..."
    python3 -m venv venv
    
    # 激活虚拟环境
    source venv/bin/activate
    
    # 安装依赖
    echo "正在安装依赖包..."
    pip install --upgrade pip
    pip install -r requirements.txt
    
    echo "环境准备完成！"
else
    # 激活虚拟环境
    source venv/bin/activate
fi

# 检查Arduino代码是否已上传
echo ""
echo "请确保Arduino代码已上传到开发板"
echo "如未上传，请先运行: ./arduino_upload.sh"
echo ""
read -p "按回车键继续..." 

# 启动GUI界面
echo "正在启动GUI控制界面..."
python hand_control_gui.py

# 捕获退出信号
if [ $? -eq 0 ]; then
    echo ""
    echo "程序正常退出"
else
    echo ""
    echo "程序异常退出"
    echo "如遇到问题，请检查："
    echo "1. Arduino是否正确连接"
    echo "2. 摄像头权限是否已授予"
    echo "3. 麦克风权限是否已授予"
fi