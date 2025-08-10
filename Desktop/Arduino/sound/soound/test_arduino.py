#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Arduino连接测试程序"""

import serial
import time
import sys

def test_arduino():
    print("=" * 50)
    print("Arduino连接测试")
    print("=" * 50)
    
    port = "/dev/cu.usbserial-A5069RR4"
    
    try:
        # 连接Arduino
        print(f"\n1. 连接到 {port}...")
        arduino = serial.Serial(port, 9600, timeout=1)
        time.sleep(2)  # 等待Arduino重启
        print("   ✓ 连接成功")
        
        # 清空缓冲区
        arduino.reset_input_buffer()
        arduino.reset_output_buffer()
        
        # 读取Arduino的启动消息
        print("\n2. 读取Arduino消息...")
        start_time = time.time()
        while time.time() - start_time < 3:
            if arduino.in_waiting > 0:
                msg = arduino.readline().decode('utf-8').strip()
                if msg:
                    print(f"   Arduino说: {msg}")
        
        # 发送测试命令
        print("\n3. 发送测试命令...")
        test_commands = [
            ('5', '张开手掌'),
            ('0', '握拳'),
            ('2', '剪刀手'),
            ('1', '食指'),
        ]
        
        for cmd, desc in test_commands:
            print(f"\n   发送 '{cmd}' ({desc})...")
            arduino.write(cmd.encode())
            time.sleep(0.5)
            
            # 读取响应
            while arduino.in_waiting > 0:
                response = arduino.readline().decode('utf-8').strip()
                if response:
                    print(f"   Arduino响应: {response}")
            
            time.sleep(2)  # 等待手势完成
        
        print("\n4. 测试直接串口写入...")
        print("   请输入数字0-9测试，输入q退出")
        
        while True:
            cmd = input("   > ").strip()
            if cmd.lower() == 'q':
                break
            if cmd in '0123456789':
                arduino.write(cmd.encode())
                print(f"   已发送: {cmd}")
                time.sleep(0.5)
                # 读取响应
                while arduino.in_waiting > 0:
                    response = arduino.readline().decode('utf-8').strip()
                    if response:
                        print(f"   Arduino响应: {response}")
        
        arduino.close()
        print("\n测试完成！")
        
    except serial.SerialException as e:
        print(f"\n错误: {e}")
        print("\n可能的原因：")
        print("1. Arduino代码还没有上传")
        print("2. 串口被其他程序占用")
        print("3. USB连接问题")
        return False
    
    return True

if __name__ == "__main__":
    test_arduino()