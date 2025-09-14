#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
安全舵机控制 - 超低功耗版本，防止断电
"""

import time
import serial

class SafeServoController:
    def __init__(self, port='/dev/ttyAMA0', baudrate=115200):
        """
        初始化安全舵机控制器
        """
        self.port = port
        self.baudrate = baudrate
        self.serial = None
        self.servo_ids = []
        
    def connect(self):
        """连接串口"""
        try:
            if self.serial:
                self.serial.close()
            self.serial = serial.Serial(self.port, self.baudrate, timeout=1)
            time.sleep(0.5)  # 增加初始化时间
            print(f"✅ 串口连接成功")
            return True
        except Exception as e:
            print(f"❌ 串口连接失败: {e}")
            return False
    
    def send_command(self, command, wait_time=0.2):
        """发送命令"""
        if not self.serial:
            return None
            
        try:
            self.serial.reset_input_buffer()
            self.serial.write(command.encode('ascii'))
            print(f"📤 发送: {command}")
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
    
    def safe_move_servo(self, servo_id, position, time_ms=3000):
        """
        安全移动舵机 - 慢速移动减少电流
        :param servo_id: 舵机ID
        :param position: 目标位置 (1000-2000，限制范围)
        :param time_ms: 移动时间(增加到3秒)
        """
        # 限制位置范围，避免极限位置
        position = max(1000, min(2000, position))
        
        command = f"#{servo_id:03d}P{position:04d}T{time_ms:04d}!"
        response = self.send_command(command, 0.2)
        
        # 等待舵机完成动作
        wait_time = time_ms / 1000.0 + 0.5  # 额外等待0.5秒
        print(f"⏳ 等待 {wait_time:.1f} 秒...")
        time.sleep(wait_time)
        
        return response
    
    def ultra_safe_test(self):
        """
        超安全测试模式 - 最小幅度，最慢速度
        """
        print("\n🛡️ 超安全测试模式")
        print("⚠️ 建议措施:")
        print("  1. 确保电源供电充足 (至少2A)")
        print("  2. 使用独立的舵机电源")
        print("  3. 检查电源线连接")
        print("")
        
        servo_id = 0  # 只测试ID=0的舵机
        
        # 1. 先释放扭力，减少功耗
        print("步骤1: 释放扭力...")
        self.send_command(f"#{servo_id:03d}PULK!")
        time.sleep(2)
        
        # 2. 恢复扭力
        print("步骤2: 恢复扭力...")
        self.send_command(f"#{servo_id:03d}PULR!")
        time.sleep(2)
        
        # 3. 小幅度测试
        print("步骤3: 小幅度测试 (1400-1600)...")
        
        test_positions = [
            (1500, "中位"),
            (1400, "轻微左转"),
            (1500, "回中"),
            (1600, "轻微右转"),
            (1500, "回中")
        ]
        
        for pos, desc in test_positions:
            print(f"\n移动到{desc} ({pos})...")
            self.safe_move_servo(servo_id, pos, 3000)  # 3秒慢速移动
            print("休息2秒，降低功耗...")
            time.sleep(2)
    
    def power_saving_mode(self):
        """
        省电模式 - 逐个测试，长间隔
        """
        print("\n🔋 省电模式测试")
        
        # 检测舵机
        print("检测舵机ID=0...")
        response = self.send_command("#000PVER!", 0.2)
        
        if not response:
            print("❌ 未检测到舵机")
            return
        
        print("✅ 检测到舵机")
        
        # 测试序列
        print("\n开始省电模式测试:")
        
        # 1. 初始化到中位
        print("\n1. 初始化到中位...")
        self.safe_move_servo(0, 1500, 4000)  # 4秒超慢速
        time.sleep(3)
        
        # 2. 小范围移动测试
        print("\n2. 小范围移动 (1300-1700)...")
        positions = [1300, 1500, 1700, 1500]
        
        for i, pos in enumerate(positions, 1):
            print(f"\n动作 {i}/4: 位置 {pos}")
            self.safe_move_servo(0, pos, 4000)  # 4秒移动
            
            # 每次动作后休息
            print("💤 休息3秒...")
            time.sleep(3)
            
            # 可选：暂时释放扭力以节省电力
            if i % 2 == 0:
                print("临时释放扭力...")
                self.send_command("#000PULK!")
                time.sleep(2)
                print("恢复扭力...")
                self.send_command("#000PULR!")
                time.sleep(1)
    
    def minimal_test(self):
        """
        最小化测试 - 只做最基础的测试
        """
        print("\n🔧 最小化测试")
        
        servo_id = 0
        
        # 只测试中位
        print("测试中位位置...")
        self.send_command(f"#{servo_id:03d}P1500T5000!")  # 5秒超慢速
        time.sleep(6)
        
        print("✅ 基础测试完成")
    
    def check_power_tips(self):
        """
        显示电源检查提示
        """
        print("\n" + "="*50)
        print("⚡ 电源问题解决方案:")
        print("="*50)
        print("1. 🔌 电源供电:")
        print("   - 使用独立的5V/3A或以上电源给舵机供电")
        print("   - 不要从树莓派取电")
        print("")
        print("2. 🔋 电容缓冲:")
        print("   - 在舵机电源线上并联1000uF以上电容")
        print("   - 可以缓冲瞬时电流")
        print("")
        print("3. 🔗 接线检查:")
        print("   - 检查电源线是否太细")
        print("   - 确保接触良好，没有虚接")
        print("")
        print("4. 📊 逐个测试:")
        print("   - 先测试单个舵机")
        print("   - 确认单个正常后再增加数量")
        print("")
        print("5. ⚙️ 软件优化:")
        print("   - 增加移动时间(减慢速度)")
        print("   - 减小移动幅度")
        print("   - 增加动作间隔")
        print("="*50)
    
    def close(self):
        """关闭串口"""
        if self.serial:
            self.serial.close()
            print("🔌 串口已关闭")

def main():
    """主程序"""
    print("=== 安全舵机控制程序 ===")
    print("防止断电的超低功耗版本")
    
    controller = SafeServoController()
    
    # 先显示电源提示
    controller.check_power_tips()
    
    input("\n按Enter键继续...")
    
    if not controller.connect():
        return
    
    try:
        while True:
            print("\n" + "="*40)
            print("选择测试模式:")
            print("1. 最小化测试 (最安全)")
            print("2. 超安全测试 (小幅度)")
            print("3. 省电模式 (长间隔)")
            print("4. 查看电源解决方案")
            print("0. 退出")
            print("="*40)
            
            choice = input("请选择 (0-4): ").strip()
            
            if choice == "0":
                break
            elif choice == "1":
                controller.minimal_test()
            elif choice == "2":
                controller.ultra_safe_test()
            elif choice == "3":
                controller.power_saving_mode()
            elif choice == "4":
                controller.check_power_tips()
            else:
                print("❌ 无效选择")
            
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断")
    finally:
        print("\n安全关闭...")
        # 释放所有舵机扭力以节省电力
        controller.send_command("#000PULK!")
        time.sleep(1)
        controller.close()
    
    print("\n=== 程序结束 ===")

if __name__ == "__main__":
    main()
