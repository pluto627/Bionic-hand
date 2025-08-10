#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试高级机械手功能
"""

import serial
import time
import threading
import sys

class AdvancedFeatureTester:
    def __init__(self, port='/dev/tty.usbmodem*', baudrate=9600):
        self.port = port
        self.baudrate = baudrate
        self.serial_conn = None
        self.is_connected = False
        
    def connect_arduino(self):
        """连接Arduino"""
        try:
            import glob
            ports = glob.glob(self.port)
            if not ports:
                print("❌ 未找到Arduino设备")
                return False
                
            self.serial_conn = serial.Serial(ports[0], self.baudrate, timeout=1)
            time.sleep(2)  # 等待Arduino重启
            self.is_connected = True
            print(f"✅ 已连接到Arduino: {ports[0]}")
            
            # 启动串口监听线程
            self.serial_thread = threading.Thread(target=self.serial_listener, daemon=True)
            self.serial_thread.start()
            
            return True
            
        except Exception as e:
            print(f"❌ 连接失败: {e}")
            return False
            
    def disconnect_arduino(self):
        """断开Arduino连接"""
        if self.serial_conn:
            self.serial_conn.close()
            self.serial_conn = None
        self.is_connected = False
        print("🔌 已断开Arduino连接")
        
    def serial_listener(self):
        """串口监听线程"""
        while self.is_connected and self.serial_conn:
            try:
                if self.serial_conn.in_waiting:
                    line = self.serial_conn.readline().decode('utf-8').strip()
                    if line:
                        print(f"📡 Arduino: {line}")
            except Exception as e:
                print(f"⚠️  串口读取错误: {e}")
                break
                
    def send_command(self, command):
        """发送命令到Arduino"""
        if not self.is_connected:
            print("❌ 请先连接Arduino")
            return False
            
        try:
            self.serial_conn.write(f"{command}\n".encode())
            print(f"📤 发送命令: {command}")
            return True
        except Exception as e:
            print(f"❌ 发送命令失败: {e}")
            return False
            
    def test_basic_gestures(self):
        """测试基本手势"""
        print("\n🎯 测试基本手势...")
        basic_gestures = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10"]
        
        for gesture in basic_gestures:
            print(f"测试手势 {gesture}...")
            self.send_command(gesture)
            time.sleep(2)
            
    def test_advanced_gestures(self):
        """测试高级手势"""
        print("\n🌟 测试高级手势...")
        advanced_gestures = [
            ("WAVE", "波浪手势"),
            ("CLAP", "鼓掌手势"),
            ("OK", "OK手势")
        ]
        
        for command, name in advanced_gestures:
            print(f"测试{name}...")
            self.send_command(command)
            time.sleep(3)
            
    def test_combination_mode(self):
        """测试组合模式"""
        print("\n🔄 测试组合模式...")
        
        # 启用组合模式
        print("启用组合模式...")
        self.send_command("COMBO")
        time.sleep(1)
        
        # 测试序列
        test_sequences = ["1234", "5678", "9012"]
        
        for sequence in test_sequences:
            print(f"执行序列: {sequence}")
            self.send_command(sequence)
            time.sleep(5)  # 等待序列完成
            
        # 禁用组合模式
        print("禁用组合模式...")
        self.send_command("COMBO_OFF")
        time.sleep(1)
        
    def test_system_status(self):
        """测试系统状态"""
        print("\n📊 测试系统状态...")
        self.send_command("STATUS")
        time.sleep(2)
        
    def test_mimic_mode(self):
        """测试模仿模式"""
        print("\n🤖 测试模仿模式...")
        
        # 测试不同的手指组合
        mimic_commands = [
            "M:1,1,1,1,1,90",  # 全部张开
            "M:0,0,0,0,0,90",  # 全部闭合
            "M:1,0,1,0,1,90",  # 交替
            "M:0,1,0,1,0,90",  # 交替
        ]
        
        for command in mimic_commands:
            print(f"测试模仿命令: {command}")
            self.send_command(command)
            time.sleep(1.5)
            
    def run_all_tests(self):
        """运行所有测试"""
        print("🚀 开始高级功能测试...")
        
        if not self.connect_arduino():
            return
            
        try:
            # 等待Arduino初始化
            time.sleep(3)
            
            # 运行各种测试
            self.test_basic_gestures()
            self.test_advanced_gestures()
            self.test_combination_mode()
            self.test_system_status()
            self.test_mimic_mode()
            
            print("\n✅ 所有测试完成！")
            
        except KeyboardInterrupt:
            print("\n⏹️  测试被用户中断")
        finally:
            self.disconnect_arduino()
            
    def interactive_test(self):
        """交互式测试"""
        print("🎮 交互式测试模式")
        print("输入命令进行测试，输入 'quit' 退出")
        
        if not self.connect_arduino():
            return
            
        try:
            while True:
                command = input("\n请输入命令: ").strip()
                if command.lower() == 'quit':
                    break
                elif command:
                    self.send_command(command)
                    
        except KeyboardInterrupt:
            print("\n⏹️  测试被用户中断")
        finally:
            self.disconnect_arduino()

def main():
    tester = AdvancedFeatureTester()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "interactive":
            tester.interactive_test()
        else:
            print("用法: python3 test_advanced_features.py [interactive]")
    else:
        tester.run_all_tests()

if __name__ == "__main__":
    main()
