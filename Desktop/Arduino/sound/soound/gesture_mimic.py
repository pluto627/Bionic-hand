#!/usr/bin/env python3
"""
手势模仿程序
实时识别手势并控制Arduino机械手模仿
"""

import cv2
import numpy as np
import serial
import serial.tools.list_ports
import time
import threading
import sys

class GestureMimic:
    """手势模仿器"""
    
    def __init__(self):
        self.arduino = None
        self.camera = None
        self.running = False
        
        # 肤色检测参数
        self.lower_skin = np.array([0, 20, 70], dtype=np.uint8)
        self.upper_skin = np.array([20, 255, 255], dtype=np.uint8)
        
        # 手势历史
        self.gesture_history = []
        self.last_gesture = None
        self.last_send_time = 0  # 添加时间控制
        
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
            
            if area > 8000:  # 提高面积阈值，过滤更多噪声
                return max_contour, area
        
        return None, 0
    
    def analyze_hand_shape(self, contour, area):
        """分析手部形状"""
        # 计算凸包
        hull = cv2.convexHull(contour, returnPoints=False)
        
        # 计算凸缺陷
        defects = cv2.convexityDefects(contour, hull)
        
        if defects is not None:
            # 计算手指数量（基于凸缺陷）
            finger_count = 0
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
                    finger_count += 1
            
            # 基于手指数量和面积判断手势
            if area < 8000:
                return "0"  # 握拳
            elif finger_count == 1:
                return "1"  # 一指
            elif finger_count == 2:
                return "2"  # 二指
            elif finger_count == 3:
                return "3"  # 三指
            elif finger_count == 4:
                return "4"  # 四指
            else:
                return "5"  # 五指张开
        
        # 基于面积判断（调整阈值提高准确度）
        if area < 12000:
            return "0"  # 握拳
        elif area < 18000:
            return "1"  # 一指
        elif area < 24000:
            return "2"  # 二指
        elif area < 30000:
            return "3"  # 三指
        elif area < 36000:
            return "4"  # 四指
        else:
            return "5"  # 五指张开
    
    def send_gesture(self, gesture):
        """发送手势到Arduino"""
        current_time = time.time()
        # 添加时间间隔控制，至少间隔1.5秒
        if (self.arduino and gesture != self.last_gesture and 
            current_time - self.last_send_time > 1.5):
            try:
                command = f"{gesture}\n"
                self.arduino.write(command.encode())
                print(f"📤 发送手势: {gesture}")
                self.last_gesture = gesture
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
        print("按 'q' 退出，按 'r' 重置手势")
        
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
                
                # 分析手势
                gesture = self.analyze_hand_shape(contour, area)
                
                # 添加到历史记录
                self.gesture_history.append(gesture)
                if len(self.gesture_history) > 10:  # 增加历史记录长度
                    self.gesture_history.pop(0)
                
                # 提高准确度：需要连续5次检测到相同手势才发送命令
                if len(self.gesture_history) >= 7:
                    most_common = max(set(self.gesture_history), key=self.gesture_history.count)
                    if self.gesture_history.count(most_common) >= 5:  # 提高到5次
                        self.send_gesture(most_common)
                
                # 显示信息
                cv2.putText(frame, f"Gesture: {gesture}", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                cv2.putText(frame, f"Area: {area:.0f}", (10, 60),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                cv2.putText(frame, f"History: {self.gesture_history[-5:]}", (10, 90),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
                cv2.putText(frame, f"Last Sent: {self.last_gesture}", (10, 120),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 255), 2)
            else:
                cv2.putText(frame, "No hand detected", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            
            # 显示当前模式
            cv2.putText(frame, "Gesture Mimic Mode", (10, frame.shape[0] - 20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            # 显示画面
            cv2.imshow('Gesture Mimic', frame)
            
            # 按键处理
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('r'):
                self.send_gesture('5')  # 重置为张开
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
    print("🤖 手势模仿系统")
    print("=" * 50)
    print("功能：实时识别手势并控制机械手模仿")
    print("操作：")
    print("  - 将手放在摄像头前")
    print("  - 做出手势，机械手会模仿")
    print("  - 按 'q' 退出")
    print("  - 按 'r' 重置手势")
    print("=" * 50)
    
    mimic = GestureMimic()
    
    try:
        mimic.start_camera()
    except KeyboardInterrupt:
        print("\n👋 用户中断")
    finally:
        mimic.close()

if __name__ == "__main__":
    main()
