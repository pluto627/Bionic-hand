#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
扫描舵机ID和测试不同波特率
"""

import time
import serial

class ServoScanner:
    def __init__(self, port='/dev/ttyAMA0'):
        self.port = port
        self.serial = None
        
    def _calculate_checksum(self, data):
        """计算校验和"""
        return (~sum(data)) & 0xFF
        
    def _send_ping(self, servo_id, baudrate=115200):
        """发送ping命令测试舵机是否响应"""
        try:
            if self.serial:
                self.serial.close()
                
            self.serial = serial.Serial(self.port, baudrate, timeout=0.1)
            time.sleep(0.1)
            
            # 构造ping命令 (0x01是ping命令)
            length = 2
            packet = [0xFF, 0xFF, servo_id, length, 0x01]
            checksum = self._calculate_checksum(packet[2:])
            packet.append(checksum)
            
            # 发送命令
            self.serial.write(bytes(packet))
            time.sleep(0.05)
            
            # 读取响应
            if self.serial.in_waiting > 0:
                response = self.serial.read(self.serial.in_waiting)
                return len(response) > 0
            
            return False
            
        except Exception as e:
            print(f"测试ID {servo_id} 波特率 {baudrate} 时出错: {e}")
            return False
            
    def scan_ids(self, baudrates=[9600, 57600, 115200, 1000000]):
        """扫描所有可能的舵机ID和波特率"""
        print("=== 舵机ID和波特率扫描 ===")
        
        found_servos = []
        
        for baudrate in baudrates:
            print(f"\n测试波特率: {baudrate}")
            
            for servo_id in range(1, 255):  # 扫描ID 1-254
                if self._send_ping(servo_id, baudrate):
                    print(f"✅ 找到舵机: ID={servo_id}, 波特率={baudrate}")
                    found_servos.append((servo_id, baudrate))
                    
                if servo_id % 50 == 0:
                    print(f"已扫描到ID {servo_id}...")
                    
        if found_servos:
            print(f"\n=== 扫描结果 ===")
            print(f"找到 {len(found_servos)} 个舵机:")
            for servo_id, baudrate in found_servos:
                print(f"  舵机ID: {servo_id}, 波特率: {baudrate}")
        else:
            print("\n❌ 未找到任何响应的舵机")
            print("可能的原因:")
            print("1. 舵机电源未连接")
            print("2. 串口连接错误")
            print("3. 舵机使用不同的通信协议")
            
        return found_servos
        
    def test_servo_movement(self, servo_id, baudrate=115200):
        """测试指定舵机的移动"""
        print(f"\n测试舵机 ID={servo_id}, 波特率={baudrate}")
        
        try:
            if self.serial:
                self.serial.close()
                
            self.serial = serial.Serial(self.port, baudrate, timeout=0.1)
            time.sleep(0.1)
            
            # 发送移动命令到不同角度
            angles = [0, 90, 180, 90]  # 测试角度序列
            
            for angle in angles:
                print(f"移动到 {angle} 度...")
                
                # 将角度转换为舵机位置值 (0-1000对应0-300度)
                position = int(angle * 1000 / 300)
                position = max(0, min(1000, position))
                
                # 构造移动命令
                pos_low = position & 0xFF
                pos_high = (position >> 8) & 0xFF
                time_low = 1000 & 0xFF  # 1秒移动时间
                time_high = (1000 >> 8) & 0xFF
                
                length = 7
                packet = [0xFF, 0xFF, servo_id, length, 0x03, pos_low, pos_high, time_low, time_high]
                checksum = self._calculate_checksum(packet[2:])
                packet.append(checksum)
                
                # 发送命令
                self.serial.write(bytes(packet))
                time.sleep(2)  # 等待移动完成
                
            print(f"舵机 {servo_id} 移动测试完成")
            
        except Exception as e:
            print(f"测试舵机 {servo_id} 时出错: {e}")
            
    def close(self):
        if self.serial:
            self.serial.close()

def main():
    scanner = ServoScanner('/dev/ttyAMA0')
    
    try:
        # 扫描舵机ID
        found_servos = scanner.scan_ids()
        
        # 如果找到舵机，测试移动
        if found_servos:
            print(f"\n=== 测试舵机移动 ===")
            for servo_id, baudrate in found_servos[:3]:  # 只测试前3个找到的舵机
                scanner.test_servo_movement(servo_id, baudrate)
                time.sleep(1)
        
    finally:
        scanner.close()

if __name__ == "__main__":
    main()






