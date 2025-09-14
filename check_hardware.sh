#!/bin/bash
# 硬件检测脚本 - 检查摄像头和舵机连接状态

echo "=== 树莓派硬件检测 ==="
echo "检查时间: $(date)"
echo ""

# 1. 检查摄像头
echo "📷 检查摄像头连接..."
if ls /dev/video* 1> /dev/null 2>&1; then
    echo "✅ 发现摄像头设备:"
    ls -la /dev/video*
    echo ""
    
    # 检查摄像头详细信息
    echo "📋 摄像头详细信息:"
    for device in /dev/video*; do
        echo "设备: $device"
        v4l2-ctl --device=$device --list-formats 2>/dev/null || echo "  无法获取格式信息"
        v4l2-ctl --device=$device --list-ctrls 2>/dev/null | head -5 || echo "  无法获取控制信息"
        echo ""
    done
else
    echo "❌ 未发现摄像头设备"
    echo "请检查:"
    echo "  - USB摄像头是否插入USB 3.0接口"
    echo "  - 是否启用了摄像头：sudo raspi-config"
    echo ""
fi

# 2. 检查USB设备
echo "🔌 USB设备列表:"
lsusb | grep -i camera || echo "未发现USB摄像头"
echo ""

# 3. 检查串口设备
echo "🔗 检查舵机串口连接..."
if ls /dev/ttyAMA* /dev/ttyUSB* /dev/ttyACM* 1> /dev/null 2>&1; then
    echo "✅ 发现串口设备:"
    ls -la /dev/ttyAMA* /dev/ttyUSB* /dev/ttyACM* 2>/dev/null
    echo ""
    
    # 检查权限
    echo "🔑 串口权限检查:"
    for port in /dev/ttyAMA* /dev/ttyUSB* /dev/ttyACM*; do
        if [[ -e $port ]]; then
            echo "设备: $port"
            echo "权限: $(ls -la $port)"
            if groups | grep -q dialout; then
                echo "✅ 用户在dialout组中"
            else
                echo "❌ 用户不在dialout组中，执行: sudo usermod -a -G dialout $USER"
            fi
            echo ""
        fi
    done
else
    echo "❌ 未发现串口设备"
    echo "请检查:"
    echo "  - 舵机控制板是否连接到第一个6路总线接口"
    echo "  - USB转串口线是否正确连接"
    echo "  - 是否启用了串口：sudo raspi-config"
    echo ""
fi

# 4. 检查Python环境
echo "🐍 检查Python环境..."
if [[ -d "/home/plutoguo/arm_env" ]]; then
    echo "✅ 虚拟环境存在: /home/plutoguo/arm_env"
    source /home/plutoguo/arm_env/bin/activate
    echo "Python版本: $(python --version)"
    echo ""
    
    echo "📦 检查Python包:"
    packages=("opencv-python" "mediapipe" "pyserial" "numpy")
    for pkg in "${packages[@]}"; do
        if python -c "import ${pkg//opencv-python/cv2}; print('✅ $pkg 已安装')" 2>/dev/null; then
            :
        else
            echo "❌ $pkg 未安装"
        fi
    done
    deactivate
else
    echo "❌ 虚拟环境不存在，请运行部署脚本"
fi
echo ""

# 5. 测试摄像头功能
echo "🎥 测试摄像头功能..."
if ls /dev/video* 1> /dev/null 2>&1; then
    # 创建简单的摄像头测试
    cat > /tmp/camera_test.py << 'EOF'
import cv2
import sys

try:
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ 无法打开摄像头")
        sys.exit(1)
    
    ret, frame = cap.read()
    if ret:
        height, width = frame.shape[:2]
        print(f"✅ 摄像头工作正常，分辨率: {width}x{height}")
    else:
        print("❌ 无法读取摄像头数据")
    
    cap.release()
except Exception as e:
    print(f"❌ 摄像头测试失败: {e}")
EOF

    if [[ -d "/home/plutoguo/arm_env" ]]; then
        source /home/plutoguo/arm_env/bin/activate
        python /tmp/camera_test.py
        deactivate
    else
        python3 /tmp/camera_test.py
    fi
    rm /tmp/camera_test.py
fi
echo ""

# 6. 系统信息
echo "💻 系统信息:"
echo "系统版本: $(cat /etc/os-release | grep PRETTY_NAME | cut -d'=' -f2 | tr -d '\"')"
echo "内核版本: $(uname -r)"
echo "CPU架构: $(uname -m)"
echo "内存使用: $(free -h | grep 'Mem:' | awk '{print $3 "/" $2}')"
echo "磁盘使用: $(df -h / | tail -1 | awk '{print $3 "/" $2 " (" $5 ")"}')"
echo ""

# 7. 生成诊断报告
echo "📊 生成诊断报告..."
{
    echo "=== 硬件诊断报告 ==="
    echo "时间: $(date)"
    echo "用户: $(whoami)"
    echo "系统: $(uname -a)"
    echo ""
    echo "摄像头设备:"
    ls -la /dev/video* 2>/dev/null || echo "无摄像头设备"
    echo ""
    echo "串口设备:"
    ls -la /dev/tty* 2>/dev/null | grep -E "(AMA|USB|ACM)" || echo "无串口设备"
    echo ""
    echo "USB设备:"
    lsusb
    echo ""
    echo "用户组:"
    groups
} > hardware_diagnosis.log

echo "✅ 诊断报告已保存到: hardware_diagnosis.log"
echo ""
echo "🚀 如果所有检查都通过，可以运行: ./start_system.sh"