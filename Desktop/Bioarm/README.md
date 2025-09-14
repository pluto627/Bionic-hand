# 树莓派机械臂人脸追踪系统

## 项目简介

这是一个基于树莓派4B的6自由度机械臂人脸追踪系统。系统使用OpenCV进行人脸检测，通过总线舵机控制机械臂实现实时人脸追踪。

### 主要功能

- 🎯 **实时人脸追踪**: 使用摄像头检测人脸并控制机械臂跟随
- 🔧 **平滑控制**: 集成多种滤波算法，减少舵机抖动
- 🛡️ **安全保护**: 角度限位、速度限制、紧急停止等安全功能
- 📊 **多种运行模式**: 追踪模式、演示模式、校准模式

## 硬件要求

- 树莓派4B (8GB RAM)
- 6自由度机械臂（总线舵机）
- USB摄像头或树莓派摄像头
- 舵机扩展板

## 软件依赖

- Python 3.7+
- OpenCV 4.8+
- NumPy
- RPi.GPIO
- PySerial

## 快速开始

### 1. 安装依赖

```bash
pip3 install -r requirements.txt
```

### 2. 运行程序

#### 方式一：使用启动脚本（推荐）

```bash
# 默认追踪模式
./start.sh

# 演示模式
./start.sh --mode demo

# 校准模式
./start.sh --mode calibrate

# 无预览窗口
./start.sh --no-preview
```

#### 方式二：直接运行Python

```bash
# 追踪模式
python3 main.py --mode track

# 指定摄像头和串口
python3 main.py --camera 0 --port /dev/ttyS0
```

### 3. 安装为系统服务（可选）

```bash
# 安装服务
sudo ./install_service.sh install

# 启动服务
sudo systemctl start bioarm-tracker

# 查看状态
sudo systemctl status bioarm-tracker

# 查看日志
sudo journalctl -u bioarm-tracker -f
```

## 文件说明

### 核心模块

- `main.py` - 主控制程序
- `face_tracker.py` - 人脸检测和追踪模块
- `servo_controller.py` - 舵机控制模块
- `smooth_controller.py` - 平滑控制算法
- `safety_manager.py` - 安全管理模块

### 脚本文件

- `start.sh` - 启动脚本
- `install_service.sh` - 服务安装脚本
- `bioarm-tracker.service` - systemd服务配置

### 文档

- `requirements.txt` - Python依赖列表
- `README.md` - 本文档

## 运行模式

### 追踪模式 (track)
默认模式，启动人脸追踪功能。第3个舵机会自动跟随检测到的人脸。

### 演示模式 (demo)
展示机械臂的基本动作，用于测试舵机是否正常工作。

### 校准模式 (calibrate)
手动控制舵机角度，用于调整和校准舵机参数。

键盘控制：
- `a/d` - 左/右移动
- `r` - 复位到90度
- `q` - 退出校准

## 配置说明

### 舵机配置

在 `servo_controller.py` 中配置舵机映射：

```python
self.servo_mapping = {
    1: ('bus', 1),    # 第1个舵机: 总线舵机ID 1
    2: ('bus', 2),    # 第2个舵机: 总线舵机ID 2
    3: ('bus', 3),    # 第3个舵机: 总线舵机ID 3（人脸追踪）
    4: ('bus', 4),    # 第4个舵机: 总线舵机ID 4
    5: ('bus', 5),    # 第5个舵机: 总线舵机ID 5
    6: ('bus', 6),    # 第6个舵机: 总线舵机ID 6
}
```

### 安全限位

在 `safety_manager.py` 中配置各舵机的安全限位：

```python
DEFAULT_SERVO_LIMITS = {
    3: ServoLimits(3, 30, 150, 60, 80, 90),  # 第3关节限位
    # ... 其他舵机配置
}
```

### 平滑控制参数

在 `main.py` 中调整平滑控制参数：

```python
self.smooth_controller.dead_zone = 3.0   # 死区（度）
self.smooth_controller.max_speed = 45.0  # 最大速度（度/秒）
```

## 故障排除

### 摄像头无法打开

1. 检查摄像头连接
2. 确认摄像头设备存在：`ls /dev/video*`
3. 添加用户到video组：`sudo usermod -a -G video $USER`

### 舵机不动作

1. 检查串口连接
2. 确认串口设备：`ls /dev/tty*`
3. 检查串口权限：`sudo usermod -a -G dialout $USER`
4. 验证波特率设置（默认115200）

### 人脸检测不准确

1. 调整摄像头分辨率
2. 确保光线充足
3. 调整PID参数
4. 检查OpenCV版本

## 安全注意事项

⚠️ **使用前请注意**：

1. 确保机械臂周围有足够的活动空间
2. 首次运行建议使用演示模式测试
3. 设置合理的角度限位避免机械损坏
4. 紧急情况下按 `Ctrl+C` 停止程序

## 性能优化

### 降低CPU使用率

1. 减小摄像头分辨率
2. 增加更新间隔
3. 使用 `--no-preview` 禁用预览

### 提高追踪精度

1. 调整PID参数
2. 选择合适的滤波算法
3. 优化死区设置

## 开发说明

### 添加新的滤波算法

在 `smooth_controller.py` 中实现新的滤波器类：

```python
class MyFilter:
    def update(self, measurement: float) -> float:
        # 实现滤波逻辑
        return filtered_value
```

### 扩展舵机控制

修改 `servo_controller.py` 添加新的控制方式。

## 许可证

MIT License

## 作者

Pluto Guo

## 更新日志

### v1.0.0 (2025-09-14)
- 初始版本发布
- 实现基本人脸追踪功能
- 添加平滑控制算法
- 集成安全管理模块

## 联系方式

如有问题或建议，请提交Issue或联系作者。









