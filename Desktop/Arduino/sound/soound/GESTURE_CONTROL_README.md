# 🤖 智能手势控制系统

基于深度学习的高精度手势识别系统，支持Arduino机械手控制

## ✨ 主要特点

### 1. **高精度手势识别**
- 使用MediaPipe和深度学习模型
- 双重识别机制：神经网络 + 规则基础
- 手势历史平滑，减少误识别
- 实时准确度显示

### 2. **数字6的两种模式**
- **普通模式（点击"6"）**：显示电话手势（大拇指和小拇指伸出）
- **旋转模式（点击"6️⃣"）**：显示电话手势并快速旋转手腕

### 3. **多种控制方式**
- Web界面按钮控制
- 实时摄像头手势识别
- WebSocket实时通信
- 模仿模式支持

## 🛠 系统架构

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────┐
│   Web界面       │────▶│  控制服务器      │────▶│  Arduino    │
│ (HTML/JS)       │◀────│  (Python)        │◀────│  机械手     │
└─────────────────┘     └──────────────────┘     └─────────────┘
                               ▲
                               │
                        ┌──────────────┐
                        │  摄像头识别  │
                        │  (OpenCV)    │
                        └──────────────┘
```

## 📦 安装要求

### 硬件要求
- Arduino开发板（已上传hand_control.ino）
- 6个舵机（5个手指 + 1个手腕）
- USB摄像头
- 连接线材

### 软件要求
- Python 3.8+
- Arduino IDE（用于上传代码）
- Chrome/Firefox/Safari浏览器

## 🚀 快速开始

### 1. 上传Arduino代码
```bash
# 使用Arduino IDE打开hand_control.ino
# 选择正确的板型和端口
# 点击上传
```

### 2. 安装Python依赖
```bash
# 创建虚拟环境（推荐）
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

### 3. 启动系统
```bash
# 方法1：使用启动脚本
chmod +x start_gesture_system.sh
./start_gesture_system.sh

# 方法2：直接运行Python
python3 gesture_control_server.py
```

### 4. 访问Web界面
打开浏览器访问：http://localhost:8080

## 📖 使用说明

### Web界面功能

#### 手势控制面板
- **数字按钮（0-10）**：点击发送对应手势命令
- **普通6按钮**：显示数字6手势（电话手势）
- **旋转6按钮（6️⃣）**：显示数字6并快速旋转手腕

#### 系统控制面板
- **系统状态**：显示连接状态
- **识别准确度**：实时显示识别置信度
- **当前手势**：显示当前执行的手势
- **FPS**：显示处理帧率

#### 模式选择
- **识别模式**：自动识别手势
- **模仿模式**：直接控制每个手指

### 摄像头手势识别

1. 点击"启动摄像头"按钮
2. 将手放在摄像头前
3. 做出手势，系统会自动识别并控制机械手
4. 识别准确度会实时显示

### 键盘快捷键（调试模式）

在运行hand_gesture_recognition.py时：
- `q`：退出
- `6`：切换数字6为普通模式
- `r`：切换数字6为旋转模式
- `m`：切换到模仿模式
- `g`：切换到手势识别模式

## 🎯 手势定义

| 手势 | 描述 | 表情 |
|------|------|------|
| 0 | 握拳 | ✊ |
| 1 | 食指 | ☝️ |
| 2 | 剪刀手（食指+中指） | ✌️ |
| 3 | 三指（食指+中指+无名指） | 👌 |
| 4 | 四指（除大拇指） | 🖐 |
| 5 | 五指张开 | ✋ |
| 6 | 电话手势（大拇指+小拇指） | 🤙 |
| 6R | 电话手势+旋转手腕 | 6️⃣ |
| 7 | 三指捏合 | 🤏 |
| 8 | 手枪手势（大拇指+食指） | 🔫 |
| 9 | 钩状食指 | 🪝 |
| 10 | 中国10（握拳） | 👊 |

## 🔧 高级配置

### 调整识别参数

编辑 `hand_gesture_recognition.py`：

```python
# MediaPipe配置
self.hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.7,  # 降低以提高灵敏度
    min_tracking_confidence=0.5
)

# 手势历史平滑
self.history_size = 5  # 增加以获得更稳定的识别
```

### 修改Arduino端口

编辑 `gesture_control_server.py`：

```python
# 手动指定端口
arduino_controller = ArduinoController('/dev/cu.usbmodem14201')
```

### 训练自定义模型

收集训练数据：

```python
# 在hand_gesture_recognition.py中启用训练模式
collector = TrainingDataCollector()
# 收集样本
collector.collect_sample(frame, gesture_label)
# 保存数据
collector.save_metadata()
```

## 🐛 故障排除

### 1. Arduino无法连接
- 检查USB连接
- 确认正确的端口：`ls /dev/cu.usbmodem*`
- 检查波特率设置（9600）

### 2. 摄像头无法启动
- 检查摄像头权限
- 确认摄像头未被其他程序占用
- 尝试更换摄像头索引：`cv2.VideoCapture(1)`

### 3. 手势识别不准确
- 确保良好的光照条件
- 手部完全在摄像头视野内
- 调整识别置信度阈值
- 收集更多训练数据

### 4. Web界面无法访问
- 检查端口8080是否被占用
- 确认防火墙设置
- 尝试使用localhost替代127.0.0.1

## 📊 性能优化

### 提升识别准确度

1. **收集训练数据**
   - 在不同光照条件下收集
   - 多个角度和距离
   - 不同的手部大小

2. **优化模型**
   - 增加神经网络层数
   - 调整学习率
   - 使用更多训练轮次

3. **环境优化**
   - 使用纯色背景
   - 保持稳定光源
   - 避免反光和阴影

### 降低延迟

1. **硬件加速**
   - 使用GPU进行推理
   - 优化图像分辨率

2. **代码优化**
   - 减少不必要的图像处理
   - 使用多线程/异步处理
   - 优化串口通信速度

## 📝 API文档

### REST API

#### 获取状态
```
GET /api/status
返回：{
    "connected": true,
    "camera_running": false,
    "current_gesture": "1",
    "accuracy": 0.95,
    "fps": 30.0
}
```

#### 发送手势
```
POST /api/gesture
Body: {"gesture": "6"}
返回：{"success": true, "gesture": "6"}
```

### WebSocket API

连接：`ws://localhost:8765`

#### 发送手势
```json
{
    "type": "gesture",
    "gesture": "6R"
}
```

#### 接收状态
```json
{
    "type": "status",
    "status": "已连接",
    "fps": 30.0
}
```

## 🤝 贡献指南

欢迎贡献代码！请：
1. Fork项目
2. 创建特性分支
3. 提交更改
4. 推送到分支
5. 创建Pull Request

## 📄 许可证

MIT License - 自由使用和修改

## 🙏 致谢

- MediaPipe团队提供的手部检测模型
- OpenCV社区
- Arduino社区

## 📞 联系支持

如有问题，请创建Issue或联系开发者。

---

**享受您的智能手势控制系统！** 🎉
