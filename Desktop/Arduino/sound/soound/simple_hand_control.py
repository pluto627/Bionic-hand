#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
简化手势识别系统 - 基于OpenCV的手势控制
用于测试基本功能，不依赖MediaPipe
"""

import cv2
import numpy as np
import time
import threading
import queue
import serial
import glob

class SimpleHandRecognizer:
    """基于OpenCV的简化手势识别器"""
    
    def __init__(self):
        # 手势映射
        self.gesture_names = {
            0: "0 (握拳)",
            1: "1 (食指)",
            2: "2 (剪刀手)",
            3: "3 (三指)",
            4: "4 (四指)",
            5: "5 (五指张开)"
        }
        
        # 手势历史记录（用于平滑）
        self.gesture_history = []
        self.history_size = 5
        
        # 肤色范围（HSV）
        self.lower_skin = np.array([0, 20, 70], dtype=np.uint8)
        self.upper_skin = np.array([20, 255, 255], dtype=np.uint8)
        
    def detect_hand_gesture(self, frame):
        """检测手势"""
        # 转换到HSV色彩空间
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # 创建肤色掩码
        mask = cv2.inRange(hsv, self.lower_skin, self.upper_skin)
        
        # 应用形态学操作
        kernel = np.ones((3, 3), np.uint8)
        mask = cv2.dilate(mask, kernel, iterations=4)
        mask = cv2.erode(mask, kernel, iterations=2)
        
        # 查找轮廓
        contours, _ = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        
        if contours:
            # 找到最大轮廓（假设是手）
            max_contour = max(contours, key=cv2.contourArea)
            
            if cv2.contourArea(max_contour) > 5000:
                # 计算凸包
                hull = cv2.convexHull(max_contour)
                
                # 计算凸包缺陷
                hull_indices = cv2.convexHull(max_contour, returnPoints=False)
                if len(hull_indices) > 3:
                    defects = cv2.convexityDefects(max_contour, hull_indices)
                    
                    if defects is not None:
                        # 计算手指数量（基于凸包缺陷）
                        finger_count = 0
                        for i in range(defects.shape[0]):
                            s, e, f, d = defects[i, 0]
                            if d > 10000:  # 深度阈值
                                finger_count += 1
                        
                        # 绘制轮廓和凸包
                        cv2.drawContours(frame, [max_contour], -1, (0, 255, 0), 2)
                        cv2.drawContours(frame, [hull], -1, (255, 0, 0), 2)
                        
                        # 获取边界框
                        x, y, w, h = cv2.boundingRect(max_contour)
                        bbox = {
                            'xmin': x,
                            'xmax': x + w,
                            'ymin': y,
                            'ymax': y + h
                        }
                        
                        # 手势平滑
                        if finger_count <= 5:
                            self.gesture_history.append(finger_count)
                            if len(self.gesture_history) > self.history_size:
                                self.gesture_history.pop(0)
                            
                            # 投票决定最终手势
                            if len(self.gesture_history) >= 3:
                                from collections import Counter
                                most_common = Counter(self.gesture_history).most_common(1)[0]
                                if most_common[1] >= 3:  # 至少3次相同
                                    return most_common[0], max_contour, mask, bbox
                        
                        return finger_count, max_contour, mask, bbox
        
        return None, None, None, None
    
    def draw_hand_info(self, frame, gesture_id, bbox):
        """在帧上绘制手部信息"""
        if bbox and gesture_id is not None:
            # 绘制边界框
            cv2.rectangle(frame, (bbox['xmin'], bbox['ymin']), 
                         (bbox['xmax'], bbox['ymax']), (0, 255, 0), 2)
            
            # 绘制手势信息
            gesture_name = self.gesture_names.get(gesture_id, "Unknown")
            info_text = f"Gesture: {gesture_name}"
            cv2.putText(frame, info_text, (bbox['xmin'], bbox['ymin'] - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            
            # 绘制手指数
            hand_info = f"Fingers: {gesture_id}"
            cv2.putText(frame, hand_info, (bbox['xmin'], bbox['ymin'] - 35),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

class ArduinoController:
    """Arduino串口控制器"""
    
    def __init__(self, port=None, baudrate=9600):
        if port is None:
            # 查找可用的Arduino端口
            ports = glob.glob('/dev/cu.usbmodem*') + glob.glob('/dev/cu.usbserial*') + glob.glob('/dev/ttyUSB*') + glob.glob('COM*')
            if ports:
                port = ports[0]
            else:
                port = '/dev/cu.usbserial-210'
        
        try:
            self.serial = serial.Serial(port, baudrate, timeout=1)
            time.sleep(2)  # 等待Arduino初始化
            print(f"✅ 已连接到Arduino: {port}")
        except Exception as e:
            print(f"❌ 无法连接到Arduino: {e}")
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
                        print(f"📤 发送命令: {command}")
                time.sleep(0.1)
            except Exception as e:
                print(f"❌ 发送命令错误: {e}")
                
    def send_gesture(self, gesture_id):
        """发送手势命令"""
        command = str(gesture_id)
        self.command_queue.put(command)
        
    def close(self):
        """关闭连接"""
        self.running = False
        if self.send_thread:
            self.send_thread.join()
        if self.serial:
            self.serial.close()

class SimpleHandControlSystem:
    """简化手势控制系统"""
    
    def __init__(self):
        self.arduino = ArduinoController()
        self.hand_recognizer = SimpleHandRecognizer()
        self.running = False
        
        # 性能统计
        self.fps = 0
        self.recognition_count = 0
        self.last_time = time.time()
        
    def start_gesture_control(self):
        """启动手势控制"""
        self.running = True
        cap = cv2.VideoCapture(0)
        
        # 设置摄像头分辨率
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        
        print("🚀 简化手势识别系统已启动")
        print("📋 按键说明:")
        print("  'q' - 退出手势控制")
        print("  's' - 保存当前帧")
        print("  'r' - 重新校准肤色")
        
        last_gesture = -1
        
        while self.running:
            ret, frame = cap.read()
            if not ret:
                continue
                
            # 镜像翻转
            frame = cv2.flip(frame, 1)
            
            # 识别手势
            gesture_id, contour, mask, bbox = self.hand_recognizer.detect_hand_gesture(frame)
            
            # 计算FPS
            curr_time = time.time()
            self.fps = 1 / (curr_time - self.last_time + 0.001)
            self.last_time = curr_time
            
            # 显示FPS
            cv2.putText(frame, f"FPS: {self.fps:.1f}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # 处理检测到的手势
            if gesture_id is not None and gesture_id <= 5:
                # 绘制手部信息
                self.hand_recognizer.draw_hand_info(frame, gesture_id, bbox)
                
                # 发送到Arduino（避免重复发送）
                if gesture_id != last_gesture:
                    self.arduino.send_gesture(gesture_id)
                    last_gesture = gesture_id
                    self.recognition_count += 1
                    
                    print(f"🎯 检测到手势: {self.hand_recognizer.gesture_names.get(gesture_id, 'Unknown')} "
                          f"(手指数: {gesture_id})")
            
            # 显示模式信息
            cv2.putText(frame, "Simple Hand Control Mode", (10, 90),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            
            # 显示识别统计
            stats_text = f"Total: {self.recognition_count}"
            cv2.putText(frame, stats_text, (10, 120),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            
            # 显示说明
            cv2.putText(frame, "Press 'r' to recalibrate skin color", (10, 150),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
            # 显示框架
            cv2.imshow('Simple Hand Gesture Control', frame)
            
            # 按键处理
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('s'):
                # 保存当前帧
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                filename = f"simple_gesture_{timestamp}.jpg"
                cv2.imwrite(filename, frame)
                print(f"💾 已保存截图: {filename}")
            elif key == ord('r'):
                # 重新校准肤色
                print("🔄 重新校准肤色...")
                self._calibrate_skin_color(frame)
                
        cap.release()
        cv2.destroyAllWindows()
        self.running = False
    
    def _calibrate_skin_color(self, frame):
        """校准肤色范围"""
        print("📱 请将手掌放在摄像头前，按任意键继续...")
        cv2.imshow('Skin Calibration', frame)
        cv2.waitKey(0)
        
        # 获取手掌区域的HSV值
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        roi = cv2.selectROI('Select Hand Region', frame)
        if roi[2] > 0 and roi[3] > 0:
            x, y, w, h = roi
            hand_roi = hsv[y:y+h, x:x+w]
            
            # 计算肤色范围
            h_values = hand_roi[:, :, 0]
            s_values = hand_roi[:, :, 1]
            v_values = hand_roi[:, :, 2]
            
            h_min, h_max = np.min(h_values), np.max(h_values)
            s_min, s_max = np.min(s_values), np.max(s_values)
            v_min, v_max = np.min(v_values), np.max(v_values)
            
            # 更新肤色范围
            self.lower_skin = np.array([max(0, h_min-10), max(20, s_min-30), max(70, v_min-30)])
            self.upper_skin = np.array([min(20, h_max+10), min(255, s_max+30), min(255, v_max+30)])
            
            print(f"✅ 肤色范围已更新: {self.lower_skin} - {self.upper_skin}")
        
        cv2.destroyAllWindows()
    
    def close(self):
        """关闭系统"""
        self.running = False
        self.arduino.close()
        print("🔒 系统已关闭")

def main():
    """主函数"""
    print("=" * 60)
    print("🤖 简化手势识别系统")
    print("=" * 60)
    print("基于OpenCV的手势识别，无需MediaPipe")
    print("功能特点：")
    print("- 基于肤色的手部检测")
    print("- 手指数量识别")
    print("- 与Arduino机械手集成")
    print("=" * 60)
    
    # 创建控制系统
    system = SimpleHandControlSystem()
    
    try:
        # 启动系统
        system.start_gesture_control()
    except KeyboardInterrupt:
        print("\n⏹️ 用户中断")
    finally:
        system.close()

if __name__ == "__main__":
    main()
