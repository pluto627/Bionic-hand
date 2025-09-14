#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
顺序控制舵机 - 一个一个动作，避免电压突变
"""

import time
import serial

class SequentialServoController:
    def __init__(self, port='/dev/ttyAMA0', baudrate=115200):
        """
        初始化顺序舵机控制器
        :param port: 串口
        :param baudrate: 波特率
        """
        self.port = port
        self.baudrate = baudrate
        self.serial = None
        self.servo_ids = []  # 存储已发现的舵机ID
        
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
    
    def send_command(self, command, wait_time=0.1):
        """
        发送命令并等待响应
        :param command: 命令字符串
        :param wait_time: 等待响应时间
        """
        if not self.serial:
            print("❌ 串口未连接")
            return None
            
        try:
            # 清空缓冲区
            self.serial.reset_input_buffer()
            
            # 发送命令
            self.serial.write(command.encode('ascii'))
            print(f"📤 发送: {command}")
            
            # 等待响应
            time.sleep(wait_time)
            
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
    
    def detect_servos(self, max_id=10):
        """
        检测连接的舵机
        :param max_id: 最大ID扫描范围
        """
        print(f"\n🔍 扫描舵机 (ID 0-{max_id})...")
        self.servo_ids = []
        
        for servo_id in range(max_id + 1):
            print(f"检测ID={servo_id}...", end=" ")
            response = self.send_command(f"#{servo_id:03d}PVER!", 0.1)
            
            if response and len(response) > 0:
                self.servo_ids.append(servo_id)
                print(f"✅ 发现舵机!")
            else:
                print(f"❌ 未发现")
        
        print(f"\n📋 发现 {len(self.servo_ids)} 个舵机: {self.servo_ids}")
        return self.servo_ids
    
    def move_servo(self, servo_id, position, time_ms=1000):
        """
        移动单个舵机
        :param servo_id: 舵机ID
        :param position: 目标位置 (500-2500)
        :param time_ms: 移动时间(毫秒)
        """
        command = f"#{servo_id:03d}P{position:04d}T{time_ms:04d}!"
        return self.send_command(command, 0.1)
    
    def sequential_move_all(self, position, time_ms=1000, delay_between=0.5):
        """
        顺序移动所有舵机到指定位置
        :param position: 目标位置
        :param time_ms: 每个舵机的移动时间
        :param delay_between: 舵机之间的延迟(秒)
        """
        if not self.servo_ids:
            print("❌ 没有检测到舵机，请先运行detect_servos()")
            return
        
        print(f"\n🎯 顺序移动所有舵机到位置 {position}")
        for servo_id in self.servo_ids:
            print(f"  舵机 ID={servo_id} 移动中...")
            self.move_servo(servo_id, position, time_ms)
            time.sleep(delay_between)  # 等待当前舵机动作，再动下一个
    
    def wave_motion(self, start_pos=1000, end_pos=2000, time_ms=800):
        """
        波浪式运动 - 每个舵机依次动作
        :param start_pos: 起始位置
        :param end_pos: 结束位置
        :param time_ms: 移动时间
        """
        if not self.servo_ids:
            print("❌ 没有检测到舵机")
            return
        
        print(f"\n🌊 开始波浪运动...")
        
        # 向前波浪
        print("  → 正向波浪")
        for servo_id in self.servo_ids:
            self.move_servo(servo_id, end_pos, time_ms)
            time.sleep(0.3)  # 短延迟创造波浪效果
        
        time.sleep(1)
        
        # 向后波浪
        print("  ← 反向波浪")
        for servo_id in reversed(self.servo_ids):
            self.move_servo(servo_id, start_pos, time_ms)
            time.sleep(0.3)
        
        time.sleep(1)
        
        # 回到中位
        print("  ↔ 回到中位")
        for servo_id in self.servo_ids:
            self.move_servo(servo_id, 1500, time_ms)
            time.sleep(0.3)
    
    def test_individual_servos(self):
        """
        单独测试每个舵机
        """
        if not self.servo_ids:
            print("❌ 没有检测到舵机")
            return
        
        print("\n🔧 单独测试每个舵机")
        
        for servo_id in self.servo_ids:
            print(f"\n测试舵机 ID={servo_id}:")
            
            # 恢复扭力
            print("  恢复扭力...")
            self.send_command(f"#{servo_id:03d}PULR!")
            time.sleep(0.5)
            
            # 测试移动
            positions = [
                (1500, "中位"),
                (1000, "左边"),
                (2000, "右边"),
                (1500, "回中")
            ]
            
            for pos, desc in positions:
                print(f"  移动到{desc} ({pos})...")
                self.move_servo(servo_id, pos, 1000)
                time.sleep(1.5)  # 等待动作完成
            
            print(f"  ✅ 舵机 ID={servo_id} 测试完成")
            time.sleep(1)  # 下一个舵机前的延迟
    
    def demo_sequence(self):
        """
        演示顺序控制
        """
        print("\n🎪 开始演示顺序控制")
        
        # 1. 初始化位置
        print("\n1️⃣ 初始化所有舵机到中位...")
        self.sequential_move_all(1500, 1000, 0.5)
        time.sleep(2)
        
        # 2. 依次向左
        print("\n2️⃣ 依次向左移动...")
        self.sequential_move_all(1000, 1000, 0.5)
        time.sleep(2)
        
        # 3. 依次向右
        print("\n3️⃣ 依次向右移动...")
        self.sequential_move_all(2000, 1000, 0.5)
        time.sleep(2)
        
        # 4. 波浪运动
        print("\n4️⃣ 波浪运动...")
        self.wave_motion()
        time.sleep(2)
        
        # 5. 回到中位
        print("\n5️⃣ 依次回到中位...")
        self.sequential_move_all(1500, 1000, 0.5)
        
        print("\n✅ 演示完成!")
    
    def close(self):
        """关闭串口"""
        if self.serial:
            self.serial.close()
            print("🔌 串口已关闭")

def main():
    """主程序"""
    print("=== 顺序舵机控制程序 ===")
    print("避免同时运动，防止电压突变")
    
    controller = SequentialServoController()
    
    if not controller.connect():
        return
    
    try:
        # 检测舵机
        controller.detect_servos(max_id=5)
        
        if not controller.servo_ids:
            print("❌ 未检测到任何舵机，请检查连接")
            return
        
        while True:
            print("\n" + "="*40)
            print("选择操作:")
            print("1. 单独测试每个舵机")
            print("2. 顺序移动到指定位置")
            print("3. 波浪运动演示")
            print("4. 完整演示")
            print("5. 重新扫描舵机")
            print("0. 退出")
            print("="*40)
            
            choice = input("请选择 (0-5): ").strip()
            
            if choice == "0":
                break
            elif choice == "1":
                controller.test_individual_servos()
            elif choice == "2":
                try:
                    pos = int(input("输入目标位置 (500-2500): "))
                    if 500 <= pos <= 2500:
                        controller.sequential_move_all(pos, 1000, 0.5)
                    else:
                        print("❌ 位置超出范围")
                except ValueError:
                    print("❌ 无效输入")
            elif choice == "3":
                controller.wave_motion()
            elif choice == "4":
                controller.demo_sequence()
            elif choice == "5":
                controller.detect_servos(max_id=5)
            else:
                print("❌ 无效选择")
            
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断")
    finally:
        # 安全退出前将所有舵机归位
        print("\n将所有舵机归位到中位...")
        controller.sequential_move_all(1500, 1000, 0.3)
        time.sleep(2)
        controller.close()
    
    print("\n=== 程序结束 ===")

if __name__ == "__main__":
    main()
