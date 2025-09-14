#!/bin/bash
# 树莓派面部追踪机械臂系统部署脚本
# 使用方法：将此脚本和项目文件复制到树莓派，然后运行

echo "=== 树莓派面部追踪机械臂系统部署 ==="

# 检查是否在树莓派上运行
if [[ ! -f /etc/rpi-issue ]]; then
    echo "⚠️  警告：这个脚本应该在树莓派上运行"
fi

# 1. 更新系统
echo "📦 更新系统..."
sudo apt update && sudo apt upgrade -y

# 2. 安装系统依赖
echo "📦 安装系统依赖..."
sudo apt install -y python3-pip python3-venv python3-dev
sudo apt install -y libcamera-dev libcamera-apps
sudo apt install -y v4l-utils  # 摄像头工具

# 3. 启用必要的接口
echo "🔧 启用串口和摄像头..."
sudo raspi-config nonint do_serial 0  # 启用串口
sudo raspi-config nonint do_camera 0  # 启用摄像头
sudo raspi-config nonint do_ssh 0     # 启用SSH

# 4. 创建Python虚拟环境
echo "🐍 创建Python虚拟环境..."
python3 -m venv /home/plutoguo/arm_env
source /home/plutoguo/arm_env/bin/activate

# 5. 升级pip
echo "🔄 升级pip..."
pip install --upgrade pip

# 6. 安装Python依赖
echo "📦 安装Python依赖..."
pip install opencv-python>=4.5.0
pip install mediapipe>=0.8.0
pip install pyserial>=3.5
pip install numpy>=1.19.0

# 7. 设置权限
echo "🔑 设置设备权限..."
sudo usermod -a -G dialout plutoguo
sudo usermod -a -G video plutoguo

# 8. 创建systemd服务（可选）
echo "⚙️ 创建systemd服务..."
sudo tee /etc/systemd/system/face-tracking-arm.service > /dev/null <<EOF
[Unit]
Description=Face Tracking Robotic Arm
After=network.target

[Service]
Type=simple
User=plutoguo
WorkingDirectory=/home/plutoguo/Desktop/arm
Environment=PATH=/home/plutoguo/arm_env/bin
ExecStart=/home/plutoguo/arm_env/bin/python face_tracking_arm.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

# 9. 重启必要的服务
echo "🔄 重启服务..."
sudo systemctl daemon-reload
sudo systemctl enable face-tracking-arm.service

echo ""
echo "✅ 部署完成！"
echo ""
echo "📋 下一步操作："
echo "1. 重启树莓派: sudo reboot"
echo "2. 连接摄像头到USB 3.0接口"
echo "3. 连接舵机到第一个6路总线接口"
echo "4. 运行检测脚本: ./check_hardware.sh"
echo "5. 启动系统: ./start_system.sh"
echo ""
echo "🔧 手动运行命令："
echo "source /home/plutoguo/arm_env/bin/activate"
echo "python3 face_tracking_arm.py"