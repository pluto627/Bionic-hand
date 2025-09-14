#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
人脸跟踪舵机控制系统
整合人脸检测和舵机控制，实现实时跟踪
"""

import time
import serial
import cv2
import numpy as np
from face_tracker import FaceTracker
from threading import Thread, Lock
import signal
import sys

class FaceTrackingServo:
    """人脸跟踪舵机系统"""
    
    def __init__(self, servo_port='/dev/ttyAMA0', baudrate=115200):
        """
        初始化系统
        :param servo_port: 舵机串口
        :param baudrate: 波特率
        """
        # 舵机控制
        self.servo_port = servo_port
        self.baudrate = baudrate
        self.serial = None
        
        # 舵机当前位置（中位1500）
        self.pan_position = 1500  # 水平
        self.tilt_position = 1500  # 垂直
        self.position_lock = Lock()
        
        # 舵机限位
        self.pan_min = 1000
        self.pan_max = 2000
        self.tilt_min = 1000
        self.tilt_max = 2000
        
        # 人脸跟踪器
        self.face_tracker = FaceTracker()
        
        # 控制标志
        self.running = False
        self.servo_enabled = True
        
        # 平滑参数（加快响应速度）
        self.smooth_factor = 0.15  # 减小平滑因子，更快响应
        self.min_movement = 5      # 减小最小移动阈值
        
    def connect_servo(self):
        """连接舵机"""
        try:
            if self.serial:
                self.serial.close()
            self.serial = serial.Serial(self.servo_port, self.baudrate, timeout=1)
            time.sleep(0.5)
            print(f"✅ 舵机连接成功: {self.servo_port}")
            
            # 初始化舵机到中位
            self.initialize_servos()
            return True
        except Exception as e:
            print(f"❌ 舵机连接失败: {e}")
            return False
    
    def initialize_servos(self):
        """初始化舵机到90度位置"""
        print("初始化舵机...")
        
        # 恢复扭力
        self.send_command("#000PULR!")
        self.send_command("#001PULR!")
        time.sleep(0.5)
        
        # 先移动到90度位置（舵机朝前准备姿势）
        print("移动到90度准备位置...")
        self.move_servo(0, 1500, 1000)  # 水平舵机保持中位
        self.move_servo(1, 2000, 1500)  # 垂直舵机转到90度（向前倾斜）
        time.sleep(2)
        
        # 更新当前位置
        self.pan_position = 1500
        self.tilt_position = 2000  # 90度位置
        
        print("✅ 舵机初始化完成（90度准备姿势）")
    
    def send_command(self, command):
        """发送舵机命令"""
        if not self.serial:
            return None
        
        try:
            self.serial.write(command.encode('ascii'))
            time.sleep(0.05)  # 短延迟
            return True
        except Exception as e:
            print(f"发送命令失败: {e}")
            return False
    
    def move_servo(self, servo_id, position, time_ms=500):
        """
        移动舵机
        :param servo_id: 舵机ID (0=水平, 1=垂直)
        :param position: 目标位置 (1000-2000)
        :param time_ms: 移动时间
        """
        # 限制位置范围
        if servo_id == 0:  # 水平
            position = np.clip(position, self.pan_min, self.pan_max)
        else:  # 垂直
            position = np.clip(position, self.tilt_min, self.tilt_max)
        
        # 发送命令
        command = f"#{servo_id:03d}P{int(position):04d}T{time_ms:04d}!"
        return self.send_command(command)
    
    def angle_to_position(self, angle, center=1500, scale=10):
        """
        将角度转换为舵机位置值
        :param angle: 角度偏移 (-30 到 30)
        :param center: 中心位置
        :param scale: 缩放因子
        :return: 舵机位置值
        """
        return center + angle * scale
    
    def tracking_callback(self, angles):
        """
        人脸跟踪回调函数 - 立即移动到人脸位置
        :param angles: (angle_x, angle_y) 角度调整量
        """
        if not self.servo_enabled:
            return
        
        angle_x, angle_y = angles
        
        # 死区判断 - 如果人脸已经接近中心，不再调整
        if abs(angle_x) < 0.1 and abs(angle_y) < 0.1:
            return
        
        with self.position_lock:
            # 直接计算目标位置，不使用平滑（立即响应）
            # 修正镜像问题 - 水平方向改为正向
            # 人脸在右边时舵机向右转（正向移动）
            self.pan_position = self.pan_position + angle_x * 50  # 极大幅度，立即对准
            
            # 垂直方向：人脸在上边时舵机向上转
            self.tilt_position = self.tilt_position + angle_y * 35  # 极大幅度，立即对准
            
            # 限制范围
            self.pan_position = np.clip(self.pan_position, self.pan_min, self.pan_max)
            self.tilt_position = np.clip(self.tilt_position, self.tilt_min, self.tilt_max)
        
        # 移动舵机（极快速移动，立即到位）
        self.move_servo(0, int(self.pan_position), 50)  # 水平 - 50ms极速移动
        self.move_servo(1, int(self.tilt_position), 50)  # 垂直 - 50ms极速移动
    
    def no_face_callback(self):
        """没有检测到人脸时的处理"""
        # 可以选择保持当前位置或缓慢回中
        pass
    
    def start_tracking(self):
        """开始人脸跟踪"""
        print("\n🎯 开始人脸跟踪")
        print("控制说明:")
        print("  - 人脸移动，舵机会跟随")
        print("  - 按 Ctrl+C 停止")
        print("")
        
        # 启动摄像头
        if not self.face_tracker.start_camera():
            print("❌ 无法启动摄像头")
            return False
        
        # 连接舵机
        if not self.connect_servo():
            print("❌ 无法连接舵机")
            self.face_tracker.stop_camera()
            return False
        
        self.running = True
        
        # 由于没有图形界面，禁用预览
        self.face_tracker.show_preview = False
        
        # 创建自定义追踪循环
        frame_count = 0
        no_face_count = 0
        
        print("✅ 系统启动成功，开始跟踪...")
        
        while self.running:
            try:
                # 读取摄像头画面
                ret, frame = self.face_tracker.cap.read()
                if not ret:
                    print("无法读取摄像头画面")
                    break
                
                # 处理帧
                angles = self.face_tracker.process_frame(frame)
                
                if angles:
                    # 检测到人脸
                    self.tracking_callback(angles)
                    no_face_count = 0
                    
                    # 状态输出
                    if frame_count % 10 == 0:  # 每10帧输出一次
                        with self.position_lock:
                            print(f"👤 人脸跟踪中 | 舵机位置: 水平={int(self.pan_position)}, 垂直={int(self.tilt_position)} | 角度调整: X={angles[0]:.1f}°, Y={angles[1]:.1f}°")
                else:
                    # 未检测到人脸
                    no_face_count += 1
                    if no_face_count == 30:  # 30帧没检测到
                        print("⚠️ 未检测到人脸")
                        self.no_face_callback()
                
                frame_count += 1
                
                # 控制帧率（降低一点，给舵机时间移动）
                time.sleep(0.05)  # 约20fps，给舵机时间完成移动
                
            except KeyboardInterrupt:
                print("\n⚠️ 用户中断")
                break
            except Exception as e:
                print(f"处理错误: {e}")
                continue
        
        return True
    
    def stop_tracking(self):
        """停止跟踪"""
        print("\n正在停止...")
        self.running = False
        
        # 舵机回到90度准备位置
        if self.serial:
            print("舵机回到90度位置...")
            self.move_servo(0, 1500, 1000)
            self.move_servo(1, 2000, 1000)  # 回到90度位置
            time.sleep(1.5)
            
            # 释放扭力
            self.send_command("#000PULK!")
            self.send_command("#001PULK!")
            
            self.serial.close()
        
        # 停止摄像头
        self.face_tracker.stop_camera()
        
        print("✅ 系统已停止")
    
    def test_servos(self):
        """测试舵机"""
        print("\n测试舵机运动...")
        
        if not self.connect_servo():
            return
        
        # 测试水平运动
        print("测试水平舵机...")
        for pos in [1300, 1500, 1700, 1500]:
            self.move_servo(0, pos, 1000)
            time.sleep(1.5)
        
        # 测试垂直运动
        print("测试垂直舵机...")
        for pos in [1300, 1500, 1700, 1500]:
            self.move_servo(1, pos, 1000)
            time.sleep(1.5)
        
        print("✅ 舵机测试完成")

def signal_handler(sig, frame):
    """信号处理函数"""
    print("\n收到退出信号...")
    sys.exit(0)

def main():
    """主程序"""
    print("=== 人脸跟踪舵机系统 ===")
    print("使用摄像头检测人脸，控制舵机跟随")
    
    # 注册信号处理
    signal.signal(signal.SIGINT, signal_handler)
    
    # 创建系统
    system = FaceTrackingServo()
    
    while True:
        print("\n" + "="*40)
        print("选择功能:")
        print("1. 开始人脸跟踪")
        print("2. 测试舵机")
        print("3. 设置参数")
        print("0. 退出")
        print("="*40)
        
        choice = input("请选择 (0-3): ").strip()
        
        if choice == "0":
            break
        elif choice == "1":
            try:
                system.start_tracking()
            except KeyboardInterrupt:
                pass
            finally:
                system.stop_tracking()
        elif choice == "2":
            system.test_servos()
        elif choice == "3":
            print("\n当前参数:")
            print(f"  平滑因子: {system.smooth_factor}")
            print(f"  最小移动: {system.min_movement}")
            print(f"  水平范围: {system.pan_min}-{system.pan_max}")
            print(f"  垂直范围: {system.tilt_min}-{system.tilt_max}")
            
            try:
                system.smooth_factor = float(input("新的平滑因子 (0.1-0.9): ") or system.smooth_factor)
                system.smooth_factor = np.clip(system.smooth_factor, 0.1, 0.9)
            except:
                pass
        else:
            print("❌ 无效选择")
    
    print("\n=== 程序结束 ===")

if __name__ == "__main__":
    main()
