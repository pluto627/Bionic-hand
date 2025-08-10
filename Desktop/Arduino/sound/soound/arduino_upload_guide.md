# Arduino Nano 代码上传指南 🔧

## 问题诊断
✅ Python程序正常工作
✅ 串口连接正常 (/dev/cu.usbserial-A5069RR4)
❌ Arduino没有响应（代码未上传）

## 立即上传代码的步骤

### 1️⃣ 打开Arduino IDE

### 2️⃣ 打开代码文件
- 文件 → 打开 → 选择 `hand_control.ino`

### 3️⃣ 关键设置（最重要！）
在"工具"菜单中设置：

| 设置项 | 正确选择 |
|--------|----------|
| **开发板** | Arduino Nano |
| **处理器** | **ATmega328P (Old Bootloader)** ⚠️ |
| **端口** | /dev/cu.usbserial-A5069RR4 |
| **程序员** | AVRISP mkII |

### 4️⃣ 上传代码
- 点击"→"上传按钮（或按 Cmd+U）
- 等待显示"上传成功"

## 常见问题解决

### 如果出现 "avrdude: stk500_recv()" 错误：

#### 方法1：切换处理器类型
- 如果选了 "ATmega328P (Old Bootloader)" 失败
- 尝试切换到 "ATmega328P" （新版本）

#### 方法2：手动复位
1. 按住Nano板上的RESET按钮
2. 点击上传
3. 看到"Uploading..."时立即松开RESET

#### 方法3：降低上传速度
- 工具 → Upload Speed → 57600

## 验证上传成功

上传成功后，打开串口监视器：
- 工具 → 串口监视器（或 Cmd+Shift+M）
- 波特率：9600
- 应该看到：`Hand Control Ready!`

然后输入数字测试：
- 输入 `1` → 食指伸出
- 输入 `5` → 五指张开
- 输入 `0` → 握拳

## 快速测试命令

上传成功后，在终端运行：
```bash
/usr/bin/python3 test_arduino.py
```

应该看到Arduino的响应消息。