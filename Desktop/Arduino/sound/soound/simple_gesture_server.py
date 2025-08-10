#!/usr/bin/env python3
"""
简化版手势控制服务器
不依赖MediaPipe，提供Web界面控制
"""

from flask import Flask, request, jsonify, send_from_directory, Response
from flask_cors import CORS
import serial
import serial.tools.list_ports
import time
import json
import threading
import os
import cv2
import numpy as np

app = Flask(__name__)
CORS(app)

# 全局变量
arduino_serial = None
current_gesture = "无"
camera_active = False

class ArduinoSimulator:
    """Arduino模拟器（当没有实际硬件时）"""
    
    def __init__(self):
        self.gestures = {
            '0': '✊ 握拳',
            '1': '☝️ 食指',
            '2': '✌️ 剪刀手',
            '3': '👌 三指',
            '4': '🖐 四指',
            '5': '✋ 五指张开',
            '6': '🤙 电话手势',
            '6R': '6️⃣ 电话手势+旋转',
            '7': '🤏 三指捏合',
            '8': '🔫 手枪手势',
            '9': '🪝 钩状食指',
            '10': '👊 中国10'
        }
    
    def send_gesture(self, gesture):
        """模拟发送手势"""
        if gesture in self.gestures:
            print(f"[模拟] 执行手势: {self.gestures[gesture]}")
            return True
        return False

# 初始化Arduino连接
def init_arduino():
    global arduino_serial
    
    # 列出所有串口
    ports = serial.tools.list_ports.comports()
    arduino_ports = []
    
    for port in ports:
        if 'usbmodem' in port.device or 'USB' in port.device or 'COM' in port.device:
            arduino_ports.append(port.device)
    
    if arduino_ports:
        try:
            arduino_serial = serial.Serial(arduino_ports[0], 9600, timeout=1)
            time.sleep(2)  # 等待Arduino初始化
            print(f"✅ 已连接到Arduino: {arduino_ports[0]}")
            return True
        except Exception as e:
            print(f"❌ 无法连接到Arduino: {e}")
            arduino_serial = None
            return False
    else:
        print("⚠️ 未找到Arduino，使用模拟模式")
        arduino_serial = ArduinoSimulator()
        return False

# 发送手势命令
def send_gesture_command(gesture):
    global current_gesture
    
    current_gesture = gesture
    
    if arduino_serial:
        try:
            if isinstance(arduino_serial, ArduinoSimulator):
                # 模拟模式
                arduino_serial.send_gesture(gesture)
            else:
                # 真实Arduino
                command = f"{gesture}\n"
                arduino_serial.write(command.encode())
                print(f"📤 发送命令到Arduino: {gesture}")
            return True
        except Exception as e:
            print(f"❌ 发送失败: {e}")
            return False
    return False

# 简单的手势识别（基于颜色检测）
class SimpleGestureDetector:
    """简单的手势检测器（基于肤色检测）"""
    
    def __init__(self):
        self.lower_skin = np.array([0, 20, 70], dtype=np.uint8)
        self.upper_skin = np.array([20, 255, 255], dtype=np.uint8)
    
    def detect_hand(self, frame):
        """检测手部区域"""
        # 转换到HSV色彩空间
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # 创建肤色掩码
        mask = cv2.inRange(hsv, self.lower_skin, self.upper_skin)
        
        # 形态学操作去噪
        kernel = np.ones((3, 3), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=2)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
        
        # 查找轮廓
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if contours:
            # 找到最大轮廓（假设是手）
            max_contour = max(contours, key=cv2.contourArea)
            area = cv2.contourArea(max_contour)
            
            if area > 5000:  # 过滤小区域
                # 绘制轮廓
                cv2.drawContours(frame, [max_contour], -1, (0, 255, 0), 2)
                
                # 简单的手势判断（基于轮廓面积）
                if area < 10000:
                    return "0"  # 握拳
                elif area < 15000:
                    return "1"  # 一指
                elif area < 20000:
                    return "2"  # 二指
                else:
                    return "5"  # 张开
        
        return None

