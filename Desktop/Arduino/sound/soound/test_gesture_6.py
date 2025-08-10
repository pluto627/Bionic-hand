#!/usr/bin/env python3
"""
测试脚本：专门测试数字6的两种模式
"""

import serial
import time
import glob
import sys

def find_arduino_port():
    """查找Arduino端口"""
    ports = glob.glob('/dev/cu.usbmodem*') + glob.glob('/dev/ttyUSB*') + glob.glob('COM*')
    if ports:
        return ports[0]
    return None

def main():
    print("🤖 手势6测试程序")
    print("=" * 40)
    
    # 查找Arduino端口
    port = find_arduino_port()
    if not port:
        print("❌ 未找到Arduino端口")
        print("请确保Arduino已连接并上传了hand_control.ino")
        return
    
    print(f"✅ 找到Arduino端口: {port}")
    
    try:
        # 连接Arduino
        arduino = serial.Serial(port, 9600, timeout=1)
        time.sleep(2)  # 等待Arduino初始化
        print("✅ 已连接到Arduino")
        print()
        
        while True:
            print("\n请选择操作:")
            print("1. 显示数字6（普通模式）")
            print("2. 显示数字6并旋转手腕（旋转模式）")
            print("3. 测试其他手势（0-10）")
            print("4. 重置手势（张开所有手指）")
            print("q. 退出")
            print()
            
            choice = input("请输入选择: ").strip()
            
            if choice == '1':
                print("📤 发送命令: 6（普通模式）")
                arduino.write(b"6\n")
                print("✅ 已发送 - 应该显示电话手势（大拇指和小拇指伸出）")
                
            elif choice == '2':
                print("📤 发送命令: 6R（旋转模式）")
                arduino.write(b"6R\n")
                print("✅ 已发送 - 应该显示电话手势并快速旋转手腕")
                
            elif choice == '3':
                gesture = input("请输入手势编号(0-10): ").strip()
                if gesture.isdigit() and 0 <= int(gesture) <= 10:
                    print(f"📤 发送命令: {gesture}")
                    arduino.write(f"{gesture}\n".encode())
                    print(f"✅ 已发送手势 {gesture}")
                else:
                    print("❌ 无效的手势编号")
                    
            elif choice == '4':
                print("📤 发送命令: 5（张开所有手指）")
                arduino.write(b"5\n")
                print("✅ 已重置为张开状态")
                
            elif choice.lower() == 'q':
                print("👋 退出程序")
                break
                
            else:
                print("❌ 无效的选择")
            
            # 读取Arduino的响应（如果有）
            if arduino.in_waiting:
                response = arduino.readline().decode().strip()
                if response:
                    print(f"📥 Arduino响应: {response}")
            
            time.sleep(0.5)
            
    except serial.SerialException as e:
        print(f"❌ 串口错误: {e}")
    except KeyboardInterrupt:
        print("\n👋 用户中断")
    finally:
        if 'arduino' in locals():
            arduino.close()
            print("✅ 已断开Arduino连接")

if __name__ == "__main__":
    main()
