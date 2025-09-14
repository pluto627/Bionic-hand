# 🤖 树莓派面部追踪机械臂系统

[![Python](https://img.shields.io/badge/Python-3.7+-blue.svg)](https://www.python.org/)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.5+-green.svg)](https://opencv.org/)
[![MediaPipe](https://img.shields.io/badge/MediaPipe-0.8+-orange.svg)](https://mediapipe.dev/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

一个基于树莓派4B的智能6自由度机械臂系统，能够实时检测和追踪人脸，并控制机械臂跟随人脸转动。系统集成了计算机视觉、串口通信和舵机控制技术。

## ✨ 主要功能

- 🎯 **实时面部检测**：使用MediaPipe和OpenCV实现高精度面部检测
- 🔄 **智能追踪**：机械臂平滑跟随人脸转动，支持水平和垂直追踪
- 🎛️ **6自由度控制**：支持底座、肩部、肘部、腕部俯仰/翻滚、夹持器控制
- 🖥️ **Web界面**：提供现代化的Web控制界面
- ⚡ **实时响应**：50ms更新频率，确保流畅的追踪体验
- 🛡️ **安全保护**：包含紧急停止和角度限制功能
- 📱 **自适应显示**：支持有/无显示器环境运行

## 🏗️ 系统架构

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   摄像头模块     │    │   面部检测模块   │    │   舵机控制模块   │
│  (OpenCV)      │───▶│  (MediaPipe)    │───▶│  (Serial)      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────────────────────────────────────────────────────┐
│                    主控制程序                                    │
│              (face_tracking_arm.py)                            │
└─────────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────┐    ┌─────────────────┐
│   Web控制界面    │    │   日志记录系统   │
│  (HTML/CSS/JS)  │    │   (实时监控)    │
└─────────────────┘    └─────────────────┘
```

## 🔧 硬件要求

### 核心硬件
- **树莓派4B** (推荐8GB版本)
- **6自由度机械臂** (总线舵机)
- **舵机扩展板** (支持6路总线舵机接口)
- **USB摄像头** 或 **树莓派摄像头模块**
- **电源供应** (舵机需要独立供电 4.8-8.4V)

### 舵机配置
| 舵机名称 | ID | 功能描述 | 角度范围 |
|---------|----|---------|---------| 
| 底座旋转 | 001 | 水平转动 | ±135° |
| 肩关节 | 002 | 垂直俯仰 | ±135° |
| 肘关节 | 003 | 第三个机械臂 | ±135° |
| 腕俯仰 | 004 | 腕部俯仰 | ±135° |
| 腕翻滚 | 005 | 腕部翻滚 | ±135° |
| 夹持器 | 006 | 抓取控制 | ±135° |

## 📦 软件安装

### 1. 系统更新
```bash
sudo apt update && sudo apt upgrade -y
```

### 2. 安装Python依赖
```bash
# 安装系统依赖
sudo apt install python3-pip python3-opencv python3-serial -y

# 安装Python包
pip3 install -r requirements.txt
```

### 3. 配置串口通信
```bash
# 编辑配置文件
sudo nano /boot/config.txt

# 添加以下配置
enable_uart=1
dtoverlay=pi3-disable-bt

# 编辑启动参数
sudo nano /boot/cmdline.txt
# 删除 console=serial0,115200 部分（如果存在）

# 重启系统
sudo reboot
```

### 4. 验证安装
```bash
# 检查串口设备
ls -l /dev/tty*

# 测试摄像头
sudo apt install fswebcam
fswebcam test.jpg
```

## 🚀 快速开始

### 1. 克隆项目
```bash
git clone https://github.com/pluto627/Bionic-hand.git
cd Bionic-hand
```

### 2. 配置舵机ID
在使用前，需要为每个舵机分配唯一ID：

**方法1：使用PC端调试软件**
1. 将舵机逐个连接到调试板
2. 使用厂商提供的调试软件修改ID
3. 按照上表设置舵机ID

**方法2：使用Python脚本**
```python
from servo_controller import ServoController
import time

controller = ServoController()
# 示例：将默认ID 000 改为 001
controller.send_command("#000PID001!")
```

### 3. 运行系统
```bash
# 启动面部追踪系统
python3 face_tracking_arm.py

# 或者使用启动脚本
chmod +x run.sh
./run.sh
```

### 4. 操作说明
- 系统启动后会自动初始化舵机（第三个机械臂转90度）
- 将脸移动到摄像头前，机械臂会跟随转动
- 按 `q` 键关闭摄像头窗口
- 按 `Ctrl+C` 安全退出程序

## 📁 项目结构

```
Bionic-hand/
├── 📄 README.md                    # 项目说明文档
├── 📄 requirements.txt             # Python依赖包
├── 📄 安装和使用说明.md            # 详细安装指南
├── 🐍 face_tracking_arm.py         # 主控制程序
├── 🐍 servo_controller.py          # 舵机控制模块
├── 🐍 face_tracker.py              # 面部检测模块
├── 🌐 web_interface.html           # Web控制界面
├── 🔧 check_hardware.sh            # 硬件检查脚本
├── 🚀 deploy_to_raspberry.sh       # 部署脚本
├── 🏃 run.sh                       # 启动脚本
├── 📊 test_servo_mock.py           # 舵机测试脚本
├── 📋 test_requirements.txt        # 测试环境依赖
├── 📁 test_venv/                   # 测试虚拟环境
└── 📚 文档/
    ├── 1、总线舵机介绍-V1.0.pdf
    └── 1.13、机械臂控制学习-V1.0-250622.pdf
```

## ⚙️ 配置说明

### 舵机控制配置 (`servo_controller.py`)
```python
# 串口配置
port = '/dev/ttyAMA0'    # 树莓派串口
baudrate = 115200        # 波特率

# PWM参数
CENTER_PWM = 1500        # 中间位置PWM值
MIN_PWM = 500           # 最小PWM值
MAX_PWM = 2500          # 最大PWM值
```

### 面部追踪配置 (`face_tracker.py`)
```python
# 摄像头配置
camera_id = 0            # USB摄像头ID
frame_width = 640        # 图像宽度
frame_height = 480       # 图像高度

# 追踪参数
min_detection_confidence = 0.5  # 检测置信度
alpha = 0.7                     # 平滑系数
```

### 系统主配置 (`face_tracking_arm.py`)
```python
# 更新频率
update_interval = 0.05          # 50ms更新一次
face_lost_timeout = 2.0         # 面部丢失超时时间

# 角度限制
base_angle_limit = 45           # 底座角度限制 ±45°
shoulder_angle_limit = 30       # 肩部角度限制 ±30°
```

## 🎮 Web控制界面

系统提供了现代化的Web控制界面，支持：

- 📊 **实时状态监控**：显示面部检测状态、舵机角度等
- 🎛️ **手动舵机控制**：通过滑块精确控制每个舵机
- 🎮 **系统控制**：启动/停止系统、紧急停止、复位等
- 📹 **摄像头预览**：实时显示摄像头画面
- 📋 **系统日志**：实时显示系统运行日志

访问方式：
```bash
# 在浏览器中打开
file:///path/to/Bionic-hand/web_interface.html
```

## 🔧 故障排除

### 串口通信问题
```bash
# 检查串口设备
ls -l /dev/tty*

# 测试串口权限
sudo chmod 666 /dev/ttyAMA0

# 检查串口配置
sudo raspi-config
# Advanced Options -> Serial -> Disable login shell, Enable hardware
```

### 摄像头问题
```bash
# 检查USB摄像头
lsusb

# 测试摄像头
sudo apt install fswebcam
fswebcam test.jpg

# 树莓派摄像头启用
sudo raspi-config
# Interface Options -> Camera -> Enable
```

### 舵机不响应
- 检查电源供应（舵机需要独立供电）
- 确认舵机ID设置正确
- 检查串口连接和波特率
- 使用万用表测试信号线

### 面部检测不准确
- 改善光照条件
- 调整摄像头角度
- 修改检测置信度阈值
- 检查MediaPipe版本兼容性

## 🎯 性能优化

### 追踪灵敏度调节
```python
# 降低灵敏度（更稳定）
base_angle = -offset_x * 0.1   # 原值0.15
shoulder_angle = -offset_y * 0.08  # 原值0.1

# 提高灵敏度（更响应）  
base_angle = -offset_x * 0.2
shoulder_angle = -offset_y * 0.15
```

### 角度限制调节
```python
# 更大的运动范围
base_angle = max(-60, min(60, base_angle))  # ±60°
shoulder_angle = max(-45, min(45, shoulder_angle))  # ±45°

# 更小的运动范围（更安全）
base_angle = max(-30, min(30, base_angle))  # ±30°
shoulder_angle = max(-20, min(20, shoulder_angle))  # ±20°
```

## 🛡️ 安全注意事项

1. **电源安全**：确保舵机有稳定的独立电源供应
2. **运动范围**：设置合适的角度限制，避免机械碰撞
3. **紧急停止**：程序包含紧急停止功能，出现异常时立即停止
4. **定期检查**：定期检查机械连接和电线连接
5. **操作距离**：保持安全操作距离，避免意外伤害

## 📈 系统特性

- **高精度追踪**：基于MediaPipe的面部检测，检测精度高
- **平滑运动**：采用平滑滤波算法，避免机械臂抖动
- **实时响应**：50ms更新频率，确保流畅的追踪体验
- **自适应显示**：自动检测显示环境，支持无头运行
- **模块化设计**：代码结构清晰，易于扩展和维护
- **跨平台兼容**：支持不同版本的树莓派和摄像头

## 🤝 贡献指南

欢迎贡献代码！请遵循以下步骤：

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 📞 技术支持

如有问题，请参考：
1. 📚 技术文档：`1、总线舵机介绍-V1.0.pdf`
2. 📖 学习文档：`1.13、机械臂控制学习-V1.0-250622.pdf`
3. 🔧 检查硬件连接和配置
4. 📋 查看系统日志和错误信息

## 🙏 致谢

- [OpenCV](https://opencv.org/) - 计算机视觉库
- [MediaPipe](https://mediapipe.dev/) - 机器学习框架
- [PySerial](https://pyserial.readthedocs.io/) - 串口通信库
- [树莓派基金会](https://www.raspberrypi.org/) - 硬件平台

---

⭐ 如果这个项目对您有帮助，请给它一个星标！

🔗 **GitHub**: [https://github.com/pluto627/Bionic-hand](https://github.com/pluto627/Bionic-hand)
