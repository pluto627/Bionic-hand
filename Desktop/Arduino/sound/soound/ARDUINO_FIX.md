# Arduino Nano 上传问题解决方案

## 错误信息分析
您遇到的 `avrdude: stk500_recv(): programmer is not responding` 错误是Arduino Nano常见的上传问题。

## 解决步骤

### 1. 在Arduino IDE中正确配置

#### 板型选择
- 工具 → 开发板 → Arduino AVR Boards → **Arduino Nano**

#### 处理器选择（重要！）
- 工具 → 处理器 → 选择正确的处理器：
  - 如果是新版Nano（2018年后）：选择 **ATmega328P**
  - 如果是老版Nano：选择 **ATmega328P (Old Bootloader)**
  
**提示**：如果不确定，先尝试 "Old Bootloader" 选项，这是最常见的问题原因。

#### 端口选择
- 工具 → 端口 → 选择显示为 `/dev/cu.usbserial-XXXXX` 的端口
- 从您的输出看，应该选择：`/dev/cu.usbserial-A5069RR4`

### 2. 上传设置
- 工具 → 程序员 → **AVRISP mkII**（默认）
- 工具 → 上传速度 → **57600**（对于Old Bootloader）或 **115200**（对于新版）

### 3. 正确的上传步骤

1. **断开Python程序**（确保串口没有被占用）
2. 在Arduino IDE中打开 `hand_control.ino`
3. 按照上述设置配置
4. 点击"上传"按钮（或使用快捷键 Cmd+U）

### 4. 如果仍然失败，尝试以下方法：

#### 方法A：手动重置
1. 按住Nano板上的RESET按钮
2. 点击Arduino IDE的上传按钮
3. 等待出现"Uploading..."字样
4. 立即松开RESET按钮

#### 方法B：更换USB线
- 使用质量好的USB数据线（不是充电线）
- 尽量使用短一些的USB线

#### 方法C：驱动问题
如果使用的是CH340芯片的Nano克隆板，需要安装驱动：
```bash
# 下载并安装CH340驱动
brew install --cask wch-ch34x-usb-serial-driver
# 安装后需要重启Mac
```

### 5. 验证连接

上传成功后，打开串口监视器（工具 → 串口监视器）：
- 波特率设置为：9600
- 应该看到："Hand Control Ready!"

## 快速检查清单

- [ ] 选择了正确的板型：Arduino Nano
- [ ] 选择了正确的处理器：ATmega328P (Old Bootloader)
- [ ] 选择了正确的端口：/dev/cu.usbserial-A5069RR4
- [ ] Python程序没有占用串口
- [ ] 使用的是数据线而不是充电线
- [ ] 如果是克隆板，已安装相应驱动

## 测试上传是否成功

上传成功后，在终端运行：
```bash
# 测试串口通信
screen /dev/cu.usbserial-A5069RR4 9600
```
输入数字1，应该看到 "Gesture: 1 (Index)" 的响应。
按 Ctrl+A 然后 K 退出screen。