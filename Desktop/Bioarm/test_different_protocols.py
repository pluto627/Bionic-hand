#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试不同的舵机通信协议
针对ZP25D和ZP15D舵机
"""

import time
import serial

class ServoProtocolTester:
    def __init__(self, port='/dev/ttyAMA0'):
        self.port = port
        self.serial = None
        
    def test_protocol_1(self, servo_id, angle):
        """测试协议1: 标准总线舵机协议"""
        try:
            if self.serial:
                self.serial.close()
            self.serial = serial.Serial(self.port, 115200, timeout=0.1)
            time.sleep(0.1)
            
            # 将角度转换为位置值
            position = int(angle * 1000 / 300)
            position = max(0, min(1000, position))
            
            # 构造数据包
            pos_low = position & 0xFF
            pos_high = (position >> 8) & 0xFF
            time_low = 1000 & 0xFF
            time_high = (1000 >> 8) & 0xFF
            
            # 协议1格式
            packet = [0xFF, 0xFF, servo_id, 0x07, 0x03, pos_low, pos_high, time_low, time_high]
            checksum = (~sum(packet[2:])) & 0xFF
            packet.append(checksum)
            
            print(f"协议1 - 发送: {[hex(x) for x in packet]}")
            self.serial.write(bytes(packet))
            time.sleep(0.1)
            
            return True
        except Exception as e:
            print(f"协议1测试失败: {e}")
            return False
            
    def test_protocol_2(self, servo_id, angle):
        """测试协议2: 修改版协议"""
        try:
            if self.serial:
                self.serial.close()
            self.serial = serial.Serial(self.port, 115200, timeout=0.1)
            time.sleep(0.1)
            
            # 不同的角度映射
            position = int(angle * 4096 / 360)  # 12位精度
            position = max(0, min(4095, position))
            
            pos_low = position & 0xFF
            pos_high = (position >> 8) & 0xFF
            
            # 协议2格式
            packet = [0xFF, 0xFF, servo_id, 0x05, 0x06, pos_low, pos_high]
            checksum = (~sum(packet[2:])) & 0xFF
            packet.append(checksum)
            
            print(f"协议2 - 发送: {[hex(x) for x in packet]}")
            self.serial.write(bytes(packet))
            time.sleep(0.1)
            
            return True
        except Exception as e:
            print(f"协议2测试失败: {e}")
            return False
            
    def test_protocol_3(self, servo_id, angle):
        """测试协议3: 简化协议"""
        try:
            if self.serial:
                self.serial.close()
            self.serial = serial.Serial(self.port, 115200, timeout=0.1)
            time.sleep(0.1)
            
            # 简单的角度值
            angle_byte = int(angle * 255 / 180)
            angle_byte = max(0, min(255, angle_byte))
            
            # 协议3格式
            packet = [0xFF, 0xFF, servo_id, 0x04, 0x01, angle_byte]
            checksum = (~sum(packet[2:])) & 0xFF
            packet.append(checksum)
            
            print(f"协议3 - 发送: {[hex(x) for x in packet]}")
            self.serial.write(bytes(packet))
            time.sleep(0.1)
            
            return True
        except Exception as e:
            print(f"协议3测试失败: {e}")
            return False
            
    def test_lx16a_protocol(self, servo_id, angle):
        """测试LX-16A协议（常见的总线舵机协议）"""
        try:
            if self.serial:
                self.serial.close()
            self.serial = serial.Serial(self.port, 115200, timeout=0.1)
            time.sleep(0.1)
            
            # LX-16A角度范围是0-1000
            position = int(angle * 1000 / 240)  # 240度范围
            position = max(0, min(1000, position))
            
            pos_low = position & 0xFF
            pos_high = (position >> 8) & 0xFF
            time_low = 1000 & 0xFF  # 移动时间
            time_high = (1000 >> 8) & 0xFF
            
            # LX-16A协议
            packet = [0x55, 0x55, servo_id, 0x07, 0x01, pos_low, pos_high, time_low, time_high]
            checksum = (~sum(packet[2:-1])) & 0xFF
            packet.append(checksum)
            
            print(f"LX-16A协议 - 发送: {[hex(x) for x in packet]}")
            self.serial.write(bytes(packet))
            time.sleep(0.1)
            
            return True
        except Exception as e:
            print(f"LX-16A协议测试失败: {e}")
            return False
    
    def test_all_protocols(self):
        """测试所有协议"""
        print("=== 测试不同舵机协议 ===")
        print("观察舵机是否有动作...")
        
        test_angles = [0, 90, 180, 90]
        protocols = [
            ("标准协议", self.test_protocol_1),
            ("修改协议", self.test_protocol_2), 
            ("简化协议", self.test_protocol_3),
            ("LX-16A协议", self.test_lx16a_protocol)
        ]
        
        for servo_id in range(1, 7):  # 测试舵机1-6
            print(f"\n--- 测试舵机 {servo_id} ---")
            
            for protocol_name, protocol_func in protocols:
                print(f"\n{protocol_name}:")
                
                for angle in test_angles:
                    print(f"  角度 {angle}°...")
                    protocol_func(servo_id, angle)
                    time.sleep(1)  # 等待1秒观察
                    
                print(f"  {protocol_name} 测试完成，等待2秒...")
                time.sleep(2)
        
        print("\n=== 所有协议测试完成 ===")
        print("请告诉我哪个协议让舵机有动作")
        
    def close(self):
        if self.serial:
            self.serial.close()

def main():
    tester = ServoProtocolTester('/dev/ttyAMA0')
    
    try:
        tester.test_all_protocols()
    finally:
        tester.close()

if __name__ == "__main__":
    main()