# Flask路由
@app.route('/')
def index():
    """返回主页"""
    return """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>手势控制系统</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: 'Arial', sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
            color: white;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        h1 {
            text-align: center;
            margin-bottom: 30px;
            font-size: 2.5em;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        .status {
            text-align: center;
            padding: 15px;
            background: rgba(255,255,255,0.1);
            border-radius: 10px;
            margin-bottom: 30px;
            backdrop-filter: blur(10px);
        }
        .gesture-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
            gap: 15px;
            margin-bottom: 30px;
        }
        .gesture-btn {
            padding: 20px;
            border: none;
            background: rgba(255,255,255,0.2);
            color: white;
            border-radius: 10px;
            font-size: 1.2em;
            cursor: pointer;
            transition: all 0.3s ease;
            backdrop-filter: blur(10px);
            text-align: center;
        }
        .gesture-btn:hover {
            transform: translateY(-5px);
            background: rgba(255,255,255,0.3);
            box-shadow: 0 8px 20px rgba(0,0,0,0.3);
        }
        .gesture-btn:active {
            transform: translateY(0);
        }
        .gesture-btn.special-6 {
            background: linear-gradient(145deg, #ff6b6b, #feca57);
        }
        .gesture-btn.rotate-6 {
            background: linear-gradient(145deg, #00d2d3, #54a0ff);
            animation: pulse 2s infinite;
        }
        @keyframes pulse {
            0%, 100% { transform: scale(1); }
            50% { transform: scale(1.05); }
        }
        .emoji {
            font-size: 2em;
            display: block;
            margin-bottom: 10px;
        }
        #video-container {
            margin: 30px 0;
            text-align: center;
        }
        #video {
            width: 100%;
            max-width: 640px;
            border-radius: 10px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.3);
        }
        .camera-controls {
            text-align: center;
            margin: 20px 0;
        }
        .camera-btn {
            padding: 10px 30px;
            margin: 0 10px;
            border: none;
            background: rgba(76, 175, 80, 0.8);
            color: white;
            border-radius: 5px;
            cursor: pointer;
            font-size: 1.1em;
            transition: all 0.3s ease;
        }
        .camera-btn:hover {
            background: rgba(76, 175, 80, 1);
        }
        .camera-btn.stop {
            background: rgba(244, 67, 54, 0.8);
        }
        .camera-btn.stop:hover {
            background: rgba(244, 67, 54, 1);
        }
        #message {
            text-align: center;
            padding: 10px;
            margin: 20px 0;
            border-radius: 5px;
            background: rgba(0,0,0,0.3);
            display: none;
        }
        #message.show {
            display: block;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🤖 智能手势控制系统</h1>
        
        <div class="status" id="status">
            系统状态：<span id="status-text">检查中...</span>
        </div>
        
        <div id="message"></div>
        
        <div class="gesture-grid">
            <button class="gesture-btn" onclick="sendGesture('0')">
                <span class="emoji">✊</span>
                0 握拳
            </button>
            <button class="gesture-btn" onclick="sendGesture('1')">
                <span class="emoji">☝️</span>
                1 食指
            </button>
            <button class="gesture-btn" onclick="sendGesture('2')">
                <span class="emoji">✌️</span>
                2 剪刀手
            </button>
            <button class="gesture-btn" onclick="sendGesture('3')">
                <span class="emoji">👌</span>
                3 三指
            </button>
            <button class="gesture-btn" onclick="sendGesture('4')">
                <span class="emoji">🖐</span>
                4 四指
            </button>
            <button class="gesture-btn" onclick="sendGesture('5')">
                <span class="emoji">✋</span>
                5 张开
            </button>
            <button class="gesture-btn special-6" onclick="sendGesture('6')">
                <span class="emoji">🤙</span>
                6 电话
            </button>
            <button class="gesture-btn rotate-6" onclick="sendGesture('6R')">
                <span class="emoji">6️⃣</span>
                6 旋转
            </button>
            <button class="gesture-btn" onclick="sendGesture('7')">
                <span class="emoji">🤏</span>
                7 捏合
            </button>
            <button class="gesture-btn" onclick="sendGesture('8')">
                <span class="emoji">🔫</span>
                8 手枪
            </button>
            <button class="gesture-btn" onclick="sendGesture('9')">
                <span class="emoji">🪝</span>
                9 钩状
            </button>
            <button class="gesture-btn" onclick="sendGesture('10')">
                <span class="emoji">👊</span>
                10 中国
            </button>
        </div>
        
        <div class="camera-controls">
            <button class="camera-btn" onclick="startCamera()">📷 启动摄像头</button>
            <button class="camera-btn stop" onclick="stopCamera()">🛑 停止摄像头</button>
        </div>
        
        <div id="video-container">
            <img id="video" style="display:none;" />
        </div>
    </div>
    
    <script>
        let cameraInterval = null;
        
        // 检查系统状态
        fetch('/api/status')
            .then(response => response.json())
            .then(data => {
                const statusText = document.getElementById('status-text');
                if (data.arduino_connected) {
                    statusText.textContent = '✅ Arduino已连接';
                    statusText.style.color = '#4caf50';
                } else {
                    statusText.textContent = '⚠️ 模拟模式（Arduino未连接）';
                    statusText.style.color = '#ff9800';
                }
            });
        
        // 发送手势命令
        function sendGesture(gesture) {
            fetch('/api/gesture', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ gesture: gesture })
            })
            .then(response => response.json())
            .then(data => {
                showMessage(`✅ 已发送手势: ${gesture}`, 'success');
            })
            .catch(error => {
                showMessage(`❌ 发送失败: ${error}`, 'error');
            });
        }
        
        // 显示消息
        function showMessage(text, type) {
            const message = document.getElementById('message');
            message.textContent = text;
            message.className = 'show';
            message.style.background = type === 'success' ? 
                'rgba(76, 175, 80, 0.3)' : 'rgba(244, 67, 54, 0.3)';
            
            setTimeout(() => {
                message.className = '';
            }, 3000);
        }
        
        // 启动摄像头
        function startCamera() {
            const video = document.getElementById('video');
            video.style.display = 'block';
            video.src = '/api/camera/feed?' + Date.now();
            showMessage('📷 摄像头已启动', 'success');
        }
        
        // 停止摄像头
        function stopCamera() {
            const video = document.getElementById('video');
            video.style.display = 'none';
            video.src = '';
            showMessage('🛑 摄像头已停止', 'success');
        }
    </script>
</body>
</html>
"""

