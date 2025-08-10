#!/bin/bash
# 简化版控制程序启动脚本

echo "启动机械手控制系统（简化版）..."

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "创建虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
source venv/bin/activate

# 安装必要的包
pip install pyserial

# 运行程序
python3 hand_control_simple.py