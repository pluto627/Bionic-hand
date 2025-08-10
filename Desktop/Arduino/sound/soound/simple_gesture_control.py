#!/usr/bin/env python3
"""
简单的手势控制程序
可以通过命令行控制Arduino或模拟输出
"""

import time
import sys
import os

# 尝试导入串口库
try:
    import serial
    import serial.tools.list_ports
    SERIAL_AVAILABLE = True
except ImportError:
    SERIAL_AVAILABLE = False
    print("⚠️ pyserial未安装，将使用模拟模式")

class GestureController:
    """手势控制器"""
    
    def __init__(self):
        self.arduino = None
        self.gestures = {
            '0': ('✊', '握拳'),
            '1': ('☝️', '食指'),
            '2': ('✌️', '剪刀手'),
            '3': ('👌', '三指'),
            '4': ('🖐', '四指'),
            '5': ('✋', '五指张开'),
            '6': ('🤙', '电话手势'),
            '6R': ('6️⃣', '电话手势+快速旋转'),
            '7': ('🤏', '三指捏合'),
            '8': ('🔫', '手枪手势'),
            '9': ('🪝', '钩状食指'),
            '10': ('👊', '中国10')
        }
        
        # 尝试连接Arduino
        if SERIAL_AVAILABLE:
            self.connect_arduino()
    
    def connect_arduino(self):
        """连接Arduino"""
        ports = serial.tools.list_ports.comports()
        arduino_ports = []
        
        for port in ports:
            if 'usbmodem' in port.device or 'usbserial' in port.device or 'USB' in port.device or 'COM' in port.device:
                arduino_ports.append(port.device)
        
        if arduino_ports:
            try:
                self.arduino = serial.Serial(arduino_ports[0], 9600, timeout=1)
                time.sleep(2)  # 等待Arduino初始化
                print(f"✅ 已连接到Arduino: {arduino_ports[0]}")
                return True
            except Exception as e:
                print(f"❌ 无法连接到Arduino: {e}")
                self.arduino = None
        else:
            print("⚠️ 未找到Arduino端口")
        
        return False
    
    def send_gesture(self, gesture):
        """发送手势命令"""
        if gesture in self.gestures:
            emoji, description = self.gestures[gesture]
            
            if self.arduino:
                # 发送到真实Arduino
                try:
                    command = f"{gesture}\n"
                    self.arduino.write(command.encode())
                    print(f"📤 发送到Arduino: {gesture}")
                    print(f"   {emoji} {description}")
                    
                    # 读取Arduino响应
                    if self.arduino.in_waiting:
                        response = self.arduino.readline().decode().strip()
                        if response:
                            print(f"📥 Arduino响应: {response}")
                except Exception as e:
                    print(f"❌ 发送失败: {e}")
            else:
                # 模拟模式
                print(f"[模拟模式] 执行手势: {gesture}")
                print(f"   {emoji} {description}")
                
                # 模拟动作描述
                if gesture == '6':
                    print("   → 大拇指和小拇指伸出")
                    print("   → 其他手指收拢")
                    print("   → 手腕保持中立位置")
                elif gesture == '6R':
                    print("   → 大拇指和小拇指伸出")
                    print("   → 其他手指收拢")
                    print("   → 手腕快速旋转5次")
                    for i in range(5):
                        print(f"   → 旋转 {i+1}/5...")
                        time.sleep(0.3)
                    print("   → 手腕返回中心位置")
        else:
            print(f"❌ 未知手势: {gesture}")
    
    def interactive_mode(self):
        """交互模式"""
        print("\n" + "=" * 50)
        print("🤖 手势控制系统 - 交互模式")
        print("=" * 50)
        
        if self.arduino:
            print("✅ Arduino已连接（真实模式）")
        else:
            print("⚠️ Arduino未连接（模拟模式）")
        
        print("\n可用手势:")
        for key, (emoji, desc) in self.gestures.items():
            print(f"  {key:3} - {emoji} {desc}")
        
        print("\n特殊命令:")
        print("  q   - 退出程序")
        print("  r   - 重置（张开所有手指）")
        print("  d   - 演示所有手势")
        print("=" * 50)
        
        while True:
            try:
                command = input("\n请输入手势编号: ").strip().lower()
                
                if command == 'q':
                    print("👋 退出程序")
                    break
                elif command == 'r':
                    print("🔄 重置手势")
                    self.send_gesture('5')
                elif command == 'd':
                    self.demo_mode()
                elif command.upper() in self.gestures:
                    self.send_gesture(command.upper())
                else:
                    print(f"❌ 无效命令: {command}")
                    
            except KeyboardInterrupt:
                print("\n👋 用户中断")
                break
    
    def demo_mode(self):
        """演示模式"""
        print("\n🎭 开始演示所有手势...")
        print("-" * 30)
        
        demo_sequence = ['0', '1', '2', '3', '4', '5', '6', '6R', '7', '8', '9', '10']
        
        for gesture in demo_sequence:
            print(f"\n演示手势 {gesture}:")
            self.send_gesture(gesture)
            time.sleep(2)  # 每个手势停留2秒
        
        print("\n✅ 演示完成！")
        print("-" * 30)
    
    def close(self):
        """关闭连接"""
        if self.arduino and SERIAL_AVAILABLE:
            self.arduino.close()
            print("✅ 已断开Arduino连接")

def main():
    """主函数"""
    controller = GestureController()
    
    # 检查命令行参数
    if len(sys.argv) > 1:
        gesture = sys.argv[1].upper()
        if gesture == 'DEMO':
            controller.demo_mode()
        else:
            controller.send_gesture(gesture)
    else:
        # 进入交互模式
        try:
            controller.interactive_mode()
        finally:
            controller.close()

if __name__ == "__main__":
    main()
