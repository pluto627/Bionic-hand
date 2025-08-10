# 🚀 快速开始指南

## 第一步：准备环境

### 1. 安装Python依赖
```bash
# 创建并激活虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装所有依赖
pip install --upgrade pip
pip install -r requirements.txt
```

### 2. 测试环境是否正确
```bash
python3 test_system.py
```

## 第二步：上传Arduino代码

### 方法A：使用Arduino IDE（推荐新手）
1. 打开Arduino IDE
2. 打开文件：`hand_control.ino`
3. 选择菜单：工具 > 开发板 > Arduino Uno（或您的开发板型号）
4. 选择菜单：工具 > 端口 > /dev/cu.usbmodem...（您的Arduino端口）
5. 点击上传按钮（→）

### 方法B：使用命令行脚本
```bash
./arduino_upload.sh
```

## 第三步：启动GUI控制界面

```bash
./start_gui.sh
```

或者直接运行Python程序：
```bash
python3 hand_control_gui.py
```

## 🎮 使用方法

### 1. 手动控制
- 点击界面上的数字按钮（0-10）
- 或在输入框输入数字后按回车

### 2. 语音控制
- 点击"启动语音识别"
- 对麦克风说出数字（支持中文：零、一、二...十）

### 3. 视频手势控制
- 点击"启动摄像头"
- 将手放在摄像头前做出数字手势
- 系统会实时识别并控制机械手

## ⚠️ 常见问题

### Q: 找不到Arduino设备？
A: 
- 确保Arduino已通过USB连接
- 检查系统偏好设置 > 安全性与隐私 > 隐私 > 开发者工具，允许终端访问

### Q: 摄像头无法启动？
A: 
- 在系统偏好设置中授予摄像头权限
- 关闭其他使用摄像头的应用（如Zoom、Teams等）

### Q: 语音识别不工作？
A: 
- 确保有网络连接（语音识别需要联网）
- 在系统偏好设置中授予麦克风权限
- 如果PyAudio安装失败，请尝试：
  ```bash
  brew install portaudio
  pip install pyaudio
  ```

### Q: 手势识别不准确？
A: 
- 确保光线充足
- 手与摄像头保持30-50cm距离
- 背景尽量简洁，避免干扰
- 手势保持稳定1秒以上

## 📞 需要帮助？
如果遇到其他问题，请查看完整文档：`README_CN.md`