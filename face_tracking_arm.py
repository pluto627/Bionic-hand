#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
面部追踪机械臂主控制程序
集成面部识别和舵机控制，实现机械臂跟随人脸转动
"""

import time
import os
import signal
import sys
from threading import Thread, Event
from servo_controller import ServoController
from face_tracker import FaceTracker

class FaceTrackingArm:
    def __init__(self, serial_port='/dev/ttyAMA0', camera_id=0):
        """
        初始化面部追踪机械臂系统
        Args:
            serial_port: 舵机控制串口
            camera_id: 摄像头ID
        """
        # 初始化舵机控制器
        print("初始化舵机控制器...")
        self.servo_controller = ServoController(port=serial_port)
        
        # 初始化面部追踪器
        print("初始化面部追踪器...")
        self.face_tracker = FaceTracker(camera_id=camera_id)
        
        # 系统状态
        self.running = Event()
        self.control_thread = None
        
        # 控制参数
        self.update_interval = 0.05  # 50ms更新一次
        self.last_update_time = 0
        self.face_lost_timeout = 2.0  # 面部丢失超时时间
        self.last_face_time = time.time()
        
        # 当前舵机状态
        self.current_angles = {
            'base': 0,
            'shoulder': 0,
            'elbow': 90,
            'wrist_pitch': 0,
            'wrist_roll': 0,
            'gripper': 0
        }
        
        # 目标舵机状态
        self.target_angles = self.current_angles.copy()
        
        print("面部追踪机械臂系统初始化完成")

    def initialize_system(self):
        """
        初始化整个系统
        """
        try:
            print("正在初始化机械臂系统...")
            
            # 初始化舵机位置（包含第三个机械臂90度转动）
            self.servo_controller.initialize_servos()
            
            # 启动面部追踪（无DISPLAY时自动关闭窗口）
            has_display = bool(os.environ.get('DISPLAY'))
            if not self.face_tracker.start_tracking(display=has_display):
                raise Exception("面部追踪启动失败")
            
            print("系统初始化完成！")
            return True
            
        except Exception as e:
            print(f"系统初始化失败: {e}")
            return False

    def smooth_angle_transition(self, current_angle, target_angle, max_step=2.0):
        """
        平滑角度过渡，避免舵机突然移动
        Args:
            current_angle: 当前角度
            target_angle: 目标角度
            max_step: 单次最大角度变化
        Returns:
            float: 新的目标角度
        """
        diff = target_angle - current_angle
        if abs(diff) > max_step:
            return current_angle + max_step * (1 if diff > 0 else -1)
        return target_angle

    def control_loop(self):
        """
        主控制循环
        """
        print("开始面部追踪控制循环...")
        
        while self.running.is_set():
            current_time = time.time()
            
            # 控制更新频率
            if current_time - self.last_update_time < self.update_interval:
                time.sleep(0.01)
                continue
            
            self.last_update_time = current_time
            
            # 获取面部位置信息
            face_info = self.face_tracker.get_face_position()
            
            if face_info:
                if face_info['detected']:
                    # 检测到面部，更新目标角度
                    self.target_angles = face_info['servo_angles']
                    self.last_face_time = current_time
                    
                    print(f"面部位置: {face_info['center']}, "
                          f"底座角度: {self.target_angles['base']:.1f}°, "
                          f"肩部角度: {self.target_angles['shoulder']:.1f}°")
                
                else:
                    # 面部丢失，检查超时
                    if current_time - self.last_face_time > self.face_lost_timeout:
                        # 超时后回到中心位置
                        self.target_angles['base'] = 0
                        self.target_angles['shoulder'] = 0
                        print("面部丢失超时，机械臂回到中心位置")
            
            # 平滑角度过渡
            angles_changed = False
            for servo_name in ['base', 'shoulder']:
                new_angle = self.smooth_angle_transition(
                    self.current_angles[servo_name], 
                    self.target_angles[servo_name]
                )
                
                if abs(new_angle - self.current_angles[servo_name]) > 0.5:
                    self.current_angles[servo_name] = new_angle
                    angles_changed = True
            
            # 如果角度有变化，发送控制指令
            if angles_changed:
                self.update_servo_positions()
            
            time.sleep(0.01)

    def update_servo_positions(self):
        """
        更新舵机位置
        """
        try:
            # 控制底座旋转（左右转动）
            self.servo_controller.set_servo_angle(
                'base', self.current_angles['base'], time_ms=200
            )
            
            # 控制肩关节俯仰（上下转动）
            self.servo_controller.set_servo_angle(
                'shoulder', self.current_angles['shoulder'], time_ms=200
            )
            
        except Exception as e:
            print(f"舵机控制错误: {e}")

    def start(self):
        """
        启动面部追踪系统
        """
        if not self.initialize_system():
            return False
        
        # 设置信号处理
        signal.signal(signal.SIGINT, self.signal_handler)
        
        self.running.set()
        
        # 启动控制线程
        self.control_thread = Thread(target=self.control_loop)
        self.control_thread.daemon = True
        self.control_thread.start()
        
        print("\n=== 面部追踪机械臂系统已启动 ===")
        print("请将您的脸移动到摄像头前，机械臂将跟随您的脸转动")
        print("按 Ctrl+C 退出程序")
        print("按 'q' 键关闭摄像头窗口")
        
        # 主线程保持运行
        try:
            while self.running.is_set():
                time.sleep(1)
                # 显示系统状态
                if self.face_tracker.face_detected:
                    print(f"状态: 追踪中 - 底座:{self.current_angles['base']:.1f}° "
                          f"肩部:{self.current_angles['shoulder']:.1f}°")
                else:
                    print("状态: 等待面部检测...")
        except KeyboardInterrupt:
            pass
        
        return True

    def signal_handler(self, signum, frame):
        """
        信号处理函数
        """
        print("\n接收到退出信号，正在安全关闭系统...")
        self.stop()

    def stop(self):
        """
        停止系统
        """
        print("正在停止面部追踪系统...")
        
        # 停止控制循环
        self.running.clear()
        
        # 等待控制线程结束
        if self.control_thread and self.control_thread.is_alive():
            self.control_thread.join(timeout=2)
        
        # 机械臂回到初始位置
        print("机械臂回到初始位置...")
        try:
            self.servo_controller.set_servo_angle('base', 0, 2000)
            self.servo_controller.set_servo_angle('shoulder', 0, 2000)
            time.sleep(2)
        except:
            pass
        
        # 停止面部追踪
        self.face_tracker.stop_tracking()
        
        # 关闭舵机控制器
        self.servo_controller.close()
        
        print("系统已安全关闭")

    def emergency_stop(self):
        """
        紧急停止
        """
        print("紧急停止系统！")
        self.servo_controller.emergency_stop()
        self.stop()

def main():
    """
    主函数
    """
    print("=== 树莓派面部追踪机械臂系统 ===")
    print("版本: 1.0")
    print("功能: 实时面部追踪，机械臂跟随人脸转动")
    print("第三个机械臂将保持90度位置")
    print()
    
    # 创建系统实例
    system = FaceTrackingArm()
    
    try:
        # 启动系统
        if system.start():
            print("系统运行完成")
        else:
            print("系统启动失败")
    except Exception as e:
        print(f"系统运行异常: {e}")
        system.emergency_stop()
    finally:
        system.stop()

if __name__ == "__main__":
    main()