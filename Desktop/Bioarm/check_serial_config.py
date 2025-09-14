#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查串口配置和状态
"""

import subprocess
import os
import time
import serial

def check_serial_configuration():
    print("=== 树莓派串口配置检查 ===")
    
    # 1. 检查可用的串口设备
    print("\n1. 检查可用串口设备:")
    try:
        result = subprocess.run(['ls', '-la', '/dev/tty*'], capture_output=True, text=True)
        tty_devices = [line for line in result.stdout.split('\n') if 'ttyS0' in line or 'ttyAMA0' in line]
        for device in tty_devices:
            print(f"  {device}")
    except Exception as e:
        print(f"  检查失败: {e}")
    
    # 2. 检查串口权限
    print("\n2. 检查串口权限:")
    for port in ['/dev/ttyS0', '/dev/ttyAMA0']:
        if os.path.exists(port):
            try:
                stat = os.stat(port)
                print(f"  {port}: 存在, 权限: {oct(stat.st_mode)[-3:]}")
                # 检查是否可读写
                if os.access(port, os.R_OK | os.W_OK):
                    print(f"    ✅ 可读写")
                else:
                    print(f"    ❌ 无读写权限")
            except Exception as e:
                print(f"  {port}: 权限检查失败: {e}")
        else:
            print(f"  {port}: 不存在")
    
    # 3. 检查串口配置
    print("\n3. 检查系统串口配置:")
    try:
        # 检查 /boot/config.txt
        if os.path.exists('/boot/config.txt'):
            with open('/boot/config.txt', 'r') as f:
                config_content = f.read()
                print("  /boot/config.txt 相关配置:")
                for line in config_content.split('\n'):
                    if 'uart' in line.lower() or 'serial' in line.lower():
                        print(f"    {line}")
        
        # 检查 /boot/cmdline.txt
        if os.path.exists('/boot/cmdline.txt'):
            with open('/boot/cmdline.txt', 'r') as f:
                cmdline = f.read().strip()
                print(f"  /boot/cmdline.txt: {cmdline}")
                if 'console=serial0' in cmdline or 'console=ttyAMA0' in cmdline:
                    print("    ❌ 串口被控制台占用！")
                else:
                    print("    ✅ 串口未被控制台占用")
                    
    except Exception as e:
        print(f"  配置检查失败: {e}")
    
    # 4. 测试串口连接
    print("\n4. 测试串口连接:")
    test_ports = ['/dev/ttyS0', '/dev/ttyAMA0']
    test_baudrates = [9600, 57600, 115200, 1000000]
    
    for port in test_ports:
        if not os.path.exists(port):
            continue
            
        print(f"  测试 {port}:")
        for baudrate in test_baudrates:
            try:
                ser = serial.Serial(port, baudrate, timeout=0.1)
                print(f"    波特率 {baudrate}: ✅ 连接成功")
                
                # 发送测试数据
                test_data = b'\xFF\xFF\x01\x02\x01\xFB'
                ser.write(test_data)
                time.sleep(0.1)
                
                # 检查是否有响应
                if ser.in_waiting > 0:
                    response = ser.read(ser.in_waiting)
                    print(f"      收到响应: {response.hex()}")
                else:
                    print(f"      无响应")
                    
                ser.close()
                
            except Exception as e:
                print(f"    波特率 {baudrate}: ❌ {e}")
    
    print("\n=== 检查完成 ===")

def show_fix_instructions():
    print("\n=== 修复建议 ===")
    print("如果发现问题，请按以下步骤修复:")
    
    print("\n1. 启用串口并禁用串口控制台:")
    print("   sudo raspi-config")
    print("   选择: 3 Interface Options -> P6 Serial Port")
    print("   Would you like a login shell accessible over serial? -> No")
    print("   Would you like the serial port hardware enabled? -> Yes")
    
    print("\n2. 编辑 /boot/config.txt 添加:")
    print("   enable_uart=1")
    print("   dtoverlay=disable-bt")
    
    print("\n3. 编辑 /boot/cmdline.txt 移除:")
    print("   console=serial0,115200 或 console=ttyAMA0,115200")
    
    print("\n4. 添加用户到dialout组:")
    print("   sudo usermod -a -G dialout $USER")
    
    print("\n5. 重启系统:")
    print("   sudo reboot")
    
    print("\n6. 检查串口映射:")
    print("   ls -la /dev/serial*")

if __name__ == "__main__":
    check_serial_configuration()
    show_fix_instructions()






