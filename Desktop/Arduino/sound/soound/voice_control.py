#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
语音控制机械手系统 - Mac端语音识别程序
通过语音识别数字0-9，并通过串口发送给Arduino控制机械手
"""

import speech_recognition as sr
import serial
import serial.tools.list_ports
import time
import sys
import threading
from queue import Queue
import os

class VoiceControlSystem:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        self.arduino = None
        self.running = False
        self.command_queue = Queue()
        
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
            '0': '0',
            '1': '1',
            '2': '2',
            '3': '3',
            '4': '4',
            '5': '5',
            '6': '6',
            '7': '7',
            '8': '8',
            '9': '9'
        }
    
    def list_serial_ports(self):
        """列出所有可用的串口"""
        ports = serial.tools.list_ports.comports()
        available_ports = []
        
        print("\n可用的串口设备：")
        for i, port in enumerate(ports):
            print(f"{i+1}. {port.device} - {port.description}")
            available_ports.append(port.device)
        
        return available_ports
    
    def connect_arduino(self):
        """连接到Arduino"""
        ports = self.list_serial_ports()
        
        if not ports:
            print("错误：未找到任何串口设备！")
            print("请确保Arduino已正确连接到电脑。")
            return False
        
        # 优先选择Arduino相关的串口
        arduino_ports = []
        for port in ports:
            # 查找包含 usbserial、usbmodem 或 Arduino 的端口
            if 'usbserial' in port or 'usbmodem' in port or 'Arduino' in port:
                arduino_ports.append(port)
        
        if arduino_ports:
            port_choice = arduino_ports[0]
            print(f"\n自动选择Arduino串口：{port_choice}")
        elif len(ports) == 1:
            port_choice = ports[0]
            print(f"\n自动选择唯一的串口：{port_choice}")
        else:
            try:
                choice = input("\n请输入串口编号 (1-{}): ".format(len(ports)))
                port_choice = ports[int(choice) - 1]
            except (ValueError, IndexError):
                print("无效的选择！")
                return False
        
        try:
            self.arduino = serial.Serial(port_choice, 9600, timeout=1)
            time.sleep(2)  # 等待Arduino重启
            print(f"成功连接到Arduino：{port_choice}")
            return True
        except serial.SerialException as e:
            print(f"连接失败：{e}")
            return False
    
    def calibrate_microphone(self):
        """校准麦克风噪音水平"""
        print("\n正在校准麦克风...")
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
    
    def send_command(self, digit):
        """发送命令到Arduino"""
        if self.arduino and self.arduino.is_open:
            try:
                self.arduino.write(digit.encode())
                print(f"✓ 已发送数字 {digit} 到机械手")
                return True
            except serial.SerialException as e:
                print(f"发送失败：{e}")
                return False
        else:
            print("错误：Arduino未连接")
            return False
    
    def process_commands(self):
        """处理命令队列的线程"""
        while self.running:
            if not self.command_queue.empty():
                digit = self.command_queue.get()
                self.send_command(digit)
            time.sleep(0.1)
    
    def listen_continuously(self):
        """持续监听语音输入"""
        print("\n开始语音识别...")
        print("说出数字 0-9 来控制机械手")
        print("按 Ctrl+C 退出程序\n")
        
        # 启动命令处理线程
        command_thread = threading.Thread(target=self.process_commands)
        command_thread.daemon = True
        command_thread.start()
        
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
                            self.command_queue.put(digit)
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
                print("\n正在退出...")
                break
            except Exception as e:
                print(f"发生错误：{e}")
                time.sleep(1)
    
    def test_mode(self):
        """测试模式：手动输入数字"""
        print("\n进入测试模式")
        print("直接输入数字 0-9 来控制机械手")
        print("输入 'q' 退出\n")
        
        while True:
            command = input("请输入数字 (0-9): ").strip()
            
            if command.lower() == 'q':
                break
            
            if command in '0123456789' and len(command) == 1:
                self.send_command(command)
            else:
                print("无效输入，请输入 0-9 之间的单个数字")
    
    def run(self):
        """主运行函数"""
        print("=" * 50)
        print("语音控制机械手系统")
        print("=" * 50)
        
        # 连接Arduino
        if not self.connect_arduino():
            print("\n无法连接Arduino，程序退出")
            return
        
        # 选择模式
        print("\n请选择模式：")
        print("1. 语音控制模式（推荐）")
        print("2. 测试模式（手动输入）")

        # 支持通过环境变量 VC_MODE=1/2 指定模式；
        # 非交互环境（stdin 非TTY）默认选择语音模式1
        env_choice = os.getenv("VC_MODE", "").strip()
        if env_choice in ("1", "2"):
            choice = env_choice
            print(f"自动选择模式：{choice}")
        else:
            try:
                if not sys.stdin.isatty():
                    choice = "1"
                    print("检测到非交互环境，自动选择模式：1")
                else:
                    choice = input("请选择 (1 或 2): ").strip()
            except Exception:
                choice = "1"
                print("输入异常，自动选择模式：1")
        
        if choice == '2':
            self.test_mode()
        else:
            # 校准麦克风
            self.calibrate_microphone()
            
            # 开始监听
            self.running = True
            try:
                self.listen_continuously()
            except KeyboardInterrupt:
                pass
            finally:
                self.running = False
        
        # 清理资源
        if self.arduino and self.arduino.is_open:
            self.arduino.close()
            print("已断开Arduino连接")
        
        print("程序已退出")

def main():
    """主函数"""
    try:
        system = VoiceControlSystem()
        system.run()
    except Exception as e:
        print(f"程序错误：{e}")
        sys.exit(1)

if __name__ == "__main__":
    main()