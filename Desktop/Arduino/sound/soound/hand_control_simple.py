#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
机械手控制系统 - 简化版GUI（仅手动控制）
"""

import tkinter as tk
from tkinter import ttk, scrolledtext
import serial
import serial.tools.list_ports
import time
import threading
import queue

class SimpleHandControl:
    def __init__(self, root):
        self.root = root
        self.root.title("机械手控制系统 - 简化版")
        self.root.geometry("600x500")
        
        # 串口和控制相关
        self.arduino = None
        self.command_queue = queue.Queue()
        
        # 创建界面
        self.create_widgets()
        
        # 启动命令处理线程
        self.processing_thread = threading.Thread(target=self.process_commands, daemon=True)
        self.processing_thread.start()
        
        # 自动连接Arduino
        self.auto_connect_arduino()
        
    def create_widgets(self):
        """创建界面组件"""
        # 标题
        title = tk.Label(self.root, text="🤖 机械手控制系统", 
                        font=("Arial", 20, "bold"))
        title.pack(pady=10)
        
        # 串口状态
        status_frame = tk.LabelFrame(self.root, text="连接状态", 
                                    font=("Arial", 12))
        status_frame.pack(fill=tk.X, padx=20, pady=10)
        
        self.status_label = tk.Label(status_frame, text="● 未连接", 
                                     font=("Arial", 11), fg="red")
        self.status_label.pack(anchor=tk.W, padx=10, pady=5)
        
        self.port_label = tk.Label(status_frame, text="", 
                                   font=("Arial", 10))
        self.port_label.pack(anchor=tk.W, padx=10)
        
        reconnect_btn = tk.Button(status_frame, text="重新连接",
                                 command=self.reconnect_arduino)
        reconnect_btn.pack(pady=5)
        
        # 控制面板
        control_frame = tk.LabelFrame(self.root, text="手动控制", 
                                     font=("Arial", 12))
        control_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # 数字按钮
        btn_frame = tk.Frame(control_frame)
        btn_frame.pack(pady=20)
        
        # 创建数字按钮网格
        buttons = [
            ['1', '2', '3'],
            ['4', '5', '6'],
            ['7', '8', '9'],
            ['0', '10', '✋']
        ]
        
        for i, row in enumerate(buttons):
            for j, text in enumerate(row):
                if text == '✋':
                    btn = tk.Button(btn_frame, text=text, width=8, height=3,
                                   font=("Arial", 14),
                                   command=lambda: self.send_command('5'))
                else:
                    btn = tk.Button(btn_frame, text=text, width=8, height=3,
                                   font=("Arial", 14),
                                   command=lambda t=text: self.send_command(t))
                btn.grid(row=i, column=j, padx=5, pady=5)
        
        # 输入框
        input_frame = tk.Frame(control_frame)
        input_frame.pack(pady=10)
        
        tk.Label(input_frame, text="自定义命令:", 
                font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
        
        self.entry = tk.Entry(input_frame, font=("Arial", 11), width=10)
        self.entry.pack(side=tk.LEFT, padx=5)
        self.entry.bind('<Return>', lambda e: self.send_manual())
        
        send_btn = tk.Button(input_frame, text="发送",
                            command=self.send_manual)
        send_btn.pack(side=tk.LEFT)
        
        # 日志区域
        log_frame = tk.LabelFrame(self.root, text="日志", 
                                 font=("Arial", 12))
        log_frame.pack(fill=tk.X, padx=20, pady=10)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=6, 
                                                  font=("Courier", 10))
        self.log_text.pack(padx=10, pady=10, fill=tk.X)
        
    def log(self, message):
        """添加日志"""
        timestamp = time.strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        
    def auto_connect_arduino(self):
        """自动连接Arduino"""
        self.log("正在搜索Arduino...")
        ports = serial.tools.list_ports.comports()
        
        for port in ports:
            if 'usbserial' in port.device or 'usbmodem' in port.device:
                try:
                    self.arduino = serial.Serial(port.device, 9600, timeout=1)
                    time.sleep(2)
                    self.status_label.config(text="● 已连接", fg="green")
                    self.port_label.config(text=f"端口: {port.device}")
                    self.log(f"成功连接到: {port.device}")
                    return True
                except Exception as e:
                    self.log(f"连接失败: {e}")
                    continue
        
        self.log("未找到Arduino设备")
        self.status_label.config(text="● 未连接", fg="red")
        return False
        
    def reconnect_arduino(self):
        """重新连接Arduino"""
        if self.arduino and self.arduino.is_open:
            self.arduino.close()
        self.auto_connect_arduino()
        
    def send_command(self, command):
        """发送命令"""
        self.command_queue.put(command)
        self.log(f"发送命令: {command}")
        
    def send_manual(self):
        """发送手动输入的命令"""
        command = self.entry.get().strip()
        if command:
            self.send_command(command)
            self.entry.delete(0, tk.END)
            
    def process_commands(self):
        """处理命令队列"""
        while True:
            if not self.command_queue.empty():
                command = self.command_queue.get()
                if self.arduino and self.arduino.is_open:
                    try:
                        self.arduino.write(f"{command}\n".encode())
                        self.log(f"已发送到Arduino: {command}")
                    except Exception as e:
                        self.log(f"发送失败: {e}")
            time.sleep(0.1)
            
    def on_closing(self):
        """关闭窗口时的处理"""
        if self.arduino and self.arduino.is_open:
            self.arduino.close()
        self.root.destroy()

def main():
    root = tk.Tk()
    app = SimpleHandControl(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()