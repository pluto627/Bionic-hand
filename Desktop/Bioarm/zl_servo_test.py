#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
杭州众灵科技总线舵机测试
使用字符串指令协议
"""

import time
import serial

class ZLServoController:
    def __init__(self, port='/dev/ttyAMA0', baudrate=115200):
        """
        初始化众灵总线舵机控制器
        :param port: 串口
        :param baudrate: 波特率（默认115200）
        """
        self.port = port
        self.baudrate = baudrate
        self.serial = None
        
    def connect(self):
        """连接串口"""
        try:
            if self.serial:
                self.serial.close()
            self.serial = serial.Serial(self.port, self.baudrate, timeout=1)
            time.sleep(0.1)
            print(f"✅ 串口连接成功: {self.port} @ {self.baudrate}")
            return True
        except Exception as e:
            print(f"❌ 串口连接失败: {e}")
            return False
    
    def send_command(self, command):
        """
        发送字符串命令
        :param command: 命令字符串
        :return: 响应字符串
        """
        if not self.serial:
            print("❌ 串口未连接")
            return None
            
        try:
            # 发送命令
            self.serial.write(command.encode('ascii'))
            print(f"📤 发送: {command}")
            
            # 等待响应
            time.sleep(0.1)
            response = ""
            
            # 读取响应
            while self.serial.in_waiting > 0:
                data = self.serial.read(self.serial.in_waiting)
                response += data.decode('ascii', errors='ignore')
                time.sleep(0.01)
            
            if response:
                print(f"📥 响应: {response}")
                return response
            else:
                print("📥 无响应")
                return None
                
        except Exception as e:
            print(f"❌ 发送命令失败: {e}")
            return None
    
    def move_servo(self, servo_id, position, time_ms=1000):
        """
        移动舵机到指定位置
        :param servo_id: 舵机ID (0-254)
        :param position: 位置 (500-2500, 1500为中位)
        :param time_ms: 移动时间(毫秒)
        """
        # 格式: #XXXPYYYYTZZZZ!
        # XXX: 舵机ID (3位数字，如000)
        # YYYY: 位置值 (4位数字，如1500)
        # ZZZZ: 时间 (4位数字，如1000)
        command = f"#{servo_id:03d}P{position:04d}T{time_ms:04d}!"
        return self.send_command(command)
    
    def read_position(self, servo_id):
        """读取舵机当前位置"""
        command = f"#{servo_id:03d}PRAD!"
        return self.send_command(command)
    
    def read_version(self, servo_id):
        """读取舵机版本"""
        command = f"#{servo_id:03d}PVER!"
        return self.send_command(command)
    
    def read_id(self, servo_id):
        """读取舵机ID"""
        command = f"#{servo_id:03d}PID!"
        return self.send_command(command)
    
    def set_id(self, old_id, new_id):
        """设置舵机ID"""
        command = f"#{old_id:03d}PID{new_id:03d}!"
        return self.send_command(command)
    
    def release_torque(self, servo_id):
        """释放扭力"""
        command = f"#{servo_id:03d}PULK!"
        return self.send_command(command)
    
    def restore_torque(self, servo_id):
        """恢复扭力"""
        command = f"#{servo_id:03d}PULR!"
        return self.send_command(command)
    
    def close(self):
        """关闭串口"""
        if self.serial:
            self.serial.close()
            print("🔌 串口已关闭")

def test_zl_servos():
    """测试众灵舵机"""
    print("=== 杭州众灵科技总线舵机测试 ===")
    
    controller = ZLServoController()
    
    if not controller.connect():
        return
    
    try:
        # 1. 测试默认ID舵机 (ID=0)
        print("\n1. 测试默认ID舵机 (ID=0):")
        
        # 读取版本
        print("读取版本...")
        controller.read_version(0)
        
        # 读取ID
        print("读取ID...")
        controller.read_id(0)
        
        # 读取位置
        print("读取当前位置...")
        controller.read_position(0)
        
        # 移动到中位
        print("移动到中位 (1500)...")
        controller.move_servo(0, 1500, 1000)
        time.sleep(2)
        
        # 测试移动
        positions = [1000, 2000, 1500]  # 左、右、中
        for pos in positions:
            print(f"移动到位置 {pos}...")
            controller.move_servo(0, pos, 1000)
            time.sleep(2)
        
        # 2. 测试其他可能的ID
        print("\n2. 测试其他ID的舵机:")
        for servo_id in range(1, 6):
            print(f"\n测试舵机 ID={servo_id}:")
            controller.read_version(servo_id)
            controller.move_servo(servo_id, 1500, 1000)
            time.sleep(1)
        
        # 3. 广播测试
        print("\n3. 广播命令测试:")
        print("广播移动所有舵机到中位...")
        controller.move_servo(255, 1500, 2000)  # 255是广播ID
        time.sleep(3)
        
        print("广播测试左右摆动...")
        for pos in [1200, 1800, 1500]:
            controller.move_servo(255, pos, 1000)
            time.sleep(2)
        
    except KeyboardInterrupt:
        print("\n用户中断")
    finally:
        controller.close()
    
    print("\n=== 测试完成 ===")

if __name__ == "__main__":
    test_zl_servos()






