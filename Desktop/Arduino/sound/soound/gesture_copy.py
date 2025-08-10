#!/usr/bin/env python3
"""
手势复制系统
让机械手完全复制用户的手势动作
"""

import cv2
import numpy as np
import serial
import serial.tools.list_ports
import time
import threading
import sys
from collections import deque

class GestureCopy:
    """手势复制器"""
    
    def __init__(self):
        self.arduino = None
        self.camera = None
        self.running = False
        
        # 肤色检测参数
        self.lower_skin = np.array([0, 20, 70], dtype=np.uint8)
        self.upper_skin = np.array([20, 255, 255], dtype=np.uint8)
        
        # 手部分析参数
        self.finger_tips = []  # 指尖位置
        self.finger_bases = []  # 指根位置
        self.hand_center = None  # 手部中心
        self.hand_angle = 0  # 手部角度
        
        # 控制参数
        self.last_send_time = 0
        self.send_interval = 0.1  # 发送间隔（秒）
        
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
    
    def analyze_hand_structure(self, contour):
        """分析手部结构"""
        if contour is None:
            return None, None, None, None
        
        # 计算手部中心
        M = cv2.moments(contour)
        if M["m00"] != 0:
            cx = int(M["m10"] / M["m00"])
            cy = int(M["m01"] / M["m00"])
            self.hand_center = (cx, cy)
        else:
            return None, None, None, None
        
        # 计算凸包和凸缺陷
        hull = cv2.convexHull(contour, returnPoints=False)
        defects = cv2.convexityDefects(contour, hull)
        
        # 找到指尖和指根
        self.finger_tips = []
        self.finger_bases = []
        
        if defects is not None:
            for i in range(defects.shape[0]):
                s, e, f, d = defects[i, 0]
                start = tuple(contour[s][0])
                end = tuple(contour[e][0])
                far = tuple(contour[f][0])
                
                # 计算角度
                a = np.sqrt((end[0] - start[0])**2 + (end[1] - start[1])**2)
                b = np.sqrt((far[0] - start[0])**2 + (far[1] - start[1])**2)
                c = np.sqrt((end[0] - far[0])**2 + (end[1] - far[1])**2)
                
                angle = np.arccos((b**2 + c**2 - a**2)/(2*b*c)) * 57
                
                # 如果角度小于90度，认为是手指
                if angle <= 90:
                    self.finger_tips.append(end)
                    self.finger_bases.append(start)
        
        # 计算手部角度（基于主方向）
        points = contour.reshape(-1, 2).astype(np.float32)
        mean, eigenvectors = cv2.PCACompute(points, mean=None)
        self.hand_angle = np.arctan2(eigenvectors[0][1], eigenvectors[0][0]) * 180 / np.pi
        
        return self.finger_tips, self.finger_bases, self.hand_center, self.hand_angle
    
    def calculate_finger_states(self):
        """计算每个手指的状态"""
        if not self.finger_tips or not self.hand_center:
            return [False, False, False, False, False]  # 默认所有手指收拢
        
        # 计算每个手指的弯曲程度
        finger_states = [False, False, False, False, False]  # 小指, 无名指, 中指, 食指, 大拇指
        
        # 基于指尖到中心的距离判断手指状态
        for tip in self.finger_tips:
            # 计算指尖到中心的距离
            distance = np.sqrt((tip[0] - self.hand_center[0])**2 + 
                              (tip[1] - self.hand_center[1])**2)
            
            # 根据距离判断是哪个手指
            # 这里需要根据实际测试调整阈值
            if distance > 80:  # 距离较远，认为是伸出的手指
                # 根据指尖位置判断是哪个手指
                relative_x = tip[0] - self.hand_center[0]
                relative_y = tip[1] - self.hand_center[1]
                
                # 基于位置判断手指
                if relative_y < -20:  # 上方的手指
                    if relative_x < -10:
                        finger_states[1] = True  # 无名指
                    elif relative_x > 10:
                        finger_states[3] = True  # 食指
                    else:
                        finger_states[2] = True  # 中指
                elif relative_y > 20:  # 下方的手指
                    if relative_x < -10:
                        finger_states[0] = True  # 小指
                    else:
                        finger_states[4] = True  # 大拇指
        
        return finger_states
    
    def calculate_wrist_angle(self):
        """计算手腕角度"""
        # 将手部角度映射到舵机角度范围
        # 手部角度范围：-180到180度
        # 舵机角度范围：0到180度
        
        # 标准化角度到0-180度
        normalized_angle = (self.hand_angle + 180) % 360
        servo_angle = int((normalized_angle / 360) * 180)
        
        # 限制在舵机范围内
        servo_angle = max(0, min(180, servo_angle))
        
        return servo_angle
    
    def send_gesture_copy(self, finger_states, wrist_angle):
        """发送手势复制命令"""
        current_time = time.time()
        
        if current_time - self.last_send_time < self.send_interval:
            return
        
        if self.arduino:
            try:
                # 格式: M:小指,无名指,中指,食指,大拇指,手腕
                command = f"M:{int(finger_states[0])},{int(finger_states[1])},{int(finger_states[2])},{int(finger_states[3])},{int(finger_states[4])},{wrist_angle}\n"
                self.arduino.write(command.encode())
                print(f"📤 复制手势: {finger_states} 手腕:{wrist_angle}°")
                self.last_send_time = current_time
            except Exception as e:
                print(f"❌ 发送失败: {e}")
    
    def start_camera(self):
        """启动摄像头"""
        self.camera = cv2.VideoCapture(0)
        if not self.camera.isOpened():
            print("❌ 无法打开摄像头")
            return False
        
        print("📷 摄像头已启动")
        print("🎯 手势复制模式:")
        print("  - 机械手会完全复制您的手势")
        print("  - 包括手指弯曲和手腕角度")
        print("  - 实时同步您的动作")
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
                
                # 分析手部结构
                tips, bases, center, angle = self.analyze_hand_structure(contour)
                
                if center is not None:
                    # 绘制手部中心
                    cv2.circle(frame, center, 5, (255, 0, 0), -1)
                    
                    # 绘制指尖
                    for tip in self.finger_tips:
                        cv2.circle(frame, tip, 3, (0, 0, 255), -1)
                    
                    # 绘制指根
                    for base in self.finger_bases:
                        cv2.circle(frame, base, 3, (255, 255, 0), -1)
                    
                    # 计算手指状态
                    finger_states = self.calculate_finger_states()
                    wrist_angle = self.calculate_wrist_angle()
                    
                    # 发送手势复制命令
                    self.send_gesture_copy(finger_states, wrist_angle)
                    
                    # 显示信息
                    cv2.putText(frame, f"Center: {center}", (10, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    cv2.putText(frame, f"Angle: {angle:.1f}°", (10, 60),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    cv2.putText(frame, f"Wrist: {wrist_angle}°", (10, 90),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    
                    # 显示手指状态
                    finger_names = ["小指", "无名指", "中指", "食指", "大拇指"]
                    y_pos = 120
                    for i, (name, state) in enumerate(zip(finger_names, finger_states)):
                        color = (0, 255, 0) if state else (0, 0, 255)
                        status = "张开" if state else "收拢"
                        cv2.putText(frame, f"{name}: {status}", (10, y_pos),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                        y_pos += 25
                    
                    # 显示检测到的指尖数量
                    cv2.putText(frame, f"Tips: {len(self.finger_tips)}", (10, y_pos),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            else:
                cv2.putText(frame, "No hand detected", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            
            # 显示当前模式
            cv2.putText(frame, "Gesture Copy Mode", (10, frame.shape[0] - 20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            # 显示画面
            cv2.imshow('Gesture Copy', frame)
            
            # 按键处理
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('r'):
                # 重置为张开状态
                self.send_gesture_copy([True, True, True, True, True], 90)
                print("🔄 重置手势")
        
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
    print("🤖 手势复制系统")
    print("=" * 50)
    print("功能：机械手完全复制您的手势动作")
    print("特点：")
    print("  - 实时分析手指弯曲状态")
    print("  - 复制手腕角度")
    print("  - 完全同步您的动作")
    print("操作：")
    print("  - 将手放在摄像头前")
    print("  - 机械手会实时复制您的手势")
    print("  - 按 'q' 退出，按 'r' 重置")
    print("=" * 50)
    
    copy_system = GestureCopy()
    
    try:
        copy_system.start_camera()
    except KeyboardInterrupt:
        print("\n👋 用户中断")
    finally:
        copy_system.close()

if __name__ == "__main__":
    main()
