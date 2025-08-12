#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
机械手主控制系统 - 基于MediaPipe的精确手势识别 + 语音控制
基于CSDN文章：https://blog.csdn.net/qq_42589613/article/details/131652619
"""

import cv2
import numpy as np
import serial
import time
import threading
import queue
import speech_recognition as sr
import os
import mediapipe as mp
from collections import Counter

class MediaPipeHandRecognizer:
    """基于MediaPipe的精确手势识别器"""
    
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
            max_num_hands=2  # 最多检测2只手
        )
        
        # 手势映射
        self.gesture_names = {
            0: "0",      # 握拳
            1: "1",      # 食指
            2: "2",      # 剪刀手
            3: "3",      # 三指
            4: "4",      # 四指
            5: "5",      # 五指张开
            6: "6",      # 电话手势
            7: "7",      # 三指捏合
            8: "8",      # 手枪手势
            9: "9",      # 钩状食指
            10: "10"     # 握拳（中国10）
        }
        
        # 手势历史记录（用于平滑）
        self.gesture_history = []
        self.history_size = 5
        
        # 手部关键点索引
        self.FINGER_TIPS = [4, 8, 12, 16, 20]  # 拇指、食指、中指、无名指、小指指尖
        self.FINGER_PIPS = [3, 7, 11, 15, 19]  # 对应手指的第二关节
        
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
    
    def map_finger_count_to_gesture(self, finger_count, handedness):
        """将手指数量映射到手势"""
        if finger_count == 0:
            return 0  # 握拳
        elif finger_count == 1:
            return 1  # 食指
        elif finger_count == 2:
            return 2  # 剪刀手
        elif finger_count == 3:
            return 3  # 三指
        elif finger_count == 4:
            return 4  # 四指
        elif finger_count == 5:
            return 5  # 五指张开
        else:
            return -1  # 未识别
    
    def detect_hands(self, frame):
        """检测手部并识别手势"""
        # 转换颜色空间
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # 进行手部检测
        results = self.hands.process(rgb_frame)
        
        detected_hands = []
        
        if results.multi_hand_landmarks:
            for i, hand_landmarks in enumerate(results.multi_hand_landmarks):
                # 获取手部类型（左手/右手）
                handedness = results.multi_handedness[i].classification[0].label
                
                # 计算手指数量
                finger_count = self.count_fingers(hand_landmarks, handedness)
                
                # 映射到手势
                gesture_id = self.map_finger_count_to_gesture(finger_count, handedness)
                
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
                
                # 手势平滑处理
                if gesture_id != -1:
                    self.gesture_history.append(gesture_id)
                    if len(self.gesture_history) > self.history_size:
                        self.gesture_history.pop(0)
                    
                    # 投票决定最终手势
                    if len(self.gesture_history) >= 3:
                        most_common = Counter(self.gesture_history).most_common(1)[0]
                        if most_common[1] >= 3:  # 至少3次相同
                            gesture_id = most_common[0]
                
                detected_hands.append({
                    'landmarks': hand_landmarks,
                    'handedness': handedness,
                    'finger_count': finger_count,
                    'gesture_id': gesture_id,
                    'bbox': bbox
                })
        
        return detected_hands
    
    def draw_hand_info(self, frame, detected_hands):
        """在帧上绘制手部信息"""
        for hand in detected_hands:
            landmarks = hand['landmarks']
            handedness = hand['handedness']
            finger_count = hand['finger_count']
            gesture_id = hand['gesture_id']
            bbox = hand['bbox']
            
            # 绘制手部关键点和连接线
            self.mp_drawing.draw_landmarks(
                frame,
                landmarks,
                self.mp_hands.HAND_CONNECTIONS,
                self.mp_drawing_styles.get_default_hand_landmarks_style(),
                self.mp_drawing_styles.get_default_hand_connections_style()
            )
            
            # 绘制边界框
            cv2.rectangle(frame, (bbox['xmin'], bbox['ymin']), 
                         (bbox['xmax'], bbox['ymax']), (0, 255, 0), 2)
            
            # 绘制手势信息
            gesture_name = self.gesture_names.get(gesture_id, "Unknown")
            info_text = f"Gesture: {gesture_name}"
            cv2.putText(frame, info_text, (bbox['xmin'], bbox['ymin'] - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            
            # 绘制手指数和手部类型
            hand_info = f"{handedness}_Hand_Fingers: {finger_count}"
            cv2.putText(frame, hand_info, (bbox['xmin'], bbox['ymin'] - 35),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    
    def close(self):
        """关闭MediaPipe"""
        if self.hands:
            self.hands.close()

class VoiceController:
    """语音控制器"""
    
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        self.running = False
        
        # 数字映射字典（支持中文和英文）
        self.number_map = {
            # 中文数字
            '零': '0', '〇': '0',
            '一': '1', '壹': '1',
            '二': '2', '贰': '2', '两': '2',
            '三': '3', '叁': '3',
            '四': '4', '肆': '4',
            '五': '5', '伍': '5',
            '六': '6', '陆': '6',
            '七': '7', '柒': '7',
            '八': '8', '捌': '8',
            '九': '9', '玖': '9',
            # 英文数字
            'zero': '0',
            'one': '1',
            'two': '2',
            'three': '3',
            'four': '4',
            'five': '5',
            'six': '6',
            'seven': '7',
            'eight': '8',
            'nine': '9',
            # 阿拉伯数字
            '0': '0', '1': '1', '2': '2', '3': '3', '4': '4',
            '5': '5', '6': '6', '7': '7', '8': '8', '9': '9'
        }
    
    def calibrate_microphone(self):
        """校准麦克风噪音水平"""
        print("正在校准麦克风...")
        with self.microphone as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=2)
        print("麦克风校准完成！")
    
    def parse_number(self, text):
        """从识别的文本中提取数字"""
        text = text.lower().strip()
        
        # 直接查找映射
        if text in self.number_map:
            return self.number_map[text]
        
        # 尝试在文本中查找数字
        for key, value in self.number_map.items():
            if key in text:
                return value
        
        return None
    
    def start_listening(self, command_callback):
        """开始监听语音输入"""
        self.running = True
        print("开始语音识别...")
        print("说出数字 0-9 来控制机械手")
        print("按 Ctrl+C 退出语音识别\n")
        
        while self.running:
            try:
                with self.microphone as source:
                    print("正在听...")
                    
                    # 设置超时和短语时间限制
                    audio = self.recognizer.listen(
                        source,
                        timeout=1,
                        phrase_time_limit=3
                    )
                    
                    print("识别中...")
                    
                    try:
                        # 尝试使用Google语音识别（支持中文）
                        text = self.recognizer.recognize_google(
                            audio,
                            language="zh-CN"  # 中文识别
                        )
                        print(f"识别结果：{text}")
                        
                        # 解析数字
                        digit = self.parse_number(text)
                        if digit:
                            print(f"识别到数字：{digit}")
                            command_callback(digit)
                        else:
                            print("未识别到有效数字，请说 0-9 之间的数字")
                    
                    except sr.UnknownValueError:
                        print("无法识别语音，请再说一次")
                    except sr.RequestError as e:
                        print(f"语音识别服务错误：{e}")
                        print("提示：请检查网络连接")
                        
            except sr.WaitTimeoutError:
                pass  # 超时正常，继续监听
            except KeyboardInterrupt:
                print("\n语音识别已停止")
                break
            except Exception as e:
                print(f"语音识别错误：{e}")
                time.sleep(1)
    
    def stop_listening(self):
        """停止语音识别"""
        self.running = False

class ArduinoController:
    """Arduino串口控制器"""
    
    def __init__(self, port='/dev/cu.usbserial-210', baudrate=9600):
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

class MainControlSystem:
    """主控制系统"""
    
    def __init__(self, arduino_port='/dev/cu.usbserial-210'):
        self.arduino = ArduinoController(arduino_port)
        self.hand_recognizer = MediaPipeHandRecognizer()
        self.voice_controller = VoiceController()
        self.running = False
        
        # 控制模式
        self.gesture_mode = False
        self.voice_mode = False
        
        # 性能统计
        self.fps = 0
        self.recognition_count = 0
        self.last_time = time.time()
        
    def start_gesture_control(self):
        """启动手势控制"""
        self.gesture_mode = True
        cap = cv2.VideoCapture(0)
        
        # 设置摄像头分辨率
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        
        print("手势识别系统已启动")
        print("按键说明:")
        print("  'q' - 退出手势控制")
        print("  'v' - 切换到语音控制")
        print("  's' - 保存当前帧")
        
        last_gesture = -1
        
        while self.gesture_mode and self.running:
            ret, frame = cap.read()
            if not ret:
                continue
                
            # 镜像翻转
            frame = cv2.flip(frame, 1)
            
            # 识别手部
            detected_hands = self.hand_recognizer.detect_hands(frame)
            
            # 计算FPS
            curr_time = time.time()
            self.fps = 1 / (curr_time - self.last_time + 0.001)
            self.last_time = curr_time
            
            # 显示FPS
            cv2.putText(frame, f"FPS: {self.fps:.1f}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # 处理检测到的手部
            if detected_hands:
                # 绘制手部信息
                self.hand_recognizer.draw_hand_info(frame, detected_hands)
                
                # 处理每只手的手势
                for hand in detected_hands:
                    gesture_id = hand['gesture_id']
                    handedness = hand['handedness']
                    finger_count = hand['finger_count']
                    bbox = hand['bbox']
                    
                    if gesture_id != -1:
                        # 发送到Arduino（避免重复发送）
                        if gesture_id != last_gesture:
                            self.arduino.send_gesture(gesture_id)
                            last_gesture = gesture_id
                            self.recognition_count += 1
                            
                            print(f"检测到{handedness}手手势: {self.hand_recognizer.gesture_names.get(gesture_id, 'Unknown')} "
                                  f"(手指数: {finger_count})")
            
            # 显示模式信息
            cv2.putText(frame, "Gesture Control Mode", (10, 90),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            
            # 显示识别统计
            stats_text = f"Total: {self.recognition_count}"
            cv2.putText(frame, stats_text, (10, 120),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            
            # 显示框架
            cv2.imshow('Hand Gesture Control - MediaPipe', frame)
            
            # 按键处理
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('v'):
                self.gesture_mode = False
                self.start_voice_control()
            elif key == ord('s'):
                # 保存当前帧
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                filename = f"gesture_capture_{timestamp}.jpg"
                cv2.imwrite(filename, frame)
                print(f"已保存截图: {filename}")
                
        cap.release()
        cv2.destroyAllWindows()
        self.gesture_mode = False
    
    def start_voice_control(self):
        """启动语音控制"""
        self.voice_mode = True
        print("语音控制模式已启动")
        
        # 校准麦克风
        self.voice_controller.calibrate_microphone()
        
        # 开始监听
        self.voice_controller.start_listening(self.arduino.send_gesture)
        
        self.voice_mode = False
    
    def start(self):
        """启动主控制系统"""
        self.running = True
        
        print("=" * 60)
        print("🤖 机械手主控制系统 - MediaPipe增强版")
        print("=" * 60)
        print("基于CSDN文章：https://blog.csdn.net/qq_42589613/article/details/131652619")
        print("功能特点：")
        print("- 基于MediaPipe的精确手部检测")
        print("- 支持左右手识别")
        print("- 21个手部关键点精确定位")
        print("- 实时手势识别和手指计数")
        print("- 与Arduino机械手完美集成")
        print("=" * 60)
        print("请选择控制模式：")
        print("1. 手势控制 (MediaPipe)")
        print("2. 语音控制")
        print("3. 退出")
        print("=" * 60)
        
        while self.running:
            try:
                choice = input("请选择模式 (1-3): ").strip()
                
                if choice == '1':
                    self.start_gesture_control()
                elif choice == '2':
                    self.start_voice_control()
                elif choice == '3':
                    break
                else:
                    print("无效选择，请输入 1-3")
                    
            except KeyboardInterrupt:
                print("\n用户中断")
                break
            except Exception as e:
                print(f"错误：{e}")
        
        self.close()
    
    def close(self):
        """关闭系统"""
        self.running = False
        self.gesture_mode = False
        self.voice_mode = False
        self.voice_controller.stop_listening()
        self.hand_recognizer.close()
        self.arduino.close()
        print("系统已关闭")

def main():
    """主函数"""
    # 检查Arduino端口
    import glob
    
    # 查找可用的Arduino端口
    ports = glob.glob('/dev/cu.usbmodem*') + glob.glob('/dev/cu.usbserial*') + glob.glob('/dev/ttyUSB*') + glob.glob('COM*')
    
    if ports:
        print(f"找到端口: {ports}")
        port = ports[0]
    else:
        print("未找到Arduino端口，使用默认端口")
        port = '/dev/cu.usbserial-210'
        
    # 创建控制系统
    system = MainControlSystem(port)
    
    try:
        # 启动系统
        system.start()
    except KeyboardInterrupt:
        print("\n用户中断")
    finally:
        system.close()

if __name__ == "__main__":
    main()
