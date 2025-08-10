#!/usr/bin/env python3
"""
手势识别系统
使用OpenCV和深度学习模型提升手势识别准确度
"""

import cv2
import numpy as np
import mediapipe as mp
import serial
import time
import json
import threading
import queue
import os
from datetime import datetime
import torch
import torch.nn as nn
import torch.nn.functional as F

# MediaPipe手部检测
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

class HandGestureNet(nn.Module):
    """深度学习手势识别网络"""
    
    def __init__(self, input_size=63, hidden_size=128, num_classes=11):
        super(HandGestureNet, self).__init__()
        self.fc1 = nn.Linear(input_size, hidden_size)
        self.fc2 = nn.Linear(hidden_size, hidden_size)
        self.fc3 = nn.Linear(hidden_size, 64)
        self.fc4 = nn.Linear(64, num_classes)
        self.dropout = nn.Dropout(0.2)
        
    def forward(self, x):
        x = F.relu(self.fc1(x))
        x = self.dropout(x)
        x = F.relu(self.fc2(x))
        x = self.dropout(x)
        x = F.relu(self.fc3(x))
        x = self.fc4(x)
        return F.softmax(x, dim=1)

class GestureRecognizer:
    """高精度手势识别器"""
    
    def __init__(self, model_path=None):
        # 初始化MediaPipe
        self.hands = mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        
        # 手势名称映射
        self.gesture_names = {
            0: "0",  # 握拳
            1: "1",  # 食指
            2: "2",  # 剪刀手
            3: "3",  # 三指
            4: "4",  # 四指
            5: "5",  # 五指张开
            6: "6",  # 电话手势
            7: "7",  # 三指捏合
            8: "8",  # 手枪手势
            9: "9",  # 钩状食指
            10: "10" # 握拳（中国10）
        }
        
        # 初始化深度学习模型
        self.model = HandGestureNet()
        
        # 加载预训练模型（如果存在）
        if model_path and os.path.exists(model_path):
            self.model.load_state_dict(torch.load(model_path))
            print(f"已加载模型: {model_path}")
        else:
            print("使用新模型，将使用规则基础识别")
            
        self.model.eval()
        
        # 手势历史记录（用于平滑）
        self.gesture_history = []
        self.history_size = 5
        
    def extract_hand_features(self, landmarks):
        """提取手部特征向量"""
        features = []
        
        # 提取21个关键点的3D坐标
        for landmark in landmarks.landmark:
            features.extend([landmark.x, landmark.y, landmark.z])
            
        return np.array(features, dtype=np.float32)
    
    def calculate_finger_angles(self, landmarks):
        """计算手指弯曲角度"""
        angles = []
        
        # 手指关节索引
        finger_joints = [
            [0, 1, 2, 3, 4],     # 大拇指
            [0, 5, 6, 7, 8],     # 食指
            [0, 9, 10, 11, 12],  # 中指
            [0, 13, 14, 15, 16], # 无名指
            [0, 17, 18, 19, 20]  # 小拇指
        ]
        
        for joints in finger_joints:
            # 计算每个手指的弯曲角度
            points = []
            for j in joints[1:]:  # 跳过手腕
                x = landmarks.landmark[j].x
                y = landmarks.landmark[j].y
                points.append([x, y])
            
            # 计算指尖到指根的距离作为弯曲度
            if len(points) >= 2:
                dist = np.linalg.norm(np.array(points[-1]) - np.array(points[0]))
                angles.append(dist)
            else:
                angles.append(0)
                
        return angles
    
    def rule_based_recognition(self, landmarks):
        """基于规则的手势识别（备用方案）"""
        # 计算手指状态
        finger_up = []
        
        # 大拇指（特殊处理）
        if landmarks.landmark[4].x > landmarks.landmark[3].x:
            finger_up.append(1)
        else:
            finger_up.append(0)
            
        # 其他四指
        tips = [8, 12, 16, 20]
        pips = [6, 10, 14, 18]
        
        for tip, pip in zip(tips, pips):
            if landmarks.landmark[tip].y < landmarks.landmark[pip].y:
                finger_up.append(1)
            else:
                finger_up.append(0)
        
        # 识别手势
        total_fingers = sum(finger_up)
        
        # 特殊手势判断
        if total_fingers == 0:
            return 0  # 握拳
        elif total_fingers == 1:
            if finger_up[1]:  # 只有食指
                return 1
            elif finger_up[0]:  # 只有大拇指
                return 10
        elif total_fingers == 2:
            if finger_up[1] and finger_up[2]:  # 食指和中指
                return 2
            elif finger_up[0] and finger_up[4]:  # 大拇指和小拇指
                return 6
            elif finger_up[0] and finger_up[1]:  # 大拇指和食指
                return 8
        elif total_fingers == 3:
            if finger_up[1] and finger_up[2] and finger_up[3]:  # 食中无名指
                return 3
            elif finger_up[0] and finger_up[1] and finger_up[2]:  # 大拇指食指中指
                # 检查是否捏合
                thumb_tip = landmarks.landmark[4]
                index_tip = landmarks.landmark[8]
                middle_tip = landmarks.landmark[12]
                
                # 计算三指之间的距离
                dist1 = np.linalg.norm(np.array([thumb_tip.x, thumb_tip.y]) - 
                                      np.array([index_tip.x, index_tip.y]))
                dist2 = np.linalg.norm(np.array([thumb_tip.x, thumb_tip.y]) - 
                                      np.array([middle_tip.x, middle_tip.y]))
                
                if dist1 < 0.1 and dist2 < 0.1:
                    return 7  # 三指捏合
        elif total_fingers == 4:
            if not finger_up[0]:  # 除大拇指外四指
                return 4
        elif total_fingers == 5:
            return 5  # 五指张开
            
        # 特殊情况：食指弯曲
        if finger_up[1] == 0 and finger_up[2] == 0 and finger_up[3] == 0 and finger_up[4] == 0:
            # 检查食指是否半弯
            index_tip_y = landmarks.landmark[8].y
            index_pip_y = landmarks.landmark[6].y
            index_mcp_y = landmarks.landmark[5].y
            
            if index_pip_y < index_tip_y < index_mcp_y:
                return 9  # 钩状食指
                
        return -1  # 未识别
    
    def recognize_gesture(self, frame):
        """识别手势"""
        # 转换为RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb_frame)
        
        if results.multi_hand_landmarks:
            hand_landmarks = results.multi_hand_landmarks[0]
            
            # 绘制手部关键点
            mp_drawing.draw_landmarks(
                frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            
            # 提取特征
            features = self.extract_hand_features(hand_landmarks)
            
            # 使用深度学习模型预测
            with torch.no_grad():
                features_tensor = torch.FloatTensor(features).unsqueeze(0)
                prediction = self.model(features_tensor)
                confidence = torch.max(prediction).item()
                gesture_id = torch.argmax(prediction).item()
            
            # 如果置信度低，使用规则基础方法
            if confidence < 0.6:
                gesture_id = self.rule_based_recognition(hand_landmarks)
                confidence = 0.8 if gesture_id != -1 else 0.0
            
            # 手势平滑（使用历史记录）
            if gesture_id != -1:
                self.gesture_history.append(gesture_id)
                if len(self.gesture_history) > self.history_size:
                    self.gesture_history.pop(0)
                
                # 投票决定最终手势
                if len(self.gesture_history) >= 3:
                    from collections import Counter
                    most_common = Counter(self.gesture_history).most_common(1)[0]
                    if most_common[1] >= 3:  # 至少3次相同
                        final_gesture = most_common[0]
                        return final_gesture, confidence, hand_landmarks
            
            return gesture_id, confidence, hand_landmarks
        
        return None, 0, None
    
    def train_on_sample(self, features, label):
        """在线学习：根据用户反馈训练模型"""
        self.model.train()
        
        # 简单的在线学习
        optimizer = torch.optim.Adam(self.model.parameters(), lr=0.001)
        criterion = nn.CrossEntropyLoss()
        
        features_tensor = torch.FloatTensor(features).unsqueeze(0)
        label_tensor = torch.LongTensor([label])
        
        # 训练步骤
        optimizer.zero_grad()
        output = self.model(features_tensor)
        loss = criterion(output, label_tensor)
        loss.backward()
        optimizer.step()
        
        self.model.eval()
        print(f"在线学习完成: 手势{label}, 损失: {loss.item():.4f}")

class ArduinoController:
    """Arduino串口控制器"""
    
    def __init__(self, port='/dev/cu.usbmodem14201', baudrate=9600):
        try:
            self.serial = serial.Serial(port, baudrate, timeout=1)
            time.sleep(2)  # 等待Arduino初始化
            print(f"已连接到Arduino: {port}")
        except Exception as e:
            print(f"无法连接到Arduino: {e}")
            self.serial = None
            
        self.command_queue = queue.Queue()
        self.running = True
        
        # 启动命令发送线程
        self.send_thread = threading.Thread(target=self._send_commands)
        self.send_thread.start()
        
    def _send_commands(self):
        """命令发送线程"""
        while self.running:
            try:
                if not self.command_queue.empty():
                    command = self.command_queue.get()
                    if self.serial:
                        self.serial.write(f"{command}\n".encode())
                        print(f"发送命令: {command}")
                time.sleep(0.1)
            except Exception as e:
                print(f"发送命令错误: {e}")
                
    def send_gesture(self, gesture_id, mode="normal"):
        """发送手势命令
        mode: "normal" - 普通显示, "rotate" - 旋转手腕
        """
        if gesture_id == 6 and mode == "rotate":
            # 特殊命令：数字6并旋转手腕
            command = "6R"  # R表示旋转
        else:
            command = str(gesture_id)
            
        self.command_queue.put(command)
        
    def send_mimic(self, finger_states, wrist_angle=90):
        """发送模仿模式命令"""
        # 格式: M:小指,无名指,中指,食指,大拇指,手腕
        command = f"M:{finger_states[4]},{finger_states[3]},{finger_states[2]},{finger_states[1]},{finger_states[0]},{wrist_angle}"
        self.command_queue.put(command)
        
    def close(self):
        """关闭连接"""
        self.running = False
        if self.send_thread:
            self.send_thread.join()
        if self.serial:
            self.serial.close()

class HandControlSystem:
    """手势控制系统主类"""
    
    def __init__(self, arduino_port='/dev/cu.usbmodem14201'):
        self.recognizer = GestureRecognizer()
        self.arduino = ArduinoController(arduino_port)
        self.running = False
        
        # 手势模式
        self.mode = "recognition"  # "recognition" 或 "mimic"
        self.six_mode = "normal"    # "normal" 或 "rotate"
        
        # 性能统计
        self.fps = 0
        self.recognition_count = 0
        self.accuracy_history = []
        
    def set_six_mode(self, mode):
        """设置数字6的模式"""
        self.six_mode = mode
        print(f"数字6模式设置为: {mode}")
        
    def start_camera(self):
        """启动摄像头识别"""
        cap = cv2.VideoCapture(0)
        self.running = True
        
        # FPS计算
        prev_time = time.time()
        
        print("手势识别系统已启动")
        print("按键说明:")
        print("  'q' - 退出")
        print("  '6' - 切换数字6为普通模式")
        print("  'r' - 切换数字6为旋转模式")
        print("  'm' - 切换到模仿模式")
        print("  'g' - 切换到手势识别模式")
        
        last_gesture = -1
        
        while self.running:
            ret, frame = cap.read()
            if not ret:
                continue
                
            # 镜像翻转
            frame = cv2.flip(frame, 1)
            
            # 识别手势
            gesture_id, confidence, landmarks = self.recognizer.recognize_gesture(frame)
            
            # 计算FPS
            curr_time = time.time()
            self.fps = 1 / (curr_time - prev_time)
            prev_time = curr_time
            
            # 显示信息
            info_text = f"FPS: {self.fps:.1f}"
            cv2.putText(frame, info_text, (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            if gesture_id is not None and gesture_id != -1:
                gesture_name = self.recognizer.gesture_names.get(gesture_id, "Unknown")
                conf_text = f"Gesture: {gesture_name} ({confidence:.2f})"
                cv2.putText(frame, conf_text, (10, 60),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                # 发送到Arduino（避免重复发送）
                if gesture_id != last_gesture:
                    if gesture_id == 6:
                        self.arduino.send_gesture(gesture_id, self.six_mode)
                    else:
                        self.arduino.send_gesture(gesture_id)
                    last_gesture = gesture_id
                    self.recognition_count += 1
            
            # 显示模式
            mode_text = f"Mode: {self.mode} | 6-Mode: {self.six_mode}"
            cv2.putText(frame, mode_text, (10, 90),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            
            # 显示识别统计
            stats_text = f"Total: {self.recognition_count}"
            cv2.putText(frame, stats_text, (10, 120),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            
            # 显示框架
            cv2.imshow('Hand Gesture Control', frame)
            
            # 按键处理
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('6'):
                self.six_mode = "normal"
                print("数字6模式: 普通显示")
            elif key == ord('r'):
                self.six_mode = "rotate"
                print("数字6模式: 旋转手腕")
            elif key == ord('m'):
                self.mode = "mimic"
                print("切换到模仿模式")
            elif key == ord('g'):
                self.mode = "recognition"
                print("切换到手势识别模式")
                
        cap.release()
        cv2.destroyAllWindows()
        self.running = False
        
    def train_model(self, training_data_path):
        """训练手势识别模型"""
        print("开始训练模型...")
        # 这里可以添加更复杂的训练逻辑
        # 从文件加载训练数据，训练模型等
        pass
        
    def save_model(self, path="hand_gesture_model.pth"):
        """保存模型"""
        torch.save(self.recognizer.model.state_dict(), path)
        print(f"模型已保存到: {path}")
        
    def close(self):
        """关闭系统"""
        self.running = False
        self.arduino.close()
        print("系统已关闭")

def main():
    """主函数"""
    # 检查Arduino端口
    import glob
    
    # 查找可用的Arduino端口
    ports = glob.glob('/dev/cu.usbmodem*') + glob.glob('/dev/ttyUSB*') + glob.glob('COM*')
    
    if ports:
        print(f"找到端口: {ports}")
        port = ports[0]
    else:
        print("未找到Arduino端口，使用模拟模式")
        port = None
        
    # 创建控制系统
    system = HandControlSystem(port if port else '/dev/cu.usbmodem14201')
    
    try:
        # 启动摄像头识别
        system.start_camera()
    except KeyboardInterrupt:
        print("\n用户中断")
    finally:
        system.close()

if __name__ == "__main__":
    main()
