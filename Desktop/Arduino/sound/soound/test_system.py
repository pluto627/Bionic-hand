#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
系统测试脚本 - 检查所有依赖是否正确安装
"""

import sys
import subprocess

def check_import(module_name, package_name=None):
    """检查模块是否可以导入"""
    if package_name is None:
        package_name = module_name
        
    try:
        __import__(module_name)
        print(f"✅ {package_name} 已安装")
        return True
    except ImportError:
        print(f"❌ {package_name} 未安装")
        return False

def check_camera():
    """检查摄像头是否可用"""
    try:
        import cv2
        cap = cv2.VideoCapture(0)
        if cap.isOpened():
            cap.release()
            print("✅ 摄像头可用")
            return True
        else:
            print("❌ 摄像头不可用")
            return False
    except:
        print("❌ 无法访问摄像头")
        return False

def check_microphone():
    """检查麦克风是否可用"""
    try:
        import speech_recognition as sr
        r = sr.Recognizer()
        with sr.Microphone() as source:
            print("✅ 麦克风可用")
            return True
    except:
        print("❌ 麦克风不可用或PyAudio未正确安装")
        return False

def check_serial_ports():
    """检查串口设备"""
    try:
        import serial.tools.list_ports
        ports = list(serial.tools.list_ports.comports())
        if ports:
            print("✅ 找到串口设备:")
            for port in ports:
                print(f"   - {port.device}: {port.description}")
            return True
        else:
            print("⚠️  未找到串口设备（Arduino可能未连接）")
            return False
    except:
        print("❌ 无法检查串口")
        return False

def main():
    print("=" * 50)
    print("机械手控制系统 - 环境检查")
    print("=" * 50)
    print()
    
    print("检查Python版本...")
    python_version = sys.version_info
    if python_version.major >= 3 and python_version.minor >= 8:
        print(f"✅ Python {python_version.major}.{python_version.minor}.{python_version.micro}")
    else:
        print(f"⚠️  Python版本过低: {python_version.major}.{python_version.minor}.{python_version.micro}")
        print("   建议使用Python 3.8或更高版本")
    print()
    
    print("检查必要的Python包...")
    all_ok = True
    
    # 检查基本包
    all_ok &= check_import("serial", "pyserial")
    all_ok &= check_import("speech_recognition", "SpeechRecognition")
    all_ok &= check_import("cv2", "opencv-python")
    all_ok &= check_import("mediapipe")
    all_ok &= check_import("PIL", "Pillow")
    all_ok &= check_import("numpy")
    all_ok &= check_import("tkinter")
    print()
    
    print("检查硬件设备...")
    check_serial_ports()
    check_camera()
    check_microphone()
    print()
    
    print("=" * 50)
    if all_ok:
        print("✅ 所有必要的包都已安装！")
        print("您可以运行: ./start_gui.sh 启动系统")
    else:
        print("❌ 有些包未安装")
        print("请运行: pip install -r requirements.txt")
    print("=" * 50)

if __name__ == "__main__":
    main()