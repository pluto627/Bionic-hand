#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
MediaPipe手势识别测试脚本
用于测试和调试手势识别功能
"""

import cv2
import numpy as np
import mediapipe as mp
import time

class MediaPipeTester:
    """MediaPipe手势识别测试器"""
    
    def __init__(self):
        # 初始化MediaPipe
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles
        
        # 手部检测器配置
        self.hands = self.mp_hands.Hands(
            model_complexity=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5,
            max_num_hands=2
        )
        
        # 手部关键点索引
        self.FINGER_TIPS = [4, 8, 12, 16, 20]  # 拇指、食指、中指、无名指、小指指尖
        self.FINGER_PIPS = [3, 7, 11, 15, 19]  # 对应手指的第二关节
        
        # 手势名称
        self.gesture_names = {
            0: "0 (握拳)",
            1: "1 (食指)",
            2: "2 (剪刀手)",
            3: "3 (三指)",
            4: "4 (四指)",
            5: "5 (五指张开)"
        }
    
    def count_fingers(self, hand_landmarks, handedness):
        """精确计算手指数量"""
        if not hand_landmarks:
            return 0
            
        # 获取手部关键点坐标
        landmarks = []
        for lm in hand_landmarks.landmark:
            landmarks.append([lm.x, lm.y, lm.z])
        
        # 计算手指数量
        finger_count = 0
        
        # 检查每个手指是否伸出
        for i, tip_idx in enumerate(self.FINGER_TIPS):
            pip_idx = self.FINGER_PIPS[i]
            
            # 获取指尖和第二关节的坐标
            tip = landmarks[tip_idx]
            pip = landmarks[pip_idx]
            
            # 对于拇指，需要特殊处理（水平方向）
            if i == 0:  # 拇指
                if handedness == "Right":
                    # 右手拇指：x坐标比较
                    if tip[0] < pip[0]:  # 拇指伸出
                        finger_count += 1
                else:
                    # 左手拇指：x坐标比较
                    if tip[0] > pip[0]:  # 拇指伸出
                        finger_count += 1
            else:
                # 其他手指：y坐标比较
                if tip[1] < pip[1]:  # 手指伸出
                    finger_count += 1
        
        return finger_count
    
    def detect_and_draw(self, frame):
        """检测手部并在帧上绘制信息"""
        # 转换颜色空间
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # 进行手部检测
        results = self.hands.process(rgb_frame)
        
        # 创建信息显示区域
        info_frame = np.zeros((frame.shape[0], 400, 3), dtype=np.uint8)
        
        if results.multi_hand_landmarks:
            for i, hand_landmarks in enumerate(results.multi_hand_landmarks):
                # 获取手部类型（左手/右手）
                handedness = results.multi_handedness[i].classification[0].label
                
                # 计算手指数量
                finger_count = self.count_fingers(hand_landmarks, handedness)
                
                # 获取手部边界框
                h, w, _ = frame.shape
                x_coords = [int(lm.x * w) for lm in hand_landmarks.landmark]
                y_coords = [int(lm.y * h) for lm in hand_landmarks.landmark]
                
                bbox = {
                    'xmin': min(x_coords),
                    'xmax': max(x_coords),
                    'ymin': min(y_coords),
                    'ymax': max(y_coords)
                }
                
                # 绘制手部关键点和连接线
                self.mp_drawing.draw_landmarks(
                    frame,
                    hand_landmarks,
                    self.mp_hands.HAND_CONNECTIONS,
                    self.mp_drawing_styles.get_default_hand_landmarks_style(),
                    self.mp_drawing_styles.get_default_hand_connections_style()
                )
                
                # 绘制边界框
                cv2.rectangle(frame, (bbox['xmin'], bbox['ymin']), 
                             (bbox['xmax'], bbox['ymax']), (0, 255, 0), 2)
                
                # 绘制手势信息
                gesture_name = self.gesture_names.get(finger_count, "Unknown")
                info_text = f"Gesture: {gesture_name}"
                cv2.putText(frame, info_text, (bbox['xmin'], bbox['ymin'] - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                
                # 绘制手指数和手部类型
                hand_info = f"{handedness}_Hand_Fingers: {finger_count}"
                cv2.putText(frame, hand_info, (bbox['xmin'], bbox['ymin'] - 35),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                # 在信息区域显示详细信息
                y_offset = 50 + i * 150
                cv2.putText(info_frame, f"Hand {i+1}:", (20, y_offset),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
                cv2.putText(info_frame, f"Type: {handedness}", (20, y_offset + 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                cv2.putText(info_frame, f"Fingers: {finger_count}", (20, y_offset + 60),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                cv2.putText(info_frame, f"Gesture: {gesture_name}", (20, y_offset + 90),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                
                # 显示坐标信息
                cv2.putText(info_frame, f"X: {bbox['xmin']}-{bbox['xmax']}", (20, y_offset + 120),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
                cv2.putText(info_frame, f"Y: {bbox['ymin']}-{bbox['ymax']}", (20, y_offset + 140),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
        else:
            # 没有检测到手部
            cv2.putText(info_frame, "No hands detected", (20, 50),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        
        # 添加标题
        cv2.putText(info_frame, "MediaPipe Hand Detection", (20, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
        
        # 添加说明
        cv2.putText(info_frame, "Press 'q' to quit", (20, info_frame.shape[0] - 60),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.putText(info_frame, "Press 's' to save frame", (20, info_frame.shape[0] - 40),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        return info_frame
    
    def run_test(self):
        """运行测试"""
        cap = cv2.VideoCapture(0)
        
        # 设置摄像头分辨率
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        
        print("MediaPipe手势识别测试已启动")
        print("按键说明:")
        print("  'q' - 退出测试")
        print("  's' - 保存当前帧")
        
        frame_count = 0
        start_time = time.time()
        
        while True:
            ret, frame = cap.read()
            if not ret:
                continue
            
            # 镜像翻转
            frame = cv2.flip(frame, 1)
            
            # 检测和绘制手部信息
            info_frame = self.detect_and_draw(frame)
            
            # 计算FPS
            frame_count += 1
            elapsed_time = time.time() - start_time
            fps = frame_count / elapsed_time if elapsed_time > 0 else 0
            
            # 在帧上显示FPS
            cv2.putText(frame, f"FPS: {fps:.1f}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # 合并主帧和信息帧
            combined_frame = np.hstack([frame, info_frame])
            
            # 显示合并后的帧
            cv2.imshow('MediaPipe Hand Detection Test', combined_frame)
            
            # 按键处理
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('s'):
                # 保存当前帧
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                filename = f"mediapipe_test_{timestamp}.jpg"
                cv2.imwrite(filename, combined_frame)
                print(f"已保存测试截图: {filename}")
        
        cap.release()
        cv2.destroyAllWindows()
        self.hands.close()
        print("测试结束")

def main():
    """主函数"""
    tester = MediaPipeTester()
    try:
        tester.run_test()
    except KeyboardInterrupt:
        print("\n用户中断")
    finally:
        tester.hands.close()

if __name__ == "__main__":
    main()