@app.route('/api/status')
def get_status():
    """获取系统状态"""
    return jsonify({
        'arduino_connected': arduino_serial is not None and not isinstance(arduino_serial, ArduinoSimulator),
        'current_gesture': current_gesture,
        'camera_active': camera_active
    })

@app.route('/api/gesture', methods=['POST'])
def send_gesture():
    """发送手势命令"""
    data = request.get_json()
    gesture = data.get('gesture', '')
    
    success = send_gesture_command(gesture)
    
    return jsonify({
        'success': success,
        'gesture': gesture,
        'simulated': isinstance(arduino_serial, ArduinoSimulator)
    })

@app.route('/api/camera/feed')
def camera_feed():
    """摄像头视频流"""
    def generate():
        cap = cv2.VideoCapture(0)
        detector = SimpleGestureDetector()
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # 镜像翻转
            frame = cv2.flip(frame, 1)
            
            # 检测手势
            gesture = detector.detect_hand(frame)
            if gesture:
                cv2.putText(frame, f"Gesture: {gesture}", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            
            # 编码为JPEG
            ret, buffer = cv2.imencode('.jpg', frame)
            frame_bytes = buffer.tobytes()
            
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
        
        cap.release()
    
    return Response(generate(),
                   mimetype='multipart/x-mixed-replace; boundary=frame')

def main():
    """主函数"""
    print("=" * 50)
    print("🚀 启动手势控制系统")
    print("=" * 50)
    
    # 初始化Arduino
    init_arduino()
    
    print("\n📱 Web界面地址: http://localhost:8080")
    print("📋 使用说明:")
    print("  1. 点击手势按钮发送命令")
    print("  2. 点击'6 电话'显示普通数字6")
    print("  3. 点击'6 旋转'显示数字6并旋转手腕")
    print("\n按 Ctrl+C 退出\n")
    
    # 启动Flask服务器
    app.run(host='0.0.0.0', port=8080, debug=False)

if __name__ == "__main__":
    main()
