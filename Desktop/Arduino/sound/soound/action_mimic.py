#!/usr/bin/env python3
"""
动作模仿系统
通过分析手部运动轨迹和姿态来模仿具体动作
"""

import cv2
import numpy as np
import serial
import serial.tools.list_ports
import time
import threading
import sys
from collections import deque

class ActionMimic:
    """动作模仿器"""
    
    def __init__(self):
        self.arduino = None
        self.camera = None
        self.running = False
        
        # 肤色检测参数
        self.lower_skin = np.array([0, 20, 70], dtype=np.uint8)
        self.upper_skin = np.array([20, 255, 255], dtype=np.uint8)
        
        # 手部跟踪
        self.hand_center_history = deque(maxlen=30)  # 存储手部中心点历史
        self.hand_angle_history = deque(maxlen=30)   # 存储手部角度历史
        self.last_action_time = 0
        
        # 动作识别参数
        self.movement_threshold = 50  # 移动阈值
        self.angle_threshold = 15     # 角度变化阈值
        self.action_cooldown = 2.0    # 动作冷却时间
        
        # 连接Arduino
        self.connect_arduino()
    
    def connect_arduino(self):
        """连接Arduino"""
        ports = serial.tools.list_ports.comports()
        arduino_ports = []
        
        for port in ports:
            if 'usbmodem' in port.device or 'usbserial' in port.device or 'USB' in port.device or 'COM' in port.device:
                arduino_ports.append(port.device)
        
        if arduino_ports:
            try:
                self.arduino = serial.Serial(arduino_ports[0], 9600, timeout=1)
                time.sleep(2)
                print(f"✅ 已连接到Arduino: {arduino_ports[0]}")
            except Exception as e:
                print(f"❌ 无法连接到Arduino: {e}")
                self.arduino = None
        else:
            print("⚠️ 未找到Arduino，将使用模拟模式")
    
    def detect_hand_contour(self, frame):
        """检测手部轮廓"""
        # 转换到HSV色彩空间
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # 创建肤色掩码
        mask = cv2.inRange(hsv, self.lower_skin, self.upper_skin)
        
        # 形态学操作
        kernel = np.ones((3, 3), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=2)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
        
        # 查找轮廓
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if contours:
            # 找到最大轮廓
            max_contour = max(contours, key=cv2.contourArea)
            area = cv2.contourArea(max_contour)
            
            if area > 8000:  # 过滤小区域
                return max_contour, area
        
        return None, 0
    
    def analyze_hand_movement(self, contour):
        """分析手部运动"""
        if contour is None:
            return None, None
        
        # 计算手部中心点
        M = cv2.moments(contour)
        if M["m00"] != 0:
            cx = int(M["m10"] / M["m00"])
            cy = int(M["m01"] / M["m00"])
            center = (cx, cy)
        else:
            return None, None
        
        # 计算手部方向（主方向）
        # 使用PCA分析手部方向
        points = contour.reshape(-1, 2).astype(np.float32)
        mean, eigenvectors = cv2.PCACompute(points, mean=None)
        
        # 计算主方向角度
        angle = np.arctan2(eigenvectors[0][1], eigenvectors[0][0]) * 180 / np.pi
        
        return center, angle
    
    def detect_actions(self, center, angle):
        """检测动作类型"""
        if center is None or angle is None:
            return None
        
        current_time = time.time()
        
        # 添加当前数据到历史记录
        self.hand_center_history.append(center)
        self.hand_angle_history.append(angle)
        
        # 需要足够的历史数据才能分析
        if len(self.hand_center_history) < 10:
            return None
        
        # 检查冷却时间
        if current_time - self.last_action_time < self.action_cooldown:
            return None
        
        # 分析移动模式
        recent_centers = list(self.hand_center_history)[-10:]
        recent_angles = list(self.hand_angle_history)[-10:]
        
        # 计算移动距离
        start_center = recent_centers[0]
        end_center = recent_centers[-1]
        movement_distance = np.sqrt((end_center[0] - start_center[0])**2 + 
                                   (end_center[1] - start_center[1])**2)
        
        # 计算角度变化
        angle_change = abs(recent_angles[-1] - recent_angles[0])
        
        # 检测动作类型
        action = None
        
        # 1. 左右摆动（手腕旋转）
        if movement_distance < self.movement_threshold and angle_change > self.angle_threshold:
            if angle_change > 30:
                action = "6R"  # 手腕旋转
                print(f"🎯 检测到手腕旋转动作 (角度变化: {angle_change:.1f}°)")
        
        # 2. 上下移动
        elif abs(end_center[1] - start_center[1]) > self.movement_threshold:
            if end_center[1] < start_center[1]:
                action = "5"  # 向上移动 - 张开手
                print(f"🎯 检测到向上移动动作 (距离: {abs(end_center[1] - start_center[1]):.1f}px)")
            else:
                action = "0"  # 向下移动 - 握拳
                print(f"🎯 检测到向下移动动作 (距离: {abs(end_center[1] - start_center[1]):.1f}px)")
        
        # 3. 左右移动
        elif abs(end_center[0] - start_center[0]) > self.movement_threshold:
            if end_center[0] < start_center[0]:
                action = "2"  # 向左移动 - 剪刀手
                print(f"🎯 检测到向左移动动作 (距离: {abs(end_center[0] - start_center[0]):.1f}px)")
            else:
                action = "1"  # 向右移动 - 一指
                print(f"🎯 检测到向右移动动作 (距离: {abs(end_center[0] - start_center[0]):.1f}px)")
        
        # 4. 圆形运动（捏合动作）
        elif movement_distance > self.movement_threshold * 2:
            # 检查是否是圆形运动
            center_x = sum(c[0] for c in recent_centers) / len(recent_centers)
            center_y = sum(c[1] for c in recent_centers) / len(recent_centers)
            
            # 计算到中心的平均距离变化
            distances = [np.sqrt((c[0] - center_x)**2 + (c[1] - center_y)**2) for c in recent_centers]
            distance_variance = np.var(distances)
            
            if distance_variance < 1000:  # 低方差表示接近圆形
                action = "7"  # 圆形运动 - 捏合动作
                print(f"🎯 检测到圆形运动 (距离: {movement_distance:.1f}px)")
        
        if action:
            self.last_action_time = current_time
        
        return action
    
    def send_action(self, action):
        """发送动作到Arduino"""
        if self.arduino:
            try:
                command = f"{action}\n"
                self.arduino.write(command.encode())
                print(f"📤 执行动作: {action}")
            except Exception as e:
                print(f"❌ 发送失败: {e}")
    
    def start_camera(self):
        """启动摄像头"""
        self.camera = cv2.VideoCapture(0)
        if not self.camera.isOpened():
            print("❌ 无法打开摄像头")
            return False
        
        print("📷 摄像头已启动")
        print("🎯 动作模仿模式:")
        print("  - 左右摆动 → 手腕旋转")
        print("  - 向上移动 → 张开手")
        print("  - 向下移动 → 握拳")
        print("  - 向左移动 → 剪刀手")
        print("  - 向右移动 → 一指")
        print("  - 圆形运动 → 捏合动作")
        print("按 'q' 退出，按 'r' 重置")
        
        self.running = True
        
        while self.running:
            ret, frame = self.camera.read()
            if not ret:
                continue
            
            # 镜像翻转
            frame = cv2.flip(frame, 1)
            
            # 检测手部
            contour, area = self.detect_hand_contour(frame)
            
            if contour is not None:
                # 绘制轮廓
                cv2.drawContours(frame, [contour], -1, (0, 255, 0), 2)
                
                # 分析手部运动
                center, angle = self.analyze_hand_movement(contour)
                
                if center is not None:
                    # 绘制手部中心点
                    cv2.circle(frame, center, 5, (255, 0, 0), -1)
                    
                    # 绘制运动轨迹
                    if len(self.hand_center_history) > 1:
                        for i in range(1, len(self.hand_center_history)):
                            cv2.line(frame, self.hand_center_history[i-1], 
                                   self.hand_center_history[i], (0, 255, 255), 2)
                    
                    # 检测动作
                    action = self.detect_actions(center, angle)
                    
                    # 显示信息
                    cv2.putText(frame, f"Center: {center}", (10, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    cv2.putText(frame, f"Angle: {angle:.1f}°", (10, 60),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    cv2.putText(frame, f"Area: {area:.0f}", (10, 90),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    
                    if action:
                        cv2.putText(frame, f"Action: {action}", (10, 120),
                                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3)
                        self.send_action(action)
                    
                    # 显示历史轨迹长度
                    cv2.putText(frame, f"Track: {len(self.hand_center_history)}", (10, 150),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            else:
                cv2.putText(frame, "No hand detected", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            
            # 显示当前模式
            cv2.putText(frame, "Action Mimic Mode", (10, frame.shape[0] - 20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            # 显示画面
            cv2.imshow('Action Mimic', frame)
            
            # 按键处理
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('r'):
                self.hand_center_history.clear()
                self.hand_angle_history.clear()
                self.send_action('5')  # 重置为张开
                print("🔄 重置动作")
        
        self.stop_camera()
    
    def stop_camera(self):
        """停止摄像头"""
        self.running = False
        if self.camera:
            self.camera.release()
        cv2.destroyAllWindows()
        print("📷 摄像头已停止")
    
    def close(self):
        """关闭连接"""
        self.stop_camera()
        if self.arduino:
            self.arduino.close()
            print("✅ 已断开Arduino连接")

def main():
    """主函数"""
    print("=" * 50)
    print("🤖 动作模仿系统")
    print("=" * 50)
    print("功能：通过手部运动轨迹模仿具体动作")
    print("操作：")
    print("  - 左右摆动手腕 → 机械手旋转")
    print("  - 向上移动手 → 机械手张开")
    print("  - 向下移动手 → 机械手握拳")
    print("  - 向左移动手 → 机械手剪刀手")
    print("  - 向右移动手 → 机械手一指")
    print("  - 圆形运动 → 机械手捏合")
    print("按 'q' 退出，按 'r' 重置")
    print("=" * 50)
    
    mimic = ActionMimic()
    
    try:
        mimic.start_camera()
    except KeyboardInterrupt:
        print("\n👋 用户中断")
    finally:
        mimic.close()

if __name__ == "__main__":
    main()
