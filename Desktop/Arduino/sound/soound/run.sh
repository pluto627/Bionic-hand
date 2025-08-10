#!/bin/bash

# 语音控制机械手系统 - 快速启动脚本

echo "======================================"
echo "语音控制机械手系统"
echo "======================================"

# 检查是否有虚拟环境
if [ -d "venv" ]; then
    echo "激活虚拟环境..."
    source venv/bin/activate
fi

# 检查Arduino是否连接
echo -e "\n检查Arduino连接..."
if ls /dev/cu.* 2>/dev/null | grep -q "usb\|USB\|arduino\|Arduino"; then
    echo "✓ 检测到USB设备"
    ls /dev/cu.* | grep -E "usb|USB|arduino|Arduino"
else
    echo "⚠ 未检测到Arduino，请确保已连接并上传代码"
fi

# 运行Python程序
echo -e "\n启动语音控制程序..."
python3 voice_control.py