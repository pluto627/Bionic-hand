#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
高级手势识别系统
能够识别各种手势并转换为机械手动作
"""

import cv2
import numpy as np
import mediapipe as mp
import serial
import time
import math
from collections import deque

class AdvancedGestureRecognition:
    def __init__(self, arduino_port='/dev/tty.usbmodem*', baudrate=9600):
        # 初始化MediaPipe
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.8,
            min_tracking_confidence=0.7
        )
        
        # Arduino连接
        self.arduino_port = arduino_port
        self.baudrate = baudrate
        self.serial_conn = None
        self.is_connected = False
        
        # 手势识别参数
        self.gesture_history = deque(maxlen=10)
        self.last_gesture = None
        self.gesture_stable_frames = 0
        self.required_stable_frames = 8
        
        # 手势映射
        self.gesture_mapping = {
            'fist': '0',           # 握拳
            'point': '1',          # 食指指向
            'peace': '2',          # 剪刀手
            'three': '3',          # 三指
            'four': '4',           # 四指
            'open': '5',           # 五指张开
            'phone': '6',          # 电话手势
            'pinch': '7',          # 捏合手势
            'gun': '8',            # 手枪手势
            'hook': '9',           # 钩状食指
            'thumbs_up': 'thumbs', # 大拇指向上
            'thumbs_down': 'thumbs_down', # 大拇指向下
            'wave': 'WAVE',        # 挥手
            'clap': 'CLAP',        # 鼓掌
            'ok': 'OK'             # OK手势
        }
        
        # 状态
        self.is_running = False
        self.debug_mode = False
        
        print("🎯 高级手势识别系统初始化完成")
        
    def connect_arduino(self):
        """连接Arduino"""
        try:
            import glob
            ports = glob.glob(self.arduino_port)
            if not ports:
                print("❌ 未找到Arduino设备")
                return False
                
            self.serial_conn = serial.Serial(ports[0], self.baudrate, timeout=1)
            time.sleep(2)
            self.is_connected = True
            print(f"✅ 已连接到Arduino: {ports[0]}")
            return True
            
        except Exception as e:
            print(f"❌ 连接失败: {e}")
            return False
            
    def disconnect_arduino(self):
        """断开Arduino连接"""
        if self.serial_conn:
            self.serial_conn.close()
            self.serial_conn = None
        self.is_connected = False
        print("🔌 已断开Arduino连接")
        
    def send_command(self, command):
        """发送命令到Arduino"""
        if not self.is_connected:
            return
            
        try:
            self.serial_conn.write(f"{command}\n".encode())
            if self.debug_mode:
                print(f"📤 发送命令: {command}")
        except Exception as e:
            print(f"❌ 发送命令失败: {e}")
            
    def calculate_distance(self, point1, point2):
        """计算两点间距离"""
        return math.sqrt((point1['x'] - point2['x'])**2 + (point1['y'] - point2['y'])**2)
        
    def calculate_angle(self, point1, point2, point3):
        """计算三点间角度"""
        a = self.calculate_distance(point2, point3)
        b = self.calculate_distance(point1, point3)
        c = self.calculate_distance(point1, point2)
        
        if a == 0 or b == 0:
            return 0
            
        cos_angle = (a**2 + b**2 - c**2) / (2 * a * b)
        cos_angle = max(-1, min(1, cos_angle))  # 限制范围
        return math.acos(cos_angle) * 180 / math.pi
        
    def get_finger_state(self, landmarks, finger_tip_id, finger_pip_id, finger_mcp_id):
        """获取手指状态"""
        tip = landmarks[finger_tip_id]
        pip = landmarks[finger_pip_id]
        mcp = landmarks[finger_mcp_id]
        
        # 计算手指弯曲角度
        angle = self.calculate_angle(tip, pip, mcp)
        
        # 判断手指是否伸直
        if angle > 160:  # 角度大于160度认为是伸直
            return 1
        else:
            return 0
            
    def recognize_gesture(self, landmarks):
        """识别手势"""
        # 手指关键点ID
        thumb_tip, thumb_ip, thumb_mcp = 4, 3, 2
        index_tip, index_pip, index_mcp = 8, 6, 5
        middle_tip, middle_pip, middle_mcp = 12, 10, 9
        ring_tip, ring_pip, ring_mcp = 16, 14, 13
        pinky_tip, pinky_pip, pinky_mcp = 20, 18, 17
        
        # 获取各手指状态
        thumb_state = self.get_finger_state(landmarks, thumb_tip, thumb_ip, thumb_mcp)
        index_state = self.get_finger_state(landmarks, index_tip, index_pip, index_mcp)
        middle_state = self.get_finger_state(landmarks, middle_tip, middle_pip, middle_mcp)
        ring_state = self.get_finger_state(landmarks, ring_tip, ring_pip, ring_mcp)
        pinky_state = self.get_finger_state(landmarks, pinky_tip, pinky_pip, pinky_mcp)
        
        finger_states = [pinky_state, ring_state, middle_state, index_state, thumb_state]
        
        # 手势识别逻辑
        gesture = self.classify_gesture(finger_states, landmarks)
        
        return gesture, finger_states
        
    def classify_gesture(self, finger_states, landmarks):
        """分类手势"""
        pinky, ring, middle, index, thumb = finger_states
        
        # 基础手势识别
        if all(state == 0 for state in finger_states):
            return 'fist'  # 握拳
            
        if all(state == 1 for state in finger_states):
            return 'open'  # 五指张开
            
        # 数字手势
        if finger_states == [0, 0, 0, 1, 0]:
            return 'point'  # 食指指向
            
        if finger_states == [0, 0, 1, 1, 0]:
            return 'peace'  # 剪刀手
            
        if finger_states == [0, 1, 1, 1, 0]:
            return 'three'  # 三指
            
        if finger_states == [1, 1, 1, 1, 0]:
            return 'four'  # 四指
            
        if finger_states == [1, 0, 0, 0, 1]:
            return 'phone'  # 电话手势
            
        if finger_states == [0, 0, 1, 1, 1]:
            return 'pinch'  # 捏合手势
            
        if finger_states == [0, 0, 0, 1, 1]:
            return 'gun'  # 手枪手势
            
        # 特殊手势识别
        gesture = self.recognize_special_gestures(landmarks, finger_states)
        if gesture:
            return gesture
            
        # 默认返回张开手势
        return 'open'
        
    def recognize_special_gestures(self, landmarks, finger_states):
        """识别特殊手势"""
        # 大拇指向上/向下
        thumb_tip = landmarks[4]
        thumb_mcp = landmarks[2]
        
        if finger_states == [0, 0, 0, 0, 1]:  # 只有大拇指伸直
            if thumb_tip['y'] < thumb_mcp['y']:
                return 'thumbs_up'
            else:
                return 'thumbs_down'
                
        # OK手势（大拇指和食指形成圆圈）
        if finger_states == [0, 0, 0, 0, 0]:  # 所有手指弯曲
            thumb_tip = landmarks[4]
            index_tip = landmarks[8]
            distance = self.calculate_distance(thumb_tip, index_tip)
            
            if distance < 0.05:  # 距离很近，可能是OK手势
                return 'ok'
                
        return None
        
    def detect_hand(self, frame):
        """检测手部"""
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb_frame)
        
        if not results.multi_hand_landmarks:
            return None, None
            
        # 获取手部关键点
        hand_landmarks = results.multi_hand_landmarks[0]
        landmarks = []
        
        for landmark in hand_landmarks.landmark:
            landmarks.append({
                'x': landmark.x,
                'y': landmark.y,
                'z': landmark.z
            })
            
        return landmarks, hand_landmarks
        
    def draw_gesture_info(self, frame, gesture, finger_states, confidence):
        """在画面上绘制手势信息"""
        # 绘制手势名称
        gesture_name = self.gesture_mapping.get(gesture, gesture)
        cv2.putText(frame, f"手势: {gesture_name}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
                   
        # 绘制置信度
        cv2.putText(frame, f"置信度: {confidence:.1f}%", (10, 60),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
                   
        # 绘制手指状态
        finger_names = ['小指', '无名指', '中指', '食指', '大拇指']
        y_offset = 90
        
        for i, (name, state) in enumerate(zip(finger_names, finger_states)):
            color = (0, 255, 0) if state == 1 else (0, 0, 255)
            status = "张开" if state == 1 else "弯曲"
            cv2.putText(frame, f"{name}: {status}", (10, y_offset + i * 25),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
                       
        # 绘制模式信息
        cv2.putText(frame, "高级手势识别模式", (10, y_offset + 150),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                   
        return frame
        
    def start_recognition(self):
        """开始手势识别"""
        if not self.connect_arduino():
            print("❌ 无法连接Arduino，退出")
            return
            
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            print("❌ 无法打开摄像头")
            return
            
        print("🎮 高级手势识别已启动")
        print("📝 操作说明:")
        print("  - 将手放在摄像头前")
        print("  - 系统会识别您的手势并控制机械手")
        print("  - 按 'd' 切换调试模式")
        print("  - 按 'q' 退出")
        
        self.is_running = True
        
        try:
            while self.is_running:
                ret, frame = cap.read()
                if not ret:
                    continue
                    
                # 检测手部
                result = self.detect_hand(frame)
                if result[0] is not None:
                    landmarks, hand_landmarks = result
                    
                    # 识别手势
                    gesture, finger_states = self.recognize_gesture(landmarks)
                    
                    # 计算置信度（基于手势稳定性）
                    if gesture == self.last_gesture:
                        self.gesture_stable_frames += 1
                    else:
                        self.gesture_stable_frames = 0
                        
                    confidence = min(100, (self.gesture_stable_frames / self.required_stable_frames) * 100)
                    
                    # 如果手势稳定且置信度高，发送命令
                    if (self.gesture_stable_frames >= self.required_stable_frames and 
                        confidence > 80 and gesture != self.last_gesture):
                        
                        command = self.gesture_mapping.get(gesture, gesture)
                        self.send_command(command)
                        self.last_gesture = gesture
                        
                        if self.debug_mode:
                            print(f"🎯 识别手势: {gesture} -> 命令: {command}")
                    
                    # 绘制手部关键点
                    self.mp_drawing.draw_landmarks(frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS)
                    
                    # 绘制信息
                    frame = self.draw_gesture_info(frame, gesture, finger_states, confidence)
                    
                # 显示图像
                cv2.imshow("高级手势识别", frame)
                
                # 键盘控制
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key == ord('d'):
                    self.debug_mode = not self.debug_mode
                    print(f"🔧 调试模式: {'开启' if self.debug_mode else '关闭'}")
                    
        except KeyboardInterrupt:
            print("\n⏹️  程序被用户中断")
        finally:
            self.is_running = False
            cap.release()
            cv2.destroyAllWindows()
            self.disconnect_arduino()
            print("👋 高级手势识别已停止")
            
    def run(self):
        """运行系统"""
        try:
            self.start_recognition()
        except Exception as e:
            print(f"❌ 运行错误: {e}")
        finally:
            self.cleanup()
            
    def cleanup(self):
        """清理资源"""
        self.is_running = False
        if self.hands:
            self.hands.close()
        self.disconnect_arduino()

def main():
    """主函数"""
    print("🚀 启动高级手势识别系统...")
    
    # 创建识别系统
    recognition_system = AdvancedGestureRecognition()
    
    # 运行系统
    recognition_system.run()

if __name__ == "__main__":
    main()
