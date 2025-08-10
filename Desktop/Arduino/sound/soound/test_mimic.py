#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试实时模仿模式
"""

import serial
import serial.tools.list_ports
import time

def test_mimic():
    """测试实时模仿命令"""
    print("=" * 50)
    print("实时模仿模式测试")
    print("=" * 50)
    
    # 查找Arduino
    ports = serial.tools.list_ports.comports()
    arduino_port = None
    
    for port in ports:
        if 'usbserial' in port.device or 'usbmodem' in port.device:
            arduino_port = port.device
            break
    
    if not arduino_port:
        print("未找到Arduino设备")
        return
    
    print(f"连接到Arduino: {arduino_port}")
    arduino = serial.Serial(arduino_port, 9600, timeout=1)
    time.sleep(2)
    
    print("\n测试序列：")
    
    # 测试1：所有手指闭合
    print("\n1. 所有手指闭合（握拳）")
    arduino.write(b"M:0,0,0,0,0,90\n")
    time.sleep(2)
    
    # 测试2：只有食指张开
    print("2. 只有食指张开")
    arduino.write(b"M:0,0,0,1,0,90\n")
    time.sleep(2)
    
    # 测试3：剪刀手
    print("3. 剪刀手（食指+中指）")
    arduino.write(b"M:0,0,1,1,0,90\n")
    time.sleep(2)
    
    # 测试4：五指全开
    print("4. 五指全开")
    arduino.write(b"M:1,1,1,1,1,90\n")
    time.sleep(2)
    
    # 测试5：电话手势
    print("5. 电话手势（大拇指+小拇指）")
    arduino.write(b"M:1,0,0,0,1,90\n")
    time.sleep(2)
    
    # 测试6：手腕旋转
    print("6. 手腕旋转测试")
    for angle in [30, 90, 150, 90]:
        print(f"   手腕角度: {angle}度")
        arduino.write(f"M:1,1,1,1,1,{angle}\n".encode())
        time.sleep(1)
    
    # 测试7：动态变化
    print("\n7. 动态手指变化（波浪效果）")
    patterns = [
        "M:1,0,0,0,0,90",  # 小拇指
        "M:0,1,0,0,0,90",  # 无名指
        "M:0,0,1,0,0,90",  # 中指
        "M:0,0,0,1,0,90",  # 食指
        "M:0,0,0,0,1,90",  # 大拇指
        "M:0,0,0,1,0,90",  # 食指
        "M:0,0,1,0,0,90",  # 中指
        "M:0,1,0,0,0,90",  # 无名指
        "M:1,0,0,0,0,90",  # 小拇指
    ]
    
    for pattern in patterns:
        arduino.write(f"{pattern}\n".encode())
        time.sleep(0.5)
    
    # 结束：回到自然状态
    print("\n8. 回到自然状态")
    arduino.write(b"M:1,1,1,1,1,90\n")
    
    arduino.close()
    print("\n测试完成！")
    
    print("\n说明：")
    print("M:小指,无名指,中指,食指,大拇指,手腕")
    print("1 = 张开, 0 = 闭合")
    print("手腕角度: 0-180度 (90度为中心)")

if __name__ == "__main__":
    test_mimic()