#!/usr/bin/env python3
"""
AI增强手势复制系统
使用大模型优化手势识别准确度
"""

import cv2
import numpy as np
import serial
import serial.tools.list_ports
import time
import threading
import sys
import json
import requests
from collections import deque
import base64
from PIL import Image
import io

class AIGestureCopy:
    """AI增强手势复制器"""
    
    def __init__(self):
        self.arduino = None
        self.camera = None
        self.running = False
        
        # 肤色检测参数
        self.lower_skin = np.array([0, 20, 70], dtype=np.uint8)
        self.upper_skin = np.array([20, 255, 255], dtype=np.uint8)
        
        # AI分析参数
        self.gesture_history = deque(maxlen=20)  # 手势历史
        self.confidence_threshold = 0.7  # 置信度阈值
        self.stability_threshold = 5  # 稳定性阈值（连续相同手势次数）
        self.last_stable_gesture = None
        self.last_send_time = 0
        self.send_interval = 0.5  # 发送间隔（秒）
        
        # 手部分析参数
        self.finger_tips = []
        self.finger_bases = []
        self.hand_center = None
        self.hand_angle = 0
        
        # AI服务配置
        self.ai_enabled = True
        self.ai_endpoint = "http://localhost:8080/api/chat"  # 使用本地GPT服务
        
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
            
            if area > 10000:  # 提高面积阈值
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
        
        # 计算手部角度
        points = contour.reshape(-1, 2).astype(np.float32)
        mean, eigenvectors = cv2.PCACompute(points, mean=None)
        self.hand_angle = np.arctan2(eigenvectors[0][1], eigenvectors[0][0]) * 180 / np.pi
        
        return self.finger_tips, self.finger_bases, self.hand_center, self.hand_angle
    
    def extract_hand_features(self):
        """提取手部特征"""
        features = {
            'finger_count': len(self.finger_tips),
            'hand_center': self.hand_center,
            'hand_angle': self.hand_angle,
            'finger_tips': self.finger_tips,
            'finger_bases': self.finger_bases
        }
        
        # 计算手指状态
        if self.hand_center and self.finger_tips:
            finger_states = [False, False, False, False, False]  # 小指, 无名指, 中指, 食指, 大拇指
            
            for tip in self.finger_tips:
                distance = np.sqrt((tip[0] - self.hand_center[0])**2 + 
                                  (tip[1] - self.hand_center[1])**2)
                
                if distance > 80:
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
            
            features['finger_states'] = finger_states
        
        return features
    
    def ai_analyze_gesture(self, frame, features):
        """使用AI分析手势"""
        if not self.ai_enabled:
            return self.calculate_finger_states(), 0.8
        
        try:
            # 将图像编码为base64
            _, buffer = cv2.imencode('.jpg', frame)
            img_base64 = base64.b64encode(buffer).decode('utf-8')
            
            # 构建AI分析请求
            analysis_request = {
                "message": f"""
请分析这张手部图像，识别手势并返回JSON格式的结果。

手部特征信息：
- 检测到的指尖数量: {features.get('finger_count', 0)}
- 手部中心位置: {features.get('hand_center', 'None')}
- 手部角度: {features.get('hand_angle', 0):.1f}°
- 手指状态: {features.get('finger_states', [False]*5)}

请返回以下JSON格式：
{{
    "gesture_type": "手势类型描述",
    "finger_states": [小指, 无名指, 中指, 食指, 大拇指],
    "wrist_angle": 手腕角度(0-180),
    "confidence": 置信度(0-1),
    "explanation": "分析说明"
}}

请确保返回的是有效的JSON格式。
                """,
                "files": [{
                    "name": "hand_gesture.jpg",
                    "type": "image/jpeg",
                    "data": img_base64
                }]
            }
            
            # 发送到AI服务
            response = requests.post(self.ai_endpoint, json=analysis_request, timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                if result.get('success'):
                    # 解析AI返回的结果
                    ai_response = result.get('response', '')
                    
                    # 尝试提取JSON
                    try:
                        # 查找JSON部分
                        start_idx = ai_response.find('{')
                        end_idx = ai_response.rfind('}') + 1
                        if start_idx != -1 and end_idx != -1:
                            json_str = ai_response[start_idx:end_idx]
                            ai_result = json.loads(json_str)
                            
                            finger_states = ai_result.get('finger_states', [False]*5)
                            wrist_angle = ai_result.get('wrist_angle', 90)
                            confidence = ai_result.get('confidence', 0.5)
                            
                            return finger_states, confidence
                    except json.JSONDecodeError:
                        print("⚠️ AI返回格式错误，使用传统方法")
                        pass
            
        except Exception as e:
            print(f"⚠️ AI分析失败: {e}")
        
        # 如果AI分析失败，使用传统方法
        return self.calculate_finger_states(), 0.6
    
    def calculate_finger_states(self):
        """传统方法计算手指状态"""
        if not self.finger_tips or not self.hand_center:
            return [False, False, False, False, False]
        
        finger_states = [False, False, False, False, False]
        
        for tip in self.finger_tips:
            distance = np.sqrt((tip[0] - self.hand_center[0])**2 + 
                              (tip[1] - self.hand_center[1])**2)
            
            if distance > 80:
                relative_x = tip[0] - self.hand_center[0]
                relative_y = tip[1] - self.hand_center[1]
                
                if relative_y < -20:
                    if relative_x < -10:
                        finger_states[1] = True
                    elif relative_x > 10:
                        finger_states[3] = True
                    else:
                        finger_states[2] = True
                elif relative_y > 20:
                    if relative_x < -10:
                        finger_states[0] = True
                    else:
                        finger_states[4] = True
        
        return finger_states
    
    def calculate_wrist_angle(self):
        """计算手腕角度"""
        normalized_angle = (self.hand_angle + 180) % 360
        servo_angle = int((normalized_angle / 360) * 180)
        return max(0, min(180, servo_angle))
    
    def is_gesture_stable(self, finger_states):
        """检查手势是否稳定"""
        # 将手势转换为字符串以便比较
        gesture_str = str(finger_states)
        self.gesture_history.append(gesture_str)
        
        # 检查最近的手势是否一致
        if len(self.gesture_history) >= self.stability_threshold:
            recent_gestures = list(self.gesture_history)[-self.stability_threshold:]
            if len(set(recent_gestures)) == 1:  # 所有手势都相同
                return True
        
        return False
    
    def send_gesture_copy(self, finger_states, wrist_angle, confidence):
        """发送手势复制命令"""
        current_time = time.time()
        
        # 检查时间间隔和置信度
        if (current_time - self.last_send_time < self.send_interval or 
            confidence < self.confidence_threshold):
            return
        
        # 检查手势稳定性
        if not self.is_gesture_stable(finger_states):
            return
        
        # 检查手势是否发生变化
        if finger_states == self.last_stable_gesture:
            return
        
        if self.arduino:
            try:
                command = f"M:{int(finger_states[0])},{int(finger_states[1])},{int(finger_states[2])},{int(finger_states[3])},{int(finger_states[4])},{wrist_angle}\n"
                self.arduino.write(command.encode())
                print(f"📤 AI复制手势: {finger_states} 手腕:{wrist_angle}° 置信度:{confidence:.2f}")
                self.last_stable_gesture = finger_states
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
        print("🤖 AI增强手势复制模式:")
        print("  - 使用AI模型提高识别准确度")
        print("  - 手势稳定性检查")
        print("  - 置信度过滤")
        print("按 'q' 退出，按 'r' 重置，按 'a' 切换AI模式")
        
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
                    
                    # 提取特征
                    features = self.extract_hand_features()
                    
                    # AI分析手势
                    finger_states, confidence = self.ai_analyze_gesture(frame, features)
                    wrist_angle = self.calculate_wrist_angle()
                    
                    # 发送手势复制命令
                    self.send_gesture_copy(finger_states, wrist_angle, confidence)
                    
                    # 显示信息
                    cv2.putText(frame, f"Center: {center}", (10, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    cv2.putText(frame, f"Angle: {angle:.1f}°", (10, 60),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    cv2.putText(frame, f"Wrist: {wrist_angle}°", (10, 90),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    cv2.putText(frame, f"Confidence: {confidence:.2f}", (10, 120),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    
                    # 显示手指状态
                    finger_names = ["小指", "无名指", "中指", "食指", "大拇指"]
                    y_pos = 150
                    for i, (name, state) in enumerate(zip(finger_names, finger_states)):
                        color = (0, 255, 0) if state else (0, 0, 255)
                        status = "张开" if state else "收拢"
                        cv2.putText(frame, f"{name}: {status}", (10, y_pos),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                        y_pos += 25
                    
                    # 显示AI状态
                    ai_status = "AI: 启用" if self.ai_enabled else "AI: 禁用"
                    cv2.putText(frame, ai_status, (10, y_pos),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
                    
                    # 显示稳定性
                    stability = len(set(list(self.gesture_history)[-5:])) if len(self.gesture_history) >= 5 else 0
                    cv2.putText(frame, f"Stability: {stability}/5", (10, y_pos + 25),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            else:
                cv2.putText(frame, "No hand detected", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            
            # 显示当前模式
            cv2.putText(frame, "AI Gesture Copy Mode", (10, frame.shape[0] - 20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            # 显示画面
            cv2.imshow('AI Gesture Copy', frame)
            
            # 按键处理
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('r'):
                self.gesture_history.clear()
                self.last_stable_gesture = None
                self.send_gesture_copy([True, True, True, True, True], 90, 1.0)
                print("🔄 重置手势")
            elif key == ord('a'):
                self.ai_enabled = not self.ai_enabled
                print(f"🤖 AI模式: {'启用' if self.ai_enabled else '禁用'}")
        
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
    print("🤖 AI增强手势复制系统")
    print("=" * 50)
    print("功能：使用AI模型优化手势识别准确度")
    print("特点：")
    print("  - AI模型分析手势")
    print("  - 手势稳定性检查")
    print("  - 置信度过滤")
    print("  - 降低误识别率")
    print("操作：")
    print("  - 将手放在摄像头前")
    print("  - AI会分析并复制您的手势")
    print("  - 按 'q' 退出，按 'r' 重置，按 'a' 切换AI模式")
    print("=" * 50)
    
    ai_copy = AIGestureCopy()
    
    try:
        ai_copy.start_camera()
    except KeyboardInterrupt:
        print("\n👋 用户中断")
    finally:
        ai_copy.close()

if __name__ == "__main__":
    main()
