#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
舵机ID设置和初始化
针对ZP25D和ZP15D舵机
"""

import time
import serial

class ServoIDSetup:
    def __init__(self, port='/dev/ttyAMA0'):
        self.port = port
        self.serial = None
        
    def connect(self, baudrate=115200):
        """连接串口"""
        try:
            if self.serial:
                self.serial.close()
            self.serial = serial.Serial(self.port, baudrate, timeout=0.5)
            time.sleep(0.1)
            return True
        except Exception as e:
            print(f"连接失败: {e}")
            return False
    
    def send_broadcast_id_setup(self):
        """广播设置舵机ID"""
        print("=== 广播设置舵机ID ===")
        
        # 尝试不同的广播ID设置命令
        broadcast_commands = [
            # 标准广播命令 (ID=254是广播ID)
            ([0xFF, 0xFF, 0xFE, 0x04, 0x03, 0x03], "标准广播ID设置"),
            # LX-16A广播命令
            ([0x55, 0x55, 0xFE, 0x04, 0x0D, 0x03], "LX-16A广播ID设置"),
            # 其他可能的广播命令
            ([0xFF, 0xFF, 0x00, 0x04, 0x03, 0x03], "ID=0广播设置"),
        ]
        
        for cmd, description in broadcast_commands:
            print(f"\n{description}:")
            # 计算校验和
            checksum = (~sum(cmd[2:])) & 0xFF
            full_cmd = cmd + [checksum]
            
            print(f"发送: {[hex(x) for x in full_cmd]}")
            self.serial.write(bytes(full_cmd))
            time.sleep(0.5)
            
            # 检查响应
            if self.serial.in_waiting > 0:
                response = self.serial.read(self.serial.in_waiting)
                print(f"收到响应: {response.hex()}")
            else:
                print("无响应")
    
    def set_individual_ids(self):
        """逐个设置舵机ID"""
        print("\n=== 逐个设置舵机ID ===")
        
        # 假设舵机当前ID未知，尝试从ID 0开始设置
        for new_id in range(1, 7):
            print(f"\n设置舵机ID为 {new_id}:")
            
            # 尝试不同的源ID
            for old_id in [0, 1, 254, 0xFE]:
                # 标准ID设置命令
                cmd = [0xFF, 0xFF, old_id, 0x04, 0x03, new_id]
                checksum = (~sum(cmd[2:])) & 0xFF
                full_cmd = cmd + [checksum]
                
                print(f"  尝试从ID {old_id} 设置到 {new_id}: {[hex(x) for x in full_cmd]}")
                self.serial.write(bytes(full_cmd))
                time.sleep(0.2)
                
                # 检查响应
                if self.serial.in_waiting > 0:
                    response = self.serial.read(self.serial.in_waiting)
                    print(f"    响应: {response.hex()}")
                    break
                else:
                    print(f"    无响应")
    
    def test_servo_response(self):
        """测试舵机响应"""
        print("\n=== 测试舵机响应 ===")
        
        for servo_id in range(1, 7):
            print(f"\n测试舵机 {servo_id}:")
            
            # ping命令
            ping_cmd = [0xFF, 0xFF, servo_id, 0x02, 0x01]
            checksum = (~sum(ping_cmd[2:])) & 0xFF
            full_cmd = ping_cmd + [checksum]
            
            print(f"  Ping: {[hex(x) for x in full_cmd]}")
            self.serial.write(bytes(full_cmd))
            time.sleep(0.1)
            
            if self.serial.in_waiting > 0:
                response = self.serial.read(self.serial.in_waiting)
                print(f"  ✅ 舵机 {servo_id} 响应: {response.hex()}")
            else:
                print(f"  ❌ 舵机 {servo_id} 无响应")
    
    def factory_reset(self):
        """工厂重置"""
        print("\n=== 尝试工厂重置 ===")
        
        reset_commands = [
            # 标准重置命令
            ([0xFF, 0xFF, 0xFE, 0x02, 0x06], "标准工厂重置"),
            # LX-16A重置命令
            ([0x55, 0x55, 0xFE, 0x02, 0x0C], "LX-16A工厂重置"),
        ]
        
        for cmd, description in reset_commands:
            print(f"\n{description}:")
            checksum = (~sum(cmd[2:])) & 0xFF
            full_cmd = cmd + [checksum]
            
            print(f"发送: {[hex(x) for x in full_cmd]}")
            self.serial.write(bytes(full_cmd))
            time.sleep(2)  # 重置需要更长时间
            
            if self.serial.in_waiting > 0:
                response = self.serial.read(self.serial.in_waiting)
                print(f"响应: {response.hex()}")
            else:
                print("无响应")
    
    def run_setup(self):
        """运行完整的设置流程"""
        print("=== 舵机ID设置和初始化 ===")
        
        if not self.connect():
            return
            
        try:
            # 1. 尝试工厂重置
            self.factory_reset()
            
            # 2. 广播设置ID
            self.send_broadcast_id_setup()
            
            # 3. 逐个设置ID
            self.set_individual_ids()
            
            # 4. 测试响应
            self.test_servo_response()
            
        finally:
            if self.serial:
                self.serial.close()
                
        print("\n=== 设置完成 ===")
        print("请检查舵机是否有响应")

if __name__ == "__main__":
    setup = ServoIDSetup()
    setup.run_setup()






