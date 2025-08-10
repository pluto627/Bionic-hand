#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
机械手控制系统 - GUI交互界面
支持语音控制、手动输入和视频手势识别
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import serial
import serial.tools.list_ports
import speech_recognition as sr
import cv2
import mediapipe as mp
import numpy as np
import threading
import queue
import time
import sys
from PIL import Image, ImageTk

class HandControlGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("机械手控制系统")
        self.root.geometry("900x700")
        
        # 设置样式
        self.setup_styles()
        
        # 串口和控制相关
        self.arduino = None
        self.command_queue = queue.Queue()
        
        # 语音识别相关
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        self.voice_thread = None
        self.voice_running = False
        
        # 视频手势识别相关
        self.cap = None
        self.video_thread = None
        self.video_running = False
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.hands = None
        
        # 数字映射字典
        self.number_map = {
            '零': '0', '一': '1', '二': '2', '三': '3', '四': '4',
            '五': '5', '六': '6', '七': '7', '八': '8', '九': '9', '十': '10',
            'zero': '0', 'one': '1', 'two': '2', 'three': '3', 'four': '4',
            'five': '5', 'six': '6', 'seven': '7', 'eight': '8', 'nine': '9', 'ten': '10'
        }
        
        # 创建界面
        self.create_widgets()
        
        # 启动命令处理线程
        self.processing_thread = threading.Thread(target=self.process_commands, daemon=True)
        self.processing_thread.start()
        
        # 连接Arduino
        self.auto_connect_arduino()
        
    def setup_styles(self):
        """设置界面样式"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # 配置颜色
        self.colors = {
            'bg': '#f0f0f0',
            'primary': '#2196F3',
            'success': '#4CAF50',
            'warning': '#FF9800',
            'danger': '#F44336',
            'text': '#212121',
            'text_light': '#757575'
        }
        
        self.root.configure(bg=self.colors['bg'])
        
        # 配置按钮样式
        style.configure('Primary.TButton', foreground='white', background=self.colors['primary'])
        style.configure('Success.TButton', foreground='white', background=self.colors['success'])
        style.configure('Warning.TButton', foreground='white', background=self.colors['warning'])
        style.configure('Danger.TButton', foreground='white', background=self.colors['danger'])
        
    def create_widgets(self):
        """创建界面组件"""
        # 标题
        title_frame = tk.Frame(self.root, bg=self.colors['primary'], height=60)
        title_frame.pack(fill=tk.X)
        title_frame.pack_propagate(False)
        
        title_label = tk.Label(title_frame, text="🤖 机械手控制系统", 
                               font=("Arial", 20, "bold"),
                               bg=self.colors['primary'], fg="white")
        title_label.pack(expand=True)
        
        # 主容器
        main_container = tk.Frame(self.root, bg=self.colors['bg'])
        main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # 左侧面板 - 控制模式
        left_panel = tk.Frame(main_container, bg=self.colors['bg'])
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        # 串口状态
        self.create_serial_status(left_panel)
        
        # 控制模式选择
        self.create_control_modes(left_panel)
        
        # 右侧面板 - 日志和状态
        right_panel = tk.Frame(main_container, bg=self.colors['bg'])
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))
        
        # 手势预览
        self.create_gesture_preview(right_panel)
        
        # 日志区域
        self.create_log_area(right_panel)
        
    def create_serial_status(self, parent):
        """创建串口状态显示"""
        frame = tk.LabelFrame(parent, text="串口连接", font=("Arial", 12, "bold"),
                             bg=self.colors['bg'], fg=self.colors['text'])
        frame.pack(fill=tk.X, pady=(0, 15))
        
        # 状态标签
        self.serial_status = tk.Label(frame, text="● 未连接", 
                                      font=("Arial", 11),
                                      bg=self.colors['bg'], fg=self.colors['danger'])
        self.serial_status.pack(anchor=tk.W, padx=10, pady=5)
        
        # 串口信息
        self.serial_info = tk.Label(frame, text="", 
                                    font=("Arial", 10),
                                    bg=self.colors['bg'], fg=self.colors['text_light'])
        self.serial_info.pack(anchor=tk.W, padx=10, pady=(0, 5))
        
        # 重连按钮
        self.reconnect_btn = ttk.Button(frame, text="重新连接",
                                        command=self.reconnect_arduino)
        self.reconnect_btn.pack(padx=10, pady=5)
        
    def create_control_modes(self, parent):
        """创建控制模式选择区域"""
        frame = tk.LabelFrame(parent, text="控制模式", font=("Arial", 12, "bold"),
                             bg=self.colors['bg'], fg=self.colors['text'])
        frame.pack(fill=tk.BOTH, expand=True)
        
        # 手动输入控制
        self.create_manual_control(frame)
        
        # 语音控制
        self.create_voice_control(frame)
        
        # 视频手势控制
        self.create_video_control(frame)
        
    def create_manual_control(self, parent):
        """创建手动输入控制"""
        frame = tk.Frame(parent, bg=self.colors['bg'])
        frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(frame, text="📝 手动输入控制", font=("Arial", 11, "bold"),
                bg=self.colors['bg'], fg=self.colors['text']).pack(anchor=tk.W)
        
        # 数字按钮网格
        btn_frame = tk.Frame(frame, bg=self.colors['bg'])
        btn_frame.pack(pady=10)
        
        # 创建数字按钮 0-10
        buttons = [
            ['1', '2', '3'],
            ['4', '5', '6'],
            ['7', '8', '9'],
            ['0', '10', '✋']
        ]
        
        for i, row in enumerate(buttons):
            for j, text in enumerate(row):
                if text == '✋':
                    btn = tk.Button(btn_frame, text=text, width=5, height=2,
                                   font=("Arial", 12),
                                   command=lambda: self.send_command('5'))
                else:
                    btn = tk.Button(btn_frame, text=text, width=5, height=2,
                                   font=("Arial", 12),
                                   command=lambda t=text: self.send_command(t))
                btn.grid(row=i, column=j, padx=5, pady=5)
        
        # 输入框
        input_frame = tk.Frame(frame, bg=self.colors['bg'])
        input_frame.pack(fill=tk.X, pady=10)
        
        self.manual_entry = tk.Entry(input_frame, font=("Arial", 11), width=15)
        self.manual_entry.pack(side=tk.LEFT, padx=(0, 10))
        self.manual_entry.bind('<Return>', lambda e: self.send_manual_command())
        
        send_btn = tk.Button(input_frame, text="发送",
                            command=self.send_manual_command,
                            bg=self.colors['primary'], fg="white")
        send_btn.pack(side=tk.LEFT)
        
    def create_voice_control(self, parent):
        """创建语音控制"""
        frame = tk.Frame(parent, bg=self.colors['bg'])
        frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(frame, text="🎤 语音控制", font=("Arial", 11, "bold"),
                bg=self.colors['bg'], fg=self.colors['text']).pack(anchor=tk.W)
        
        self.voice_status = tk.Label(frame, text="语音识别已停止",
                                     font=("Arial", 10),
                                     bg=self.colors['bg'], fg=self.colors['text_light'])
        self.voice_status.pack(anchor=tk.W, pady=5)
        
        btn_frame = tk.Frame(frame, bg=self.colors['bg'])
        btn_frame.pack(pady=5)
        
        self.voice_btn = tk.Button(btn_frame, text="启动语音识别",
                                  command=self.toggle_voice_control,
                                  bg=self.colors['success'], fg="white",
                                  width=15)
        self.voice_btn.pack(side=tk.LEFT, padx=5)
        
    def create_video_control(self, parent):
        """创建视频手势控制"""
        frame = tk.Frame(parent, bg=self.colors['bg'])
        frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(frame, text="📹 视频手势控制", font=("Arial", 11, "bold"),
                bg=self.colors['bg'], fg=self.colors['text']).pack(anchor=tk.W)
        
        self.video_status = tk.Label(frame, text="摄像头已关闭",
                                     font=("Arial", 10),
                                     bg=self.colors['bg'], fg=self.colors['text_light'])
        self.video_status.pack(anchor=tk.W, pady=5)
        
        btn_frame = tk.Frame(frame, bg=self.colors['bg'])
        btn_frame.pack(pady=5)
        
        self.video_btn = tk.Button(btn_frame, text="启动摄像头",
                                  command=self.toggle_video_control,
                                  bg=self.colors['success'], fg="white",
                                  width=15)
        self.video_btn.pack(side=tk.LEFT, padx=5)
        
    def create_gesture_preview(self, parent):
        """创建手势预览区域"""
        frame = tk.LabelFrame(parent, text="手势预览", font=("Arial", 12, "bold"),
                             bg=self.colors['bg'], fg=self.colors['text'])
        frame.pack(fill=tk.X, pady=(0, 15))
        
        # 视频显示标签
        self.video_label = tk.Label(frame, text="摄像头未启动",
                                    bg="black", fg="white",
                                    width=40, height=15)
        self.video_label.pack(padx=10, pady=10)
        
        # 当前手势显示
        self.current_gesture_label = tk.Label(frame, text="当前手势: 无",
                                             font=("Arial", 12),
                                             bg=self.colors['bg'], fg=self.colors['text'])
        self.current_gesture_label.pack(pady=5)
        
    def create_log_area(self, parent):
        """创建日志区域"""
        frame = tk.LabelFrame(parent, text="系统日志", font=("Arial", 12, "bold"),
                             bg=self.colors['bg'], fg=self.colors['text'])
        frame.pack(fill=tk.BOTH, expand=True)
        
        # 日志文本框
        self.log_text = scrolledtext.ScrolledText(frame, height=10, width=50,
                                                  font=("Courier", 10))
        self.log_text.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        
        # 清空按钮
        clear_btn = tk.Button(frame, text="清空日志",
                             command=self.clear_log,
                             bg=self.colors['warning'], fg="white")
        clear_btn.pack(pady=5)
        
    def log(self, message):
        """添加日志信息"""
        timestamp = time.strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        
    def clear_log(self):
        """清空日志"""
        self.log_text.delete(1.0, tk.END)
        
    def auto_connect_arduino(self):
        """自动连接Arduino"""
        self.log("正在搜索Arduino...")
        ports = serial.tools.list_ports.comports()
        
        for port in ports:
            if 'usbserial' in port.device or 'usbmodem' in port.device or 'Arduino' in port.description:
                try:
                    self.arduino = serial.Serial(port.device, 9600, timeout=1)
                    time.sleep(2)
                    self.serial_status.config(text="● 已连接", fg=self.colors['success'])
                    self.serial_info.config(text=f"端口: {port.device}")
                    self.log(f"成功连接到Arduino: {port.device}")
                    return True
                except:
                    continue
        
        self.log("未找到Arduino设备")
        return False
        
    def reconnect_arduino(self):
        """重新连接Arduino"""
        if self.arduino and self.arduino.is_open:
            self.arduino.close()
        self.auto_connect_arduino()
        
    def send_command(self, command):
        """发送命令到队列"""
        self.command_queue.put(command)
        self.log(f"发送命令: {command}")
        
    def send_manual_command(self):
        """发送手动输入的命令"""
        command = self.manual_entry.get().strip()
        if command:
            self.send_command(command)
            self.manual_entry.delete(0, tk.END)
            
    def process_commands(self):
        """处理命令队列"""
        while True:
            if not self.command_queue.empty():
                command = self.command_queue.get()
                if self.arduino and self.arduino.is_open:
                    try:
                        self.arduino.write(f"{command}\n".encode())
                        self.log(f"已发送到Arduino: {command}")
                    except:
                        self.log(f"发送失败: {command}")
            time.sleep(0.1)
            
    def toggle_voice_control(self):
        """切换语音控制状态"""
        if not self.voice_running:
            self.start_voice_control()
        else:
            self.stop_voice_control()
            
    def start_voice_control(self):
        """启动语音控制"""
        self.voice_running = True
        self.voice_btn.config(text="停止语音识别", bg=self.colors['danger'])
        self.voice_status.config(text="语音识别运行中...")
        self.log("启动语音识别")
        
        # 校准麦克风
        with self.microphone as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=1)
        
        self.voice_thread = threading.Thread(target=self.voice_recognition_loop, daemon=True)
        self.voice_thread.start()
        
    def stop_voice_control(self):
        """停止语音控制"""
        self.voice_running = False
        self.voice_btn.config(text="启动语音识别", bg=self.colors['success'])
        self.voice_status.config(text="语音识别已停止")
        self.log("停止语音识别")
        
    def voice_recognition_loop(self):
        """语音识别循环"""
        while self.voice_running:
            try:
                with self.microphone as source:
                    audio = self.recognizer.listen(source, timeout=1, phrase_time_limit=3)
                    
                try:
                    text = self.recognizer.recognize_google(audio, language="zh-CN")
                    self.log(f"识别到: {text}")
                    
                    # 解析数字
                    for key, value in self.number_map.items():
                        if key in text.lower():
                            self.send_command(value)
                            break
                            
                except sr.UnknownValueError:
                    pass
                except sr.RequestError as e:
                    self.log(f"语音识别错误: {e}")
                    
            except sr.WaitTimeoutError:
                pass
            except Exception as e:
                if self.voice_running:
                    self.log(f"语音识别异常: {e}")
                    
    def toggle_video_control(self):
        """切换视频控制状态"""
        if not self.video_running:
            self.start_video_control()
        else:
            self.stop_video_control()
            
    def start_video_control(self):
        """启动视频手势控制"""
        self.video_running = True
        self.video_btn.config(text="停止摄像头", bg=self.colors['danger'])
        self.video_status.config(text="摄像头运行中...")
        self.log("启动摄像头手势识别")
        
        # 初始化MediaPipe
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        
        # 打开摄像头
        self.cap = cv2.VideoCapture(0)
        
        self.video_thread = threading.Thread(target=self.video_recognition_loop, daemon=True)
        self.video_thread.start()
        
    def stop_video_control(self):
        """停止视频手势控制"""
        self.video_running = False
        self.video_btn.config(text="启动摄像头", bg=self.colors['success'])
        self.video_status.config(text="摄像头已关闭")
        self.log("停止摄像头手势识别")
        
        if self.cap:
            self.cap.release()
            self.cap = None
            
        if self.hands:
            self.hands.close()
            self.hands = None
            
        # 清空视频显示
        self.video_label.config(image='', text="摄像头未启动")
        self.current_gesture_label.config(text="当前手势: 无")
        
    def video_recognition_loop(self):
        """视频手势识别循环"""
        last_gesture = None
        gesture_stable_count = 0
        required_stable_frames = 10
        
        while self.video_running and self.cap and self.cap.isOpened():
            ret, frame = self.cap.read()
            if not ret:
                continue
                
            # 翻转图像（镜像）
            frame = cv2.flip(frame, 1)
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # 手势识别
            results = self.hands.process(frame_rgb)
            
            if results.multi_hand_landmarks:
                hand_landmarks = results.multi_hand_landmarks[0]
                
                # 绘制手部关键点
                self.mp_drawing.draw_landmarks(
                    frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS)
                
                # 识别手势
                gesture = self.recognize_gesture(hand_landmarks)
                
                # 手势稳定性检测
                if gesture == last_gesture:
                    gesture_stable_count += 1
                    if gesture_stable_count == required_stable_frames:
                        if gesture is not None:
                            self.send_command(str(gesture))
                            self.current_gesture_label.config(text=f"当前手势: {gesture}")
                else:
                    gesture_stable_count = 0
                    last_gesture = gesture
            else:
                self.current_gesture_label.config(text="当前手势: 无")
                last_gesture = None
                gesture_stable_count = 0
            
            # 显示图像
            self.update_video_display(frame)
            
    def recognize_gesture(self, landmarks):
        """识别手势（基于手指状态）"""
        # 获取手指状态
        fingers_up = self.get_fingers_state(landmarks)
        
        # 根据手指状态判断数字
        if fingers_up == [0, 0, 0, 0, 0]:
            return 0  # 握拳
        elif fingers_up == [0, 1, 0, 0, 0]:
            return 1  # 食指
        elif fingers_up == [0, 1, 1, 0, 0]:
            return 2  # 食指+中指
        elif fingers_up == [0, 1, 1, 1, 0]:
            return 3  # 食指+中指+无名指
        elif fingers_up == [0, 1, 1, 1, 1]:
            return 4  # 四指
        elif fingers_up == [1, 1, 1, 1, 1]:
            return 5  # 五指全开
        elif fingers_up == [1, 0, 0, 0, 1]:
            return 6  # 大拇指+小拇指
        elif fingers_up == [1, 1, 0, 0, 0]:
            return 8  # 大拇指+食指
        else:
            return None
            
    def get_fingers_state(self, landmarks):
        """获取手指状态（0=弯曲，1=伸直）"""
        fingers = []
        tip_ids = [4, 8, 12, 16, 20]
        
        # 大拇指（特殊处理，因为是横向的）
        if landmarks.landmark[tip_ids[0]].x > landmarks.landmark[tip_ids[0] - 1].x:
            fingers.append(1)
        else:
            fingers.append(0)
            
        # 其他四指
        for i in range(1, 5):
            if landmarks.landmark[tip_ids[i]].y < landmarks.landmark[tip_ids[i] - 2].y:
                fingers.append(1)
            else:
                fingers.append(0)
                
        return fingers
        
    def update_video_display(self, frame):
        """更新视频显示"""
        # 调整尺寸
        frame = cv2.resize(frame, (320, 240))
        
        # 转换为PIL图像
        image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = Image.fromarray(image)
        photo = ImageTk.PhotoImage(image=image)
        
        # 更新标签
        self.video_label.config(image=photo, text="")
        self.video_label.image = photo
        
    def on_closing(self):
        """关闭窗口时的处理"""
        self.voice_running = False
        self.video_running = False
        
        if self.cap:
            self.cap.release()
        
        if self.arduino and self.arduino.is_open:
            self.arduino.close()
            
        self.root.destroy()

def main():
    root = tk.Tk()
    app = HandControlGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()