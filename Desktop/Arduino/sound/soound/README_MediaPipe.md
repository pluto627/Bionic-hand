# MediaPipe手势识别系统 - 机械手控制

基于MediaPipe深度学习算法的高精度手势识别系统，用于控制Arduino机械手。

## 🚀 功能特点

- **高精度手部检测**: 基于MediaPipe的21个手部关键点精确定位
- **左右手识别**: 自动区分左手和右手
- **实时手势识别**: 支持0-5数字手势的实时识别
- **手指计数**: 精确计算伸出的手指数量
- **Arduino集成**: 与你的机械手完美集成
- **语音控制**: 支持语音命令控制（备用方案）
- **高性能**: 实时处理，高FPS

## 📋 系统要求

- Python 3.7+
- macOS/Linux/Windows
- 摄像头
- Arduino机械手（可选）

## 🛠️ 安装步骤

### 1. 克隆或下载项目
```bash
cd /path/to/your/project
```

### 2. 安装依赖
```bash
# 方法1: 使用安装脚本（推荐）
chmod +x install_dependencies.sh
./install_dependencies.sh

# 方法2: 手动安装
pip3 install -r requirements.txt
```

### 3. 安装PyAudio（如果遇到问题）
```bash
# macOS
brew install portaudio
pip3 install pyaudio

# Ubuntu/Debian
sudo apt-get install portaudio19-dev
pip3 install pyaudio

# Windows
# 下载预编译的wheel文件
```

## 🎯 使用方法

### 1. 测试MediaPipe手势识别
```bash
python3 test_mediapipe.py
```
这将启动摄像头测试，显示手部检测结果。

### 2. 运行主控制系统
```bash
python3 main_control.py
```
选择手势控制模式，系统将：
- 启动摄像头
- 实时检测手部
- 识别手势
- 发送命令到Arduino

### 3. 手势说明
| 手势 | 手指数量 | 描述 |
|------|----------|------|
| 0    | 0        | 握拳 |
| 1    | 1        | 伸出食指 |
| 2    | 2        | 剪刀手（食指+中指） |
| 3    | 3        | 三指（食指+中指+无名指） |
| 4    | 4        | 四指（除拇指外） |
| 5    | 5        | 五指张开 |

## 🎮 控制说明

### 手势控制模式
- **'q'**: 退出手势控制
- **'v'**: 切换到语音控制
- **'s'**: 保存当前帧截图

### 语音控制模式
- 说出数字0-9
- 支持中文和英文
- 按Ctrl+C退出

## 🔧 配置说明

### Arduino端口配置
在`main_control.py`中修改Arduino端口：
```python
# 查找可用的Arduino端口
ports = glob.glob('/dev/cu.usbmodem*') + glob.glob('/dev/cu.usbserial*') + glob.glob('/dev/ttyUSB*') + glob.glob('COM*')
```

### 摄像头配置
```python
# 设置摄像头分辨率
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
```

### MediaPipe参数调整
```python
self.hands = self.mp_hands.Hands(
    model_complexity=1,           # 模型复杂度 (0, 1)
    min_detection_confidence=0.7, # 检测置信度阈值
    min_tracking_confidence=0.5,  # 跟踪置信度阈值
    max_num_hands=2               # 最大检测手数
)
```

## 📊 性能优化

### 提高FPS
1. 降低摄像头分辨率
2. 减少MediaPipe模型复杂度
3. 调整置信度阈值

### 提高识别精度
1. 确保良好的光照条件
2. 手部在摄像头视野中心
3. 避免快速移动
4. 调整手势平滑参数

## 🐛 故障排除

### 常见问题

1. **摄像头无法打开**
   - 检查摄像头权限
   - 确认摄像头未被其他程序占用

2. **MediaPipe安装失败**
   - 升级pip: `pip3 install --upgrade pip`
   - 检查Python版本兼容性

3. **Arduino连接失败**
   - 检查串口权限
   - 确认Arduino已上传代码
   - 检查波特率设置

4. **手势识别不准确**
   - 调整光照条件
   - 确保手部清晰可见
   - 调整置信度阈值

### 调试模式
运行测试脚本查看详细信息：
```bash
python3 test_mediapipe.py
```

## 📁 文件结构

```
.
├── main_control.py           # 主控制系统
├── test_mediapipe.py         # MediaPipe测试脚本
├── hand_control.ino          # Arduino机械手代码
├── requirements.txt          # Python依赖
├── install_dependencies.sh   # 安装脚本
├── README_MediaPipe.md       # 本文档
└── start.sh                  # 启动脚本
```

## 🔗 相关链接

- [CSDN原文](https://blog.csdn.net/qq_42589613/article/details/131652619)
- [MediaPipe官方文档](https://mediapipe.dev/)
- [OpenCV官方文档](https://opencv.org/)

## 🤝 贡献

欢迎提交Issue和Pull Request来改进这个项目！

## 📄 许可证

本项目基于MIT许可证开源。

## 🙏 致谢

感谢CSDN博主"阿旭算法与机器学习"提供的原始思路和代码参考。

---

**注意**: 首次运行可能需要下载MediaPipe模型文件，请确保网络连接正常。
