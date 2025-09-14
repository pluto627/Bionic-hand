#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
硬件连接测试
"""

import time
import serial

def basic_hardware_test():
    print("=== 基础硬件连接测试 ===")
    
    try:
        # 打开串口
        ser = serial.Serial('/dev/ttyAMA0', 115200, timeout=1)
        print("✅ 串口连接成功")
        
        # 测试1: 发送简单数据并检查回环
        print("\n1. 测试串口回环:")
        test_data = b'\x55\xAA\xFF\x00'
        ser.write(test_data)
        time.sleep(0.1)
        
        if ser.in_waiting > 0:
            received = ser.read(ser.in_waiting)
            print(f"   发送: {test_data.hex()}")
            print(f"   接收: {received.hex()}")
            if received == test_data:
                print("   ✅ 回环测试成功")
            else:
                print("   ⚠️ 接收到不同数据")
        else:
            print("   ❌ 无回环数据")
        
        # 测试2: 连续发送不同的数据包
        print("\n2. 测试连续数据发送:")
        test_packets = [
            b'\xFF\xFF\x01\x02\x01\xFB',  # ping命令
            b'\x55\x55\x01\x02\x01\xA6',  # LX-16A ping
            b'\xFF\xFF\xFE\x02\x06\xF9',  # 广播命令
        ]
        
        for i, packet in enumerate(test_packets):
            print(f"   发送包 {i+1}: {packet.hex()}")
            ser.write(packet)
            time.sleep(0.2)
            
            if ser.in_waiting > 0:
                response = ser.read(ser.in_waiting)
                print(f"   响应: {response.hex()}")
            else:
                print(f"   无响应")
        
        # 测试3: 检查串口状态
        print(f"\n3. 串口状态:")
        print(f"   波特率: {ser.baudrate}")
        print(f"   超时: {ser.timeout}")
        print(f"   是否打开: {ser.is_open}")
        print(f"   输入缓冲区: {ser.in_waiting}")
        
        ser.close()
        
    except Exception as e:
        print(f"❌ 硬件测试失败: {e}")

def check_power_and_connections():
    print("\n=== 硬件检查清单 ===")
    print("请检查以下项目:")
    
    print("\n🔌 电源检查:")
    print("  1. 舵机电源是否连接？（通常需要5V-7.4V）")
    print("  2. 电源是否有足够的电流？（每个舵机可能需要1-2A）")
    print("  3. 电源指示灯是否亮起？")
    print("  4. 舵机上的LED是否亮起？")
    
    print("\n🔗 连接检查:")
    print("  1. 数据线是否连接到正确的GPIO引脚？")
    print("  2. 地线(GND)是否连接？")
    print("  3. 信号线是否连接到GPIO14(TXD)或GPIO15(RXD)？")
    print("  4. 连接是否牢固？")
    
    print("\n📋 舵机状态:")
    print("  1. 舵机LED颜色和闪烁模式是什么？")
    print("     - 蓝色常亮: 正常待机")
    print("     - 蓝色闪烁: 接收到信号但无法执行")
    print("     - 红色: 错误状态")
    print("     - 无灯: 无电源或损坏")
    
    print("\n🔧 型号确认:")
    print("  1. 确认舵机型号: ZP25D 和 ZP15D")
    print("  2. 查看舵机标签上的默认ID和波特率")
    print("  3. 检查舵机说明书中的通信协议")

def voltage_test():
    print("\n=== 电压兼容性测试 ===")
    print("树莓派GPIO输出是3.3V，某些舵机可能需要5V信号")
    print("如果舵机需要5V信号，需要使用电平转换器")
    
    # 简单的电压检测（通过串口特性）
    try:
        ser = serial.Serial('/dev/ttyAMA0', 115200, timeout=0.1)
        
        # 发送高电平信号
        ser.break_condition = True
        time.sleep(0.1)
        ser.break_condition = False
        
        print("已发送break信号测试")
        time.sleep(0.1)
        
        if ser.in_waiting > 0:
            data = ser.read(ser.in_waiting)
            print(f"Break信号响应: {data.hex()}")
        
        ser.close()
        
    except Exception as e:
        print(f"电压测试失败: {e}")

if __name__ == "__main__":
    basic_hardware_test()
    check_power_and_connections()
    voltage_test()
    
    print("\n" + "="*50)
    print("请根据上述检查清单确认硬件连接")
    print("如果所有连接都正确，可能需要:")
    print("1. 检查舵机说明书确认通信协议")
    print("2. 使用示波器检查信号")
    print("3. 尝试不同的波特率")
    print("4. 考虑使用电平转换器")
    print("="*50)






