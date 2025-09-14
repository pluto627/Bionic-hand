#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
树莓派机械臂人脸追踪主控制程序
实现第3个舵机（从上往下数）的人脸追踪功能
"""

import sys
import time
import signal
import argparse
import threading
from typing import Tuple
import numpy as np

# 导入自定义模块
from face_tracker import FaceTracker
from servo_controller import HybridServoController
from smooth_controller import SmoothServoController, AdaptiveFilter
from safety_manager import SafetyManager, SafeServoController


class FaceTrackingRobotArm:
    """人脸追踪机械臂主控制类"""
    
    def __init__(self, camera_index: int = 0, servo_port: str = '/dev/ttyS0', 
                 enable_preview: bool = True):
        """
        初始化人脸追踪机械臂
        :param camera_index: 摄像头索引
        :param servo_port: 舵机串口
        :param enable_preview: 是否显示预览窗口
        """
        print("=== 树莓派机械臂人脸追踪系统 ===")
        print("初始化系统...")
        
        # 初始化舵机控制器
        base_controller = HybridServoController(bus_port=servo_port)
        
        # 初始化安全管理器
        self.safety_manager = SafetyManager()
        self.safety_manager.set_emergency_callback(self._on_emergency_stop)
        self.safety_manager.set_violation_callback(self._on_safety_violation)
        
        # 包装为安全控制器
        self.servo_controller = SafeServoController(base_controller, self.safety_manager)
        
        # 初始化人脸追踪器
        self.face_tracker = FaceTracker(camera_index=camera_index, resolution=(640, 480))
        self.face_tracker.show_preview = enable_preview
        
        # 追踪参数
        self.tracking_enabled = False
        self.tracking_thread = None
        
        # 舵机当前角度（第3个舵机用于追踪）
        self.tracking_servo_id = 3  # 第3个舵机
        self.base_servo_id = 1      # 底座舵机（可选）
        
        # 当前角度
        self.current_pan_angle = 90.0   # 水平角度（初始90度）
        self.current_tilt_angle = 90.0  # 垂直角度（初始90度）
        
        # 角度限制
        self.pan_min = 30.0
        self.pan_max = 150.0
        self.tilt_min = 45.0
        self.tilt_max = 135.0
        
        # 平滑控制器
        self.smooth_controller = SmoothServoController(filter_type='adaptive')
        self.smooth_controller.dead_zone = 3.0  # 死区（度）
        self.smooth_controller.max_speed = 45.0  # 最大速度（度/秒）
        
        # 控制参数
        self.last_update_time = time.time()
        self.update_interval = 0.03  # 更新间隔（秒），约33Hz
        
        # 信号处理
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
    def _signal_handler(self, signum, frame):
        """信号处理函数"""
        print("\n接收到停止信号，正在关闭系统...")
        self.stop()
        sys.exit(0)
        
    def _on_emergency_stop(self):
        """紧急停止回调"""
        print("\n!!! 紧急停止触发 !!!")
        print("所有舵机已停止")
        self.stop_tracking()
        
    def _on_safety_violation(self, servo_id: int, violation: str):
        """安全违规回调"""
        print(f"⚠️ 安全违规 - 舵机{servo_id}: {violation}")
        
    def initialize(self) -> bool:
        """初始化系统"""
        try:
            # 启动安全监控
            print("启动安全监控...")
            self.safety_manager.start_monitoring(interval=0.1)
            
            # 初始化机械臂到默认位置
            print("初始化机械臂位置...")
            self.servo_controller.servo_controller.initialize_arm()
            
            # 将第3个舵机设置到90度（正中位置）
            print(f"设置第{self.tracking_servo_id}个舵机到90度...")
            self.servo_controller.move_servo(self.tracking_servo_id, 90, 1000)
            time.sleep(1)
            
            # 启动摄像头
            print("启动摄像头...")
            if not self.face_tracker.start_camera():
                print("摄像头启动失败")
                return False
                
            print("系统初始化完成")
            return True
            
        except Exception as e:
            print(f"初始化失败: {e}")
            return False
            
    def _smooth_angle(self, current: float, target: float, factor: float = 0.3) -> float:
        """
        平滑角度变化
        :param current: 当前角度
        :param target: 目标角度
        :param factor: 平滑因子
        :return: 平滑后的角度
        """
        # 使用指数移动平均进行平滑
        smoothed = current + (target - current) * factor
        return smoothed
        
    def _apply_dead_zone(self, angle_diff: float, dead_zone: float = 5.0) -> float:
        """
        应用死区，减少小幅度抖动
        :param angle_diff: 角度差
        :param dead_zone: 死区大小
        :return: 处理后的角度差
        """
        if abs(angle_diff) < dead_zone:
            return 0
        return angle_diff
        
    def _limit_angle(self, angle: float, min_angle: float, max_angle: float) -> float:
        """限制角度范围"""
        return np.clip(angle, min_angle, max_angle)
        
    def _face_tracking_callback(self, angles: Tuple[float, float]):
        """
        人脸追踪回调函数
        :param angles: (水平角度偏移, 垂直角度偏移)
        """
        current_time = time.time()
        
        # 控制更新频率
        if current_time - self.last_update_time < self.update_interval:
            return
            
        angle_x, angle_y = angles
        print(f"收到角度调整: X={angle_x:.2f}, Y={angle_y:.2f}")
        
        # 计算目标角度（注意方向）
        # 人脸在右边时angle_x为正，舵机需要向右转（增加角度）
        # 人脸在上边时angle_y为负，舵机需要向上转（减少角度）
        target_pan = self.current_pan_angle + angle_x * 1.5  # 增加响应灵敏度
        target_tilt = self.current_tilt_angle - angle_y * 1.5
        
        # 使用平滑控制器处理角度
        new_pan, new_tilt = self.smooth_controller.smooth_angles(
            target_pan, target_tilt,
            self.current_pan_angle, self.current_tilt_angle
        )
        
        # 限制角度范围
        new_pan = self._limit_angle(new_pan, self.pan_min, self.pan_max)
        new_tilt = self._limit_angle(new_tilt, self.tilt_min, self.tilt_max)
        
        # 更新舵机位置
        # 使用第3个舵机进行水平追踪
        if abs(new_pan - self.current_pan_angle) > 0.5:
            print(f"移动舵机{self.tracking_servo_id}从{self.current_pan_angle:.1f}°到{new_pan:.1f}°")
            result = self.servo_controller.move_servo(self.tracking_servo_id, new_pan, 50)
            if result:
                self.current_pan_angle = new_pan
                print(f"舵机移动成功，新角度: {self.current_pan_angle:.1f}°")
            else:
                print("舵机移动失败！")
            
        # 如果需要垂直追踪，可以使用另一个舵机
        # 这里暂时只实现水平追踪
        # if abs(new_tilt - self.current_tilt_angle) > 0.5:
        #     self.servo_controller.move_servo(4, new_tilt, 50)
        #     self.current_tilt_angle = new_tilt
        
        self.last_update_time = current_time
        
        # 打印调试信息
        if time.time() % 2 < 0.1:  # 每2秒打印一次
            print(f"追踪角度 - 水平: {self.current_pan_angle:.1f}°, "
                  f"垂直: {self.current_tilt_angle:.1f}°, "
                  f"角度调整: X={angle_x:.1f}, Y={angle_y:.1f}")
            
    def start_tracking(self):
        """开始人脸追踪"""
        if self.tracking_enabled:
            print("追踪已经在运行")
            return
            
        print("开始人脸追踪...")
        self.tracking_enabled = True
        
        # 在新线程中运行追踪循环
        self.tracking_thread = threading.Thread(
            target=self._tracking_loop,
            daemon=True
        )
        self.tracking_thread.start()
        
    def _tracking_loop(self):
        """追踪循环"""
        try:
            # 运行人脸追踪
            self.face_tracker.tracking_loop(callback=self._face_tracking_callback)
        except Exception as e:
            print(f"追踪错误: {e}")
        finally:
            self.tracking_enabled = False
            
    def stop_tracking(self):
        """停止人脸追踪"""
        print("停止人脸追踪...")
        self.tracking_enabled = False
        self.face_tracker.stop_tracking()
        
        if self.tracking_thread:
            self.tracking_thread.join(timeout=2)
            
        # 将舵机复位到中间位置
        print("复位舵机...")
        self.servo_controller.move_servo(self.tracking_servo_id, 90, 1000)
        
    def demo_mode(self):
        """演示模式：展示机械臂的基本动作"""
        print("\n=== 演示模式 ===")
        print("展示第3个舵机的运动范围...")
        
        # 左右摆动
        print("左右摆动测试...")
        for angle in [90, 60, 90, 120, 90]:
            print(f"移动到 {angle}°")
            self.servo_controller.move_servo(self.tracking_servo_id, angle, 1000)
            time.sleep(1.5)
            
        print("演示完成")
        
    def calibration_mode(self):
        """校准模式：用于调整舵机参数"""
        print("\n=== 校准模式 ===")
        print("命令说明:")
        print("  a/d - 左/右移动")
        print("  w/s - 上/下移动（如果有垂直舵机）")
        print("  r - 复位到90度")
        print("  q - 退出校准")
        
        import sys, tty, termios
        
        def get_key():
            fd = sys.stdin.fileno()
            old_settings = termios.tcgetattr(fd)
            try:
                tty.setraw(sys.stdin.fileno())
                key = sys.stdin.read(1)
            finally:
                termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
            return key
            
        angle = 90.0
        step = 5.0
        
        while True:
            key = get_key()
            
            if key == 'q':
                break
            elif key == 'a':
                angle = max(0, angle - step)
            elif key == 'd':
                angle = min(180, angle + step)
            elif key == 'r':
                angle = 90.0
            else:
                continue
                
            print(f"\r角度: {angle:.1f}°", end='', flush=True)
            self.servo_controller.move_servo(self.tracking_servo_id, angle, 100)
            
        print("\n校准完成")
        
    def run(self, mode: str = 'track'):
        """
        运行主程序
        :param mode: 运行模式 ('track', 'demo', 'calibrate')
        """
        if not self.initialize():
            print("系统初始化失败")
            return
            
        try:
            if mode == 'demo':
                self.demo_mode()
            elif mode == 'calibrate':
                self.calibration_mode()
            else:  # track mode
                self.start_tracking()
                print("\n人脸追踪已启动")
                print("按 Ctrl+C 停止程序")
                
                # 保持主线程运行
                while self.tracking_enabled:
                    time.sleep(1)
                    
        except KeyboardInterrupt:
            print("\n用户中断")
        except Exception as e:
            print(f"运行错误: {e}")
        finally:
            self.stop()
            
    def stop(self):
        """停止系统"""
        print("关闭系统...")
        
        # 停止追踪
        if self.tracking_enabled:
            self.stop_tracking()
            
        # 停止摄像头
        self.face_tracker.stop_camera()
        
        # 关闭舵机控制器
        self.servo_controller.close()
        
        print("系统已关闭")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='树莓派机械臂人脸追踪系统')
    parser.add_argument('--mode', type=str, default='track',
                       choices=['track', 'demo', 'calibrate'],
                       help='运行模式: track(追踪), demo(演示), calibrate(校准)')
    parser.add_argument('--camera', type=int, default=0,
                       help='摄像头索引 (默认: 0)')
    parser.add_argument('--port', type=str, default='/dev/ttyS0',
                       help='舵机串口 (默认: /dev/ttyS0)')
    parser.add_argument('--no-preview', action='store_true',
                       help='禁用预览窗口')
    
    args = parser.parse_args()
    
    # 创建机械臂控制器
    robot_arm = FaceTrackingRobotArm(
        camera_index=args.camera,
        servo_port=args.port,
        enable_preview=not args.no_preview
    )
    
    # 运行系统
    robot_arm.run(mode=args.mode)


if __name__ == "__main__":
    main()
