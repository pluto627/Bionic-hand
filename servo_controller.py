#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
树莓派总线舵机控制类
基于PDF文档中的通讯协议实现
"""

import serial
import time
import threading

class ServoController:
    def __init__(self, port='/dev/ttyAMA0', baudrate=115200):
        """
        初始化舵机控制器
        Args:
            port: 串口设备，树莓派默认串口
            baudrate: 波特率，默认115200
        """
        try:
            self.ser = serial.Serial(port, baudrate, timeout=1)
            time.sleep(2)  # 等待串口稳定
            print(f"串口 {port} 初始化成功")
        except Exception as e:
            print(f"串口初始化失败: {e}")
            self.ser = None
        
        # 舵机配置
        self.servo_ids = {
            'base': '001',      # 底座旋转
            'shoulder': '002',  # 肩关节
            'elbow': '003',     # 肘关节 (第三个机械臂)
            'wrist_pitch': '004', # 腕俯仰
            'wrist_roll': '005',  # 腕翻滚
            'gripper': '006'    # 夹持器
        }
        
        # PWM中间值和范围
        self.CENTER_PWM = 1500
        self.MIN_PWM = 500
        self.MAX_PWM = 2500
        
        self.lock = threading.Lock()

    def send_command(self, command):
        """
        发送控制指令到舵机
        Args:
            command: 控制指令字符串
        Returns:
            bool: 发送是否成功
        """
        if not self.ser:
            print("串口未初始化")
            return False
        
        with self.lock:
            try:
                self.ser.write(command.encode())
                time.sleep(0.01)  # 短暂延时
                return True
            except Exception as e:
                print(f"发送指令失败: {e}")
                return False

    def move_servo(self, servo_id, pwm_value, time_ms=1000):
        """
        控制单个舵机移动到指定位置
        Args:
            servo_id: 舵机ID (001-006)
            pwm_value: PWM值 (500-2500)
            time_ms: 移动时间(毫秒)
        """
        # 确保PWM值在有效范围内
        pwm_value = max(self.MIN_PWM, min(self.MAX_PWM, pwm_value))
        
        # 构建控制指令
        command = f"#{servo_id}P{pwm_value:04d}T{time_ms:04d}!"
        print(f"发送指令: {command}")
        
        return self.send_command(command)

    def move_servo_by_name(self, servo_name, pwm_value, time_ms=1000):
        """
        通过舵机名称控制舵机
        Args:
            servo_name: 舵机名称 (base, shoulder, elbow, etc.)
            pwm_value: PWM值
            time_ms: 移动时间
        """
        if servo_name not in self.servo_ids:
            print(f"未知的舵机名称: {servo_name}")
            return False
        
        servo_id = self.servo_ids[servo_name]
        return self.move_servo(servo_id, pwm_value, time_ms)

    def set_servo_angle(self, servo_name, angle, time_ms=1000):
        """
        通过角度控制舵机 (假设270度模式)
        Args:
            servo_name: 舵机名称
            angle: 角度 (-135 到 +135度)
            time_ms: 移动时间
        """
        # 将角度转换为PWM值
        # -135度对应500, +135度对应2500, 0度对应1500
        pwm_value = int(1500 + (angle / 135.0) * 1000)
        return self.move_servo_by_name(servo_name, pwm_value, time_ms)

    def read_servo_position(self, servo_id):
        """
        读取舵机当前位置
        Args:
            servo_id: 舵机ID
        Returns:
            int: 当前PWM位置值，失败返回None
        """
        if not self.ser:
            return None
        
        with self.lock:
            try:
                command = f"#{servo_id}PRAD!"
                self.ser.write(command.encode())
                time.sleep(0.1)
                
                if self.ser.in_waiting > 0:
                    response = self.ser.read(self.ser.in_waiting).decode()
                    # 解析响应格式: #001P1500!
                    if 'P' in response:
                        pwm_str = response.split('P')[1].split('!')[0]
                        return int(pwm_str)
            except Exception as e:
                print(f"读取舵机位置失败: {e}")
        
        return None

    def initialize_servos(self):
        """
        初始化所有舵机到中间位置，第三个舵机转90度
        """
        print("初始化舵机位置...")
        
        # 所有舵机先回到中间位置
        for name, servo_id in self.servo_ids.items():
            if name != 'elbow':  # 除了肘关节
                self.move_servo(servo_id, self.CENTER_PWM, 2000)
                time.sleep(0.1)
        
        # 第三个机械臂（肘关节）转90度
        print("第三个机械臂转90度...")
        self.set_servo_angle('elbow', 90, 2000)
        
        time.sleep(2)  # 等待所有舵机移动完成
        print("舵机初始化完成")

    def emergency_stop(self):
        """
        紧急停止所有舵机
        """
        print("紧急停止所有舵机...")
        for servo_id in self.servo_ids.values():
            command = f"#{servo_id}PDST!"
            self.send_command(command)

    def release_all_servos(self):
        """
        释放所有舵机扭力
        """
        print("释放所有舵机扭力...")
        for servo_id in self.servo_ids.values():
            command = f"#{servo_id}PULK!"
            self.send_command(command)

    def close(self):
        """
        关闭串口连接
        """
        if self.ser:
            self.ser.close()
            print("串口连接已关闭")

if __name__ == "__main__":
    # 测试代码
    controller = ServoController()
    
    try:
        # 初始化舵机
        controller.initialize_servos()
        
        print("测试完成")
    except KeyboardInterrupt:
        print("程序被用户中断")
    finally:
        controller.close()