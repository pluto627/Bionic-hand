#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
高级机械手控制系统
支持新增的波浪、鼓掌、OK手势和组合模式
"""

import serial
import time
import threading
import tkinter as tk
from tkinter import ttk, messagebox
import cv2
import numpy as np
from collections import deque

class AdvancedHandControl:
    def __init__(self, port='/dev/tty.usbmodem*', baudrate=9600):
        self.port = port
        self.baudrate = baudrate
        self.serial_conn = None
        self.is_connected = False
        self.camera = None
        self.is_camera_on = False
        self.mimic_mode = False
        self.gesture_mode = False
        self.combination_mode = False
        self.gesture_sequence = ""
        
        # 手势识别参数
        self.gesture_history = deque(maxlen=10)
        self.last_gesture = None
        self.gesture_stable_frames = 0
        self.required_stable_frames = 15
        
        # 创建GUI
        self.create_gui()
        
    def create_gui(self):
        """创建图形用户界面"""
        self.root = tk.Tk()
        self.root.title("高级机械手控制系统 v2.0")
        self.root.geometry("800x600")
        
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 连接状态
        status_frame = ttk.LabelFrame(main_frame, text="连接状态", padding="5")
        status_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        self.status_label = ttk.Label(status_frame, text="未连接", foreground="red")
        self.status_label.grid(row=0, column=0, sticky=tk.W)
        
        ttk.Button(status_frame, text="连接Arduino", command=self.connect_arduino).grid(row=0, column=1, padx=5)
        ttk.Button(status_frame, text="断开连接", command=self.disconnect_arduino).grid(row=0, column=2, padx=5)
        
        # 基本手势控制
        gesture_frame = ttk.LabelFrame(main_frame, text="基本手势控制", padding="5")
        gesture_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        
        # 数字手势按钮
        gesture_buttons = [
            ("0 - 握拳", "0"), ("1 - 食指", "1"), ("2 - 剪刀手", "2"), ("3 - 三指", "3"), ("4 - 四指", "4"),
            ("5 - 五指", "5"), ("6 - 电话", "6"), ("7 - 捏合", "7"), ("8 - 手枪", "8"), ("9 - 钩子", "9"),
            ("10 - 中国10", "10")
        ]
        
        for i, (text, command) in enumerate(gesture_buttons):
            row = i // 3
            col = i % 3
            ttk.Button(gesture_frame, text=text, 
                      command=lambda cmd=command: self.send_command(cmd)).grid(row=row, column=col, padx=2, pady=2, sticky=(tk.W, tk.E))
        
        # 高级手势控制
        advanced_frame = ttk.LabelFrame(main_frame, text="高级手势控制", padding="5")
        advanced_frame.grid(row=1, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        
        advanced_buttons = [
            ("🌊 波浪手势", "WAVE"),
            ("👏 鼓掌手势", "CLAP"),
            ("👌 OK手势", "OK"),
            ("📊 系统状态", "STATUS"),
            ("🔄 重置手势", "reset")
        ]
        
        for i, (text, command) in enumerate(advanced_buttons):
            ttk.Button(advanced_frame, text=text, 
                      command=lambda cmd=command: self.send_command(cmd)).grid(row=i, column=0, padx=2, pady=2, sticky=(tk.W, tk.E))
        
        # 组合模式
        combo_frame = ttk.LabelFrame(main_frame, text="组合模式", padding="5")
        combo_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Button(combo_frame, text="启用组合模式", command=self.enable_combo_mode).grid(row=0, column=0, padx=5)
        ttk.Button(combo_frame, text="禁用组合模式", command=self.disable_combo_mode).grid(row=0, column=1, padx=5)
        ttk.Button(combo_frame, text="执行序列", command=self.execute_sequence).grid(row=0, column=2, padx=5)
        
        self.combo_label = ttk.Label(combo_frame, text="组合模式: 关闭")
        self.combo_label.grid(row=1, column=0, columnspan=3, pady=5)
        
        self.sequence_label = ttk.Label(combo_frame, text="当前序列: ")
        self.sequence_label.grid(row=2, column=0, columnspan=3, pady=5)
        
        # 序列输入
        self.sequence_entry = ttk.Entry(combo_frame, width=20)
        self.sequence_entry.grid(row=3, column=0, columnspan=2, padx=5, pady=5)
        ttk.Button(combo_frame, text="添加", command=self.add_to_sequence).grid(row=3, column=2, padx=5)
        
        # 摄像头控制
        camera_frame = ttk.LabelFrame(main_frame, text="摄像头控制", padding="5")
        camera_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Button(camera_frame, text="启动摄像头", command=self.start_camera).grid(row=0, column=0, padx=5)
        ttk.Button(camera_frame, text="停止摄像头", command=self.stop_camera).grid(row=0, column=1, padx=5)
        ttk.Button(camera_frame, text="启用手势识别", command=self.toggle_gesture_mode).grid(row=0, column=2, padx=5)
        ttk.Button(camera_frame, text="启用实时模仿", command=self.toggle_mimic_mode).grid(row=0, column=3, padx=5)
        
        self.camera_label = ttk.Label(camera_frame, text="摄像头: 关闭")
        self.camera_label.grid(row=1, column=0, columnspan=4, pady=5)
        
        # 日志显示
        log_frame = ttk.LabelFrame(main_frame, text="系统日志", padding="5")
        log_frame.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        
        self.log_text = tk.Text(log_frame, height=8, width=80)
        scrollbar = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # 配置网格权重
        main_frame.columnconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(4, weight=1)
        
        self.log("高级机械手控制系统已启动")
        
    def log(self, message):
        """添加日志消息"""
        timestamp = time.strftime("%H:%M:%S")
        log_message = f"[{timestamp}] {message}\n"
        self.log_text.insert(tk.END, log_message)
        self.log_text.see(tk.END)
        print(log_message.strip())
        
    def connect_arduino(self):
        """连接Arduino"""
        try:
            import glob
            ports = glob.glob(self.port)
            if not ports:
                messagebox.showerror("错误", "未找到Arduino设备")
                return
                
            self.serial_conn = serial.Serial(ports[0], self.baudrate, timeout=1)
            time.sleep(2)  # 等待Arduino重启
            self.is_connected = True
            self.status_label.config(text="已连接", foreground="green")
            self.log(f"已连接到Arduino: {ports[0]}")
            
            # 启动串口监听线程
            self.serial_thread = threading.Thread(target=self.serial_listener, daemon=True)
            self.serial_thread.start()
            
        except Exception as e:
            messagebox.showerror("连接错误", str(e))
            self.log(f"连接失败: {e}")
            
    def disconnect_arduino(self):
        """断开Arduino连接"""
        if self.serial_conn:
            self.serial_conn.close()
            self.serial_conn = None
        self.is_connected = False
        self.status_label.config(text="未连接", foreground="red")
        self.log("已断开Arduino连接")
        
    def serial_listener(self):
        """串口监听线程"""
        while self.is_connected and self.serial_conn:
            try:
                if self.serial_conn.in_waiting:
                    line = self.serial_conn.readline().decode('utf-8').strip()
                    if line:
                        self.log(f"Arduino: {line}")
            except Exception as e:
                self.log(f"串口读取错误: {e}")
                break
                
    def send_command(self, command):
        """发送命令到Arduino"""
        if not self.is_connected:
            messagebox.showwarning("警告", "请先连接Arduino")
            return
            
        try:
            if command == "reset":
                # 重置为张开状态
                self.serial_conn.write("5\n".encode())
            else:
                self.serial_conn.write(f"{command}\n".encode())
            self.log(f"发送命令: {command}")
        except Exception as e:
            self.log(f"发送命令失败: {e}")
            
    def enable_combo_mode(self):
        """启用组合模式"""
        self.combination_mode = True
        self.gesture_sequence = ""
        self.combo_label.config(text="组合模式: 开启")
        self.sequence_label.config(text="当前序列: ")
        self.send_command("COMBO")
        self.log("已启用组合模式")
        
    def disable_combo_mode(self):
        """禁用组合模式"""
        self.combination_mode = False
        self.gesture_sequence = ""
        self.combo_label.config(text="组合模式: 关闭")
        self.sequence_label.config(text="当前序列: ")
        self.send_command("COMBO_OFF")
        self.log("已禁用组合模式")
        
    def add_to_sequence(self):
        """添加手势到序列"""
        if not self.combination_mode:
            messagebox.showwarning("警告", "请先启用组合模式")
            return
            
        sequence = self.sequence_entry.get().strip()
        if sequence:
            self.gesture_sequence += sequence
            self.sequence_label.config(text=f"当前序列: {self.gesture_sequence}")
            self.sequence_entry.delete(0, tk.END)
            self.log(f"添加序列: {sequence}")
            
    def execute_sequence(self):
        """执行手势序列"""
        if not self.combination_mode:
            messagebox.showwarning("警告", "请先启用组合模式")
            return
            
        if not self.gesture_sequence:
            messagebox.showwarning("警告", "序列为空")
            return
            
        self.send_command(self.gesture_sequence)
        self.log(f"执行序列: {self.gesture_sequence}")
        self.gesture_sequence = ""
        self.sequence_label.config(text="当前序列: ")
        
    def start_camera(self):
        """启动摄像头"""
        if self.is_camera_on:
            return
            
        try:
            self.camera = cv2.VideoCapture(0)
            if not self.camera.isOpened():
                messagebox.showerror("错误", "无法打开摄像头")
                return
                
            self.is_camera_on = True
            self.camera_label.config(text="摄像头: 开启")
            self.log("摄像头已启动")
            
            # 启动摄像头线程
            self.camera_thread = threading.Thread(target=self.camera_loop, daemon=True)
            self.camera_thread.start()
            
        except Exception as e:
            messagebox.showerror("摄像头错误", str(e))
            self.log(f"摄像头启动失败: {e}")
            
    def stop_camera(self):
        """停止摄像头"""
        self.is_camera_on = False
        if self.camera:
            self.camera.release()
            self.camera = None
        self.camera_label.config(text="摄像头: 关闭")
        self.log("摄像头已停止")
        
    def toggle_gesture_mode(self):
        """切换手势识别模式"""
        if not self.is_camera_on:
            messagebox.showwarning("警告", "请先启动摄像头")
            return
            
        self.gesture_mode = not self.gesture_mode
        if self.gesture_mode:
            self.mimic_mode = False
            self.log("已启用手势识别模式")
        else:
            self.log("已禁用手势识别模式")
            
    def toggle_mimic_mode(self):
        """切换实时模仿模式"""
        if not self.is_camera_on:
            messagebox.showwarning("警告", "请先启动摄像头")
            return
            
        self.mimic_mode = not self.mimic_mode
        if self.mimic_mode:
            self.gesture_mode = False
            self.log("已启用实时模仿模式")
        else:
            self.log("已禁用实时模仿模式")
            
    def camera_loop(self):
        """摄像头循环"""
        while self.is_camera_on and self.camera:
            ret, frame = self.camera.read()
            if not ret:
                continue
                
            # 处理手势识别
            if self.gesture_mode:
                gesture = self.detect_gesture(frame)
                if gesture is not None:
                    self.handle_gesture(gesture)
                    
            # 处理实时模仿
            elif self.mimic_mode:
                finger_states = self.detect_finger_states(frame)
                if finger_states:
                    self.send_mimic_command(finger_states)
                    
            # 显示图像
            cv2.imshow("Hand Control", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
                
        cv2.destroyAllWindows()
        
    def detect_gesture(self, frame):
        """检测手势（简化版）"""
        # 这里应该实现完整的手势识别算法
        # 暂时返回None，避免误触发
        return None
        
    def detect_finger_states(self, frame):
        """检测手指状态（简化版）"""
        # 这里应该实现手指状态检测算法
        # 暂时返回None，避免误触发
        return None
        
    def handle_gesture(self, gesture):
        """处理检测到的手势"""
        if gesture != self.last_gesture:
            self.gesture_stable_frames = 0
            self.last_gesture = gesture
        else:
            self.gesture_stable_frames += 1
            
        if self.gesture_stable_frames >= self.required_stable_frames:
            self.send_command(str(gesture))
            self.gesture_stable_frames = 0
            
    def send_mimic_command(self, finger_states):
        """发送模仿命令"""
        # 格式: M:小指,无名指,中指,食指,大拇指,手腕
        command = f"M:{','.join(map(str, finger_states))}"
        self.send_command(command)
        
    def run(self):
        """运行GUI"""
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            self.log("程序被用户中断")
        finally:
            self.cleanup()
            
    def cleanup(self):
        """清理资源"""
        self.stop_camera()
        self.disconnect_arduino()
        self.log("程序已退出")

if __name__ == "__main__":
    app = AdvancedHandControl()
    app.run()
