#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
舵机控制模块
支持总线舵机和PWM舵机控制
"""

import time
import serial
import RPi.GPIO as GPIO
from typing import Optional, List, Tuple

class ServoController:
    """舵机控制器基类"""
    
    def __init__(self):
        self.current_position = {}
        
    def move_to(self, servo_id: int, angle: float, speed: int = 50):
        """移动舵机到指定角度"""
        raise NotImplementedError
        
    def get_position(self, servo_id: int) -> float:
        """获取舵机当前位置"""
        return self.current_position.get(servo_id, 0)


class BusServoController(ServoController):
    """总线舵机控制器（通过串口控制）"""
    
    def __init__(self, port: str = '/dev/ttyS0', baudrate: int = 115200):
        super().__init__()
        try:
            self.serial = serial.Serial(port, baudrate, timeout=0.1)
            time.sleep(0.5)  # 等待串口初始化
            print(f"总线舵机串口初始化成功: {port}")
        except Exception as e:
            print(f"总线舵机串口初始化失败: {e}")
            self.serial = None
            
    def _calculate_checksum(self, data: List[int]) -> int:
        """计算校验和"""
        return (~sum(data)) & 0xFF
        
    def _send_command(self, servo_id: int, cmd: int, params: List[int] = None):
        """发送命令到舵机"""
        if not self.serial:
            return False
            
        if params is None:
            params = []
            
        length = 3 + len(params)
        packet = [0xFF, 0xFF, servo_id, length, cmd] + params
        checksum = self._calculate_checksum(packet[2:])
        packet.append(checksum)
        
        try:
            self.serial.write(bytes(packet))
            return True
        except Exception as e:
            print(f"发送命令失败: {e}")
            return False
            
    def move_to(self, servo_id: int, angle: float, speed: int = 500):
        """
        移动舵机到指定角度
        :param servo_id: 舵机ID (1-254)
        :param angle: 目标角度 (0-300度)
        :param speed: 移动速度 (时间ms)
        """
        # 将角度转换为舵机位置值 (0-1000对应0-300度)
        position = int(angle * 1000 / 300)
        position = max(0, min(1000, position))
        
        # 发送移动命令
        # 命令格式: [位置低字节, 位置高字节, 时间低字节, 时间高字节]
        pos_low = position & 0xFF
        pos_high = (position >> 8) & 0xFF
        time_low = speed & 0xFF
        time_high = (speed >> 8) & 0xFF
        
        if self._send_command(servo_id, 0x01, [pos_low, pos_high, time_low, time_high]):
            self.current_position[servo_id] = angle
            return True
        return False
        
    def read_position(self, servo_id: int) -> Optional[float]:
        """读取舵机当前位置"""
        if not self.serial:
            return None
            
        # 发送读取位置命令
        self._send_command(servo_id, 0x1C)
        
        # 读取响应
        time.sleep(0.01)
        if self.serial.in_waiting >= 8:
            response = self.serial.read(8)
            if len(response) >= 8 and response[0] == 0xFF and response[1] == 0xFF:
                position = response[5] | (response[6] << 8)
                angle = position * 300 / 1000
                self.current_position[servo_id] = angle
                return angle
        return None
        
    def set_servo_mode(self, servo_id: int, mode: str = 'servo'):
        """设置舵机模式（舵机模式或电机模式）"""
        mode_value = 0 if mode == 'servo' else 1
        self._send_command(servo_id, 0x1D, [mode_value, 0, 0, 0])
        
    def close(self):
        """关闭串口连接"""
        if self.serial:
            self.serial.close()


class PWMServoController(ServoController):
    """PWM舵机控制器（通过GPIO PWM控制）"""
    
    def __init__(self, pwm_pins: List[int], frequency: int = 50):
        super().__init__()
        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)
        
        self.pwm_pins = pwm_pins
        self.frequency = frequency
        self.pwm_objects = {}
        
        # 初始化PWM引脚
        for pin in pwm_pins:
            GPIO.setup(pin, GPIO.OUT)
            pwm = GPIO.PWM(pin, frequency)
            pwm.start(0)
            self.pwm_objects[pin] = pwm
            
    def _angle_to_duty_cycle(self, angle: float) -> float:
        """将角度转换为占空比"""
        # 标准舵机: 0度=2.5%, 90度=7.5%, 180度=12.5%
        min_duty = 2.5
        max_duty = 12.5
        duty = min_duty + (angle / 180.0) * (max_duty - min_duty)
        return duty
        
    def move_to(self, servo_id: int, angle: float, speed: int = 50):
        """
        移动PWM舵机到指定角度
        :param servo_id: PWM引脚号
        :param angle: 目标角度 (0-180度)
        :param speed: 速度（这里用步进方式模拟）
        """
        if servo_id not in self.pwm_objects:
            print(f"PWM引脚 {servo_id} 未初始化")
            return False
            
        angle = max(0, min(180, angle))
        current_angle = self.current_position.get(servo_id, 90)
        
        # 平滑移动
        steps = max(1, int(abs(angle - current_angle) / 2))
        for i in range(steps + 1):
            intermediate_angle = current_angle + (angle - current_angle) * i / steps
            duty = self._angle_to_duty_cycle(intermediate_angle)
            self.pwm_objects[servo_id].ChangeDutyCycle(duty)
            time.sleep(speed / 1000.0)
            
        self.current_position[servo_id] = angle
        return True
        
    def close(self):
        """清理GPIO资源"""
        for pwm in self.pwm_objects.values():
            pwm.stop()
        GPIO.cleanup()


class HybridServoController:
    """混合舵机控制器（同时支持总线舵机和PWM舵机）"""
    
    def __init__(self, bus_port: str = '/dev/ttyS0', pwm_pins: List[int] = None):
        self.bus_controller = BusServoController(bus_port)
        self.pwm_controller = PWMServoController(pwm_pins if pwm_pins else [])
        
        # 舵机映射配置
        self.servo_mapping = {
            1: ('bus', 1),    # 第1个舵机: 总线舵机ID 1
            2: ('bus', 2),    # 第2个舵机: 总线舵机ID 2
            3: ('bus', 3),    # 第3个舵机: 总线舵机ID 3（用于人脸追踪）
            4: ('bus', 4),    # 第4个舵机: 总线舵机ID 4
            5: ('bus', 5),    # 第5个舵机: 总线舵机ID 5
            6: ('bus', 6),    # 第6个舵机: 总线舵机ID 6
        }
        
    def move_servo(self, servo_num: int, angle: float, speed: int = 500):
        """
        移动指定编号的舵机
        :param servo_num: 舵机编号 (1-6)
        :param angle: 目标角度
        :param speed: 移动速度
        """
        if servo_num not in self.servo_mapping:
            print(f"无效的舵机编号: {servo_num}")
            return False
            
        controller_type, servo_id = self.servo_mapping[servo_num]
        
        if controller_type == 'bus':
            return self.bus_controller.move_to(servo_id, angle, speed)
        elif controller_type == 'pwm':
            return self.pwm_controller.move_to(servo_id, angle, speed)
            
    def initialize_arm(self):
        """初始化机械臂到默认位置"""
        print("初始化机械臂...")
        # 设置所有舵机到初始位置
        initial_positions = {
            1: 150,  # 底座
            2: 150,  # 第2关节
            3: 90,   # 第3关节（人脸追踪关节，初始90度）
            4: 150,  # 第4关节
            5: 150,  # 第5关节
            6: 150,  # 夹爪
        }
        
        for servo_num, angle in initial_positions.items():
            self.move_servo(servo_num, angle, 1000)
            time.sleep(0.1)
            
        print("机械臂初始化完成")
        
    def close(self):
        """关闭所有控制器"""
        self.bus_controller.close()
        self.pwm_controller.close()


if __name__ == "__main__":
    # 测试代码
    controller = HybridServoController(bus_port='/dev/ttyS0')
    
    try:
        # 初始化机械臂
        controller.initialize_arm()
        time.sleep(2)
        
        # 测试第3个舵机
        print("测试第3个舵机旋转...")
        controller.move_servo(3, 0, 1000)
        time.sleep(2)
        controller.move_servo(3, 180, 1000)
        time.sleep(2)
        controller.move_servo(3, 90, 1000)
        
    finally:
        controller.close()
