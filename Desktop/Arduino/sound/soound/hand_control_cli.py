#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
机械手控制系统 - 命令行版本
"""

import serial
import serial.tools.list_ports
import time
import sys

class HandControlCLI:
    def __init__(self):
        self.arduino = None
        self.connect_arduino()
        
    def list_ports(self):
        """列出所有串口"""
        ports = serial.tools.list_ports.comports()
        available_ports = []
        
        if ports:
            print("\n📡 可用的串口设备：")
            for i, port in enumerate(ports):
                print(f"  {i+1}. {port.device} - {port.description}")
                available_ports.append(port.device)
        else:
            print("\n❌ 未找到串口设备")
            
        return available_ports
        
    def connect_arduino(self):
        """连接Arduino"""
        print("\n" + "="*50)
        print("🤖 机械手控制系统 - 命令行版")
        print("="*50)
        
        ports = self.list_ports()
        
        if not ports:
            print("请确保Arduino已连接到电脑")
            return False
            
        # 优先选择Arduino相关的串口
        arduino_port = None
        for port in ports:
            if 'usbserial' in port or 'usbmodem' in port:
                arduino_port = port
                break
                
        if arduino_port:
            print(f"\n✅ 自动选择Arduino端口: {arduino_port}")
            selected_port = arduino_port
        elif len(ports) == 1:
            selected_port = ports[0]
            print(f"\n✅ 自动选择唯一端口: {selected_port}")
        else:
            try:
                choice = input("\n请选择串口编号 (1-{}): ".format(len(ports)))
                selected_port = ports[int(choice) - 1]
            except (ValueError, IndexError):
                print("❌ 无效的选择")
                return False
                
        # 尝试连接
        try:
            self.arduino = serial.Serial(selected_port, 9600, timeout=1)
            time.sleep(2)  # 等待Arduino重启
            print(f"✅ 成功连接到Arduino: {selected_port}")
            return True
        except Exception as e:
            print(f"❌ 连接失败: {e}")
            return False
            
    def send_command(self, command):
        """发送命令到Arduino"""
        if self.arduino and self.arduino.is_open:
            try:
                self.arduino.write(f"{command}\n".encode())
                print(f"✅ 已发送命令: {command}")
                return True
            except Exception as e:
                print(f"❌ 发送失败: {e}")
                return False
        else:
            print("❌ Arduino未连接")
            return False
            
    def show_menu(self):
        """显示菜单"""
        print("\n" + "-"*50)
        print("📋 控制菜单")
        print("-"*50)
        print("数字手势:")
        print("  0  - 握拳")
        print("  1  - 食指")
        print("  2  - 剪刀手（食指+中指）")
        print("  3  - 三指（食指+中指+无名指）")
        print("  4  - 四指（除大拇指）")
        print("  5  - 五指全开 ✋")
        print("  6  - 电话手势（大拇指+小拇指）")
        print("  7  - 三指捏合（中国手势）")
        print("  8  - 手枪手势（大拇指+食指）")
        print("  9  - 食指弯钩")
        print("  10 - 握拳（中国手势10）")
        print("\n其他命令:")
        print("  h  - 显示此帮助菜单")
        print("  r  - 重新连接Arduino")
        print("  q  - 退出程序")
        print("-"*50)
        
    def run(self):
        """主循环"""
        if not self.arduino:
            print("\n无法启动：Arduino未连接")
            return
            
        self.show_menu()
        
        print("\n💡 提示：输入数字(0-10)控制手势，输入'h'查看帮助")
        
        while True:
            try:
                command = input("\n请输入命令: ").strip().lower()
                
                if command == 'q':
                    print("\n👋 再见！")
                    break
                elif command == 'h':
                    self.show_menu()
                elif command == 'r':
                    print("\n🔄 重新连接Arduino...")
                    if self.arduino:
                        self.arduino.close()
                    self.connect_arduino()
                elif command in ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', '10']:
                    self.send_command(command)
                else:
                    print("❌ 无效命令！输入'h'查看帮助")
                    
            except KeyboardInterrupt:
                print("\n\n👋 程序被中断")
                break
            except Exception as e:
                print(f"❌ 错误: {e}")
                
        # 清理
        if self.arduino and self.arduino.is_open:
            self.arduino.close()
            print("✅ 已断开Arduino连接")

def main():
    """主函数"""
    try:
        controller = HandControlCLI()
        controller.run()
    except Exception as e:
        print(f"❌ 程序错误: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()