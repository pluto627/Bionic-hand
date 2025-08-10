#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
实时手势模仿系统
让机械手实时复制您的手势动作
"""

import cv2
import numpy as np
import mediapipe as mp
import serial
import time
import threading
import queue
import math
from collections import deque

class RealTimeMimic:
    def __init__(self, arduino_port='/dev/tty.usbmodem*', baudrate=9600):
        # 初始化MediaPipe
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        
        # Arduino连接
        self.arduino_port = arduino_port
        self.baudrate = baudrate
        self.serial_conn = None
        self.is_connected = False
        
        # 手势参数
        self.finger_states = [0, 0, 0, 0, 0]  # 小指,无名指,中指,食指,大拇指
        self.wrist_angle = 90
        self.last_command = None
        
        # 平滑处理
        self.smoothing_window = 5
        self.finger_history = deque(maxlen=self.smoothing_window)
        self.wrist_history = deque(maxlen=self.smoothing_window)
        
        # 控制参数
        self.update_rate = 0.1  # 100ms更新一次
        self.last_update = 0
        self.min_angle_change = 5  # 最小角度变化阈值
        
        # 状态
        self.is_running = False
        self.debug_mode = False
        
        print("🤖 实时手势模仿系统初始化完成")
        
    def connect_arduino(self):
        """连接Arduino"""
        try:
            import glob
            ports = glob.glob(self.arduino_port)
            if not ports:
                print("❌ 未找到Arduino设备")
                return False
                
            self.serial_conn = serial.Serial(ports[0], self.baudrate, timeout=1)
            time.sleep(2)  # 等待Arduino重启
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
        
    def send_mimic_command(self, finger_states, wrist_angle):
        """发送模仿命令到Arduino"""
        if not self.is_connected:
            return
            
        try:
            # 格式: M:小指,无名指,中指,食指,大拇指,手腕角度
            command = f"M:{','.join(map(str, finger_states))},{wrist_angle}\n"
            self.serial_conn.write(command.encode())
            
            if self.debug_mode:
                print(f"📤 发送: {command.strip()}")
                
        except Exception as e:
            print(f"❌ 发送命令失败: {e}")
            
    def calculate_finger_state(self, landmarks, finger_tip_ids, finger_pip_ids):
        """计算手指状态（0=弯曲，1=伸直）"""
        finger_states = []
        
        for tip_id, pip_id in zip(finger_tip_ids, finger_pip_ids):
            tip = landmarks[tip_id]
            pip = landmarks[pip_id]
            
            # 计算手指是否伸直
            if tip.y < pip.y:  # 指尖在指关节上方
                finger_states.append(1)  # 伸直
            else:
                finger_states.append(0)  # 弯曲
                
        return finger_states
        
    def calculate_wrist_angle(self, landmarks):
        """计算手腕角度"""
        # 使用手腕、中指根部、食指根部计算手腕角度
        wrist = landmarks[0]  # 手腕
        middle_mcp = landmarks[9]  # 中指根部
        index_mcp = landmarks[5]   # 食指根部
        
        # 计算手腕中心点
        wrist_center_x = (middle_mcp.x + index_mcp.x) / 2
        wrist_center_y = (middle_mcp.y + index_mcp.y) / 2
        
        # 计算手腕倾斜角度
        dx = wrist.x - wrist_center_x
        dy = wrist.y - wrist_center_y
        
        if abs(dx) < 0.01:  # 避免除零
            angle = 90
        else:
            angle = math.atan2(dy, dx) * 180 / math.pi
            angle = 90 + angle  # 调整到0-180度范围
            
        # 限制角度范围
        angle = max(0, min(180, angle))
        
        return int(angle)
        
    def smooth_values(self, current_values, history):
        """平滑处理数值"""
        history.append(current_values)
        
        if len(history) < 2:
            return current_values
            
        # 计算平均值
        if isinstance(current_values, list):
            smoothed = []
            for i in range(len(current_values)):
                values = [item[i] for item in history]
                smoothed.append(int(sum(values) / len(values)))
            return smoothed
        else:
            return int(sum(history) / len(history))
            
    def detect_hand_gesture(self, frame):
        """检测手部手势"""
        # 转换为RGB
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
            
        # 手指关键点ID
        finger_tip_ids = [4, 8, 12, 16, 20]  # 大拇指,食指,中指,无名指,小指
        finger_pip_ids = [3, 6, 10, 14, 18]  # 对应的指关节
        
        # 计算手指状态
        finger_states = self.calculate_finger_state(landmarks, finger_tip_ids, finger_pip_ids)
        
        # 计算手腕角度
        wrist_angle = self.calculate_wrist_angle(landmarks)
        
        return finger_states, wrist_angle
        
    def draw_hand_info(self, frame, finger_states, wrist_angle):
        """在画面上绘制手部信息"""
        # 绘制手指状态
        finger_names = ['小指', '无名指', '中指', '食指', '大拇指']
        y_offset = 30
        
        for i, (name, state) in enumerate(zip(finger_names, finger_states)):
            color = (0, 255, 0) if state == 1 else (0, 0, 255)
            status = "张开" if state == 1 else "弯曲"
            cv2.putText(frame, f"{name}: {status}", (10, y_offset + i * 25),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                       
        # 绘制手腕角度
        cv2.putText(frame, f"手腕角度: {wrist_angle}°", (10, y_offset + 150),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
                   
        # 绘制模式信息
        cv2.putText(frame, "实时模仿模式", (10, y_offset + 180),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                   
        return frame
        
    def start_mimic(self):
        """开始实时模仿"""
        if not self.connect_arduino():
            print("❌ 无法连接Arduino，退出")
            return
            
        # 启动摄像头
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            print("❌ 无法打开摄像头")
            return
            
        print("🎮 实时手势模仿已启动")
        print("📝 操作说明:")
        print("  - 将手放在摄像头前")
        print("  - 机械手会实时复制您的手势")
        print("  - 按 'd' 切换调试模式")
        print("  - 按 'q' 退出")
        
        self.is_running = True
        
        try:
            while self.is_running:
                ret, frame = cap.read()
                if not ret:
                    continue
                    
                # 检测手势
                result = self.detect_hand_gesture(frame)
                if result[0] is not None:
                    finger_states, wrist_angle = result
                    
                    # 平滑处理
                    smoothed_fingers = self.smooth_values(finger_states, self.finger_history)
                    smoothed_wrist = self.smooth_values(wrist_angle, self.wrist_history)
                    
                    # 检查是否需要更新
                    current_time = time.time()
                    if current_time - self.last_update >= self.update_rate:
                        # 检查是否有显著变化
                        if (smoothed_fingers != self.finger_states or 
                            abs(smoothed_wrist - self.wrist_angle) > self.min_angle_change):
                            
                            self.finger_states = smoothed_fingers
                            self.wrist_angle = smoothed_wrist
                            
                            # 发送命令
                            self.send_mimic_command(self.finger_states, self.wrist_angle)
                            self.last_update = current_time
                            
                    # 绘制信息
                    frame = self.draw_hand_info(frame, self.finger_states, self.wrist_angle)
                    
                # 显示图像
                cv2.imshow("实时手势模仿", frame)
                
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
            print("👋 实时手势模仿已停止")
            
    def run(self):
        """运行系统"""
        try:
            self.start_mimic()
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
    print("🚀 启动实时手势模仿系统...")
    
    # 创建模仿系统
    mimic_system = RealTimeMimic()
    
    # 运行系统
    mimic_system.run()

if __name__ == "__main__":
    main()
