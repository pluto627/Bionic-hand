#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
修复舵机动作问题
"""

import time
import serial

class ZLServoFixer:
    def __init__(self, port='/dev/ttyAMA0', baudrate=115200):
        self.port = port
        self.baudrate = baudrate
        self.serial = None
        
    def connect(self):
        try:
            if self.serial:
                self.serial.close()
            self.serial = serial.Serial(self.port, self.baudrate, timeout=1)
            time.sleep(0.1)
            print(f"✅ 串口连接成功")
            return True
        except Exception as e:
            print(f"❌ 串口连接失败: {e}")
            return False
    
    def send_command(self, command):
        if not self.serial:
            return None
            
        try:
            self.serial.write(command.encode('ascii'))
            print(f"📤 发送: {command}")
            time.sleep(0.2)  # 增加等待时间
            
            response = ""
            while self.serial.in_waiting > 0:
                data = self.serial.read(self.serial.in_waiting)
                response += data.decode('ascii', errors='ignore')
                time.sleep(0.01)
            
            if response:
                print(f"📥 响应: {response.strip()}")
                return response.strip()
            else:
                print("📥 无响应")
                return None
                
        except Exception as e:
            print(f"❌ 发送命令失败: {e}")
            return None
    
    def fix_servo(self, servo_id=0):
        """修复舵机动作问题"""
        print(f"\n=== 修复舵机 ID={servo_id} ===")
        
        # 1. 恢复扭力
        print("1. 恢复舵机扭力...")
        self.send_command(f"#{servo_id:03d}PULR!")
        time.sleep(1)
        
        # 2. 读取当前工作模式
        print("2. 读取工作模式...")
        self.send_command(f"#{servo_id:03d}PMOD!")
        time.sleep(0.5)
        
        # 3. 设置为270度角度控制模式
        print("3. 设置工作模式为270度角度控制...")
        self.send_command(f"#{servo_id:03d}PMOD1!")
        time.sleep(1)
        
        # 4. 校正中值
        print("4. 校正1500中值...")
        self.send_command(f"#{servo_id:03d}PSCK!")
        time.sleep(1)
        
        # 5. 测试大幅度移动
        print("5. 测试大幅度移动...")
        positions = [
            (500, "最小位置"),
            (1500, "中间位置"),
            (2500, "最大位置"),
            (1500, "回到中间")
        ]
        
        for pos, desc in positions:
            print(f"   移动到{desc} ({pos})...")
            self.send_command(f"#{servo_id:03d}P{pos:04d}T2000!")
            time.sleep(3)  # 给足够时间让舵机移动
            
            # 读取实际位置
            print(f"   读取实际位置...")
            response = self.send_command(f"#{servo_id:03d}PRAD!")
            time.sleep(0.5)
    
    def test_all_servos(self):
        """测试所有舵机"""
        print("\n=== 测试所有舵机 ===")
        
        # 先测试默认ID=0的舵机
        print("测试默认ID=0的舵机:")
        self.fix_servo(0)
        
        # 然后尝试设置其他舵机的ID
        print("\n设置舵机ID...")
        for new_id in range(1, 6):
            print(f"尝试将ID=0的舵机设置为ID={new_id}...")
            response = self.send_command(f"#000PID{new_id:03d}!")
            time.sleep(1)
            
            # 测试新ID是否生效
            print(f"测试新ID={new_id}...")
            response = self.send_command(f"#{new_id:03d}PVER!")
            if response:
                print(f"✅ 舵机ID={new_id}设置成功")
                # 测试移动
                self.send_command(f"#{new_id:03d}P1500T1000!")
                time.sleep(2)
            else:
                print(f"❌ 舵机ID={new_id}设置失败")
            time.sleep(1)
    
    def run_fix(self):
        """运行修复程序"""
        print("=== 舵机动作修复程序 ===")
        
        if not self.connect():
            return
        
        try:
            self.test_all_servos()
            
            print("\n=== 最终测试 ===")
            print("广播命令测试所有舵机...")
            
            # 广播恢复扭力
            self.send_command("#255PULR!")
            time.sleep(2)
            
            # 广播移动测试
            test_positions = [1000, 1500, 2000, 1500]
            for pos in test_positions:
                print(f"广播移动到位置 {pos}...")
                self.send_command(f"#255P{pos:04d}T1500!")
                time.sleep(3)
            
        except KeyboardInterrupt:
            print("\n用户中断")
        finally:
            if self.serial:
                self.serial.close()
            print("🔌 串口已关闭")

if __name__ == "__main__":
    fixer = ZLServoFixer()
    fixer.run_fix()






