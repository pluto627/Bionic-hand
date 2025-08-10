#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
机械手Web控制系统 - 支持GUI和视频手势识别
"""

import os
# 设置OpenCV环境变量，跳过权限请求
os.environ['OPENCV_AVFOUNDATION_SKIP_AUTH'] = '1'

from flask import Flask, render_template, request, jsonify, Response
from flask_cors import CORS
import serial
import serial.tools.list_ports
import cv2
import numpy as np
import time
import threading
import base64
import json

app = Flask(__name__)
CORS(app)

# 全局变量
arduino = None
camera = None
camera_thread = None
camera_running = False
gesture_detection_enabled = False
mimic_mode_enabled = False  # 实时模仿模式

def connect_arduino():
    """连接Arduino"""
    global arduino
    ports = serial.tools.list_ports.comports()
    
    for port in ports:
        if 'usbserial' in port.device or 'usbmodem' in port.device:
            try:
                arduino = serial.Serial(port.device, 9600, timeout=1)
                time.sleep(2)
                return {'success': True, 'port': port.device}
            except Exception as e:
                continue
    
    return {'success': False, 'message': '未找到Arduino设备'}

def send_to_arduino(command):
    """发送命令到Arduino"""
    global arduino
    if arduino and arduino.is_open:
        try:
            arduino.write(f"{command}\n".encode())
            return True
        except:
            return False
    return False

# 导入手势识别模块
try:
    from hand_recognition import get_recognizer
    recognizer = get_recognizer()
except ImportError:
    recognizer = None
    print("警告：手势识别模块未找到，使用简单识别")

# 导入实时模仿模块
try:
    from realtime_mimic import RealtimeMimic
    mimic_system = RealtimeMimic()
except ImportError:
    mimic_system = None
    print("警告：实时模仿模块未找到")

def detect_hand_gesture(frame):
    """改进的手势检测"""
    if recognizer:
        # 使用改进的识别器
        gesture, contour, mask = recognizer.recognize_gesture(frame)
        
        # 如果需要，可以获取特征并绘制调试信息
        if contour is not None:
            features = recognizer.get_hand_features(contour)
            if features:
                # 可选：绘制调试信息
                # recognizer.draw_debug_info(frame, contour, features, gesture)
                pass
        
        return gesture
    else:
        # 降级到简单识别
        return simple_hand_gesture(frame)

def simple_hand_gesture(frame):
    """简单的手势检测（备用）"""
    # 转换到HSV色彩空间
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    
    # 定义肤色范围
    lower_skin = np.array([0, 20, 70], dtype=np.uint8)
    upper_skin = np.array([20, 255, 255], dtype=np.uint8)
    
    # 创建肤色掩码
    mask = cv2.inRange(hsv, lower_skin, upper_skin)
    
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
                    
                    # 返回估计的手势
                    if finger_count == 0:
                        return 0  # 握拳
                    elif finger_count == 1:
                        return 1
                    elif finger_count == 2:
                        return 2
                    elif finger_count == 3:
                        return 3
                    elif finger_count == 4:
                        return 4
                    else:
                        return 5  # 五指张开
    
    return None

def generate_frames():
    """生成视频流"""
    global camera, gesture_detection_enabled, mimic_mode_enabled
    
    try:
        if camera is None or not camera.isOpened():
            camera = cv2.VideoCapture(0)
            # 设置摄像头参数
            camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            time.sleep(1)  # 等待摄像头初始化
            
        if not camera.isOpened():
            print("错误：无法打开摄像头")
            # 生成错误图像
            error_img = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(error_img, "Camera Error", (200, 240),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            ret, buffer = cv2.imencode('.jpg', error_img)
            frame = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
            return
        
        last_gesture = None
        gesture_count = 0
        last_mimic_command = None
        
        while camera_running:
            success, frame = camera.read()
            if not success:
                print("警告：无法读取摄像头帧")
                # 生成黑色图像
                frame = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(frame, "No Signal", (250, 240),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            else:
                # 翻转图像（镜像）
                frame = cv2.flip(frame, 1)
                
                # 实时模仿模式
                if mimic_mode_enabled and mimic_system:
                    finger_states, contour, mask = mimic_system.detect_individual_fingers(frame)
                    
                    if finger_states is not None:
                        # 稳定化检测
                        stabilized = mimic_system.stabilize_detection(finger_states)
                        
                        if stabilized:
                            # 生成并发送模仿命令
                            command = mimic_system.get_mimic_command(stabilized)
                            if command != last_mimic_command:
                                send_to_arduino(command)
                                last_mimic_command = command
                            
                            # 绘制调试信息
                            frame = mimic_system.draw_debug_info(frame, contour, stabilized)
                    
                    # 显示模式状态
                    cv2.putText(frame, "MIMIC MODE: ON", (10, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
                    
                # 手势识别模式（数字识别）
                elif gesture_detection_enabled:
                    gesture = detect_hand_gesture(frame)
                    
                    # 手势稳定性检测
                    if gesture == last_gesture and gesture is not None:
                        gesture_count += 1
                        if gesture_count >= 15:  # 需要15帧稳定
                            send_to_arduino(str(gesture))
                            gesture_count = 0
                    else:
                        gesture_count = 0
                        last_gesture = gesture
                    
                    # 在图像上显示检测到的手势
                    if gesture is not None:
                        cv2.putText(frame, f"Gesture: {gesture}", (10, 30),
                                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    
                    # 显示手势检测状态
                    cv2.putText(frame, "Gesture Detection: ON", (10, 60),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                else:
                    cv2.putText(frame, "Manual Control Mode", (10, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2)
            
            # 编码为JPEG
            ret, buffer = cv2.imencode('.jpg', frame)
            if ret:
                frame = buffer.tobytes()
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
            
            time.sleep(0.03)  # 约30fps
    except Exception as e:
        print(f"视频流错误: {e}")

@app.route('/')
def index():
    """主页"""
    return render_template('index.html')

@app.route('/connect', methods=['POST'])
def connect():
    """连接Arduino"""
    result = connect_arduino()
    return jsonify(result)

@app.route('/send_command', methods=['POST'])
def send_command():
    """发送命令"""
    data = request.json
    command = data.get('command')
    
    if command:
        success = send_to_arduino(command)
        return jsonify({'success': success})
    
    return jsonify({'success': False, 'message': 'No command provided'})

@app.route('/video_feed')
def video_feed():
    """视频流路由"""
    global camera_running
    camera_running = True
    return Response(generate_frames(),
                   mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/start_camera', methods=['POST'])
def start_camera():
    """启动摄像头"""
    global camera_running, camera
    
    try:
        camera_running = True
        if camera is None or not camera.isOpened():
            print("正在初始化摄像头...")
            camera = cv2.VideoCapture(0)
            
            # 等待摄像头准备就绪
            time.sleep(1)
            
            if camera.isOpened():
                # 设置摄像头参数
                camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                camera.set(cv2.CAP_PROP_FPS, 30)
                
                # 测试读取一帧
                ret, frame = camera.read()
                if ret:
                    print("摄像头初始化成功")
                    return jsonify({'success': True, 'message': '摄像头已启动'})
                else:
                    print("摄像头初始化失败：无法读取画面")
                    camera.release()
                    camera = None
                    camera_running = False
                    return jsonify({'success': False, 'message': '无法读取摄像头画面'})
            else:
                print("摄像头初始化失败：无法打开设备")
                camera_running = False
                return jsonify({'success': False, 'message': '无法打开摄像头'})
        else:
            print("摄像头已在运行")
            return jsonify({'success': True, 'message': '摄像头已在运行'})
            
    except Exception as e:
        print(f"启动摄像头错误: {e}")
        camera_running = False
        if camera:
            camera.release()
            camera = None
        return jsonify({'success': False, 'message': str(e)})

@app.route('/stop_camera', methods=['POST'])
def stop_camera():
    """停止摄像头"""
    global camera_running, camera
    camera_running = False
    if camera:
        camera.release()
        camera = None
    return jsonify({'success': True})

@app.route('/toggle_gesture', methods=['POST'])
def toggle_gesture():
    """切换手势检测"""
    global gesture_detection_enabled, mimic_mode_enabled
    gesture_detection_enabled = not gesture_detection_enabled
    # 如果启用手势检测，禁用模仿模式
    if gesture_detection_enabled:
        mimic_mode_enabled = False
    return jsonify({'enabled': gesture_detection_enabled})

@app.route('/toggle_mimic', methods=['POST'])
def toggle_mimic():
    """切换实时模仿模式"""
    global mimic_mode_enabled, gesture_detection_enabled
    mimic_mode_enabled = not mimic_mode_enabled
    # 如果启用模仿模式，禁用手势检测
    if mimic_mode_enabled:
        gesture_detection_enabled = False
    return jsonify({'enabled': mimic_mode_enabled})

@app.route('/status')
def status():
    """获取系统状态"""
    return jsonify({
        'arduino_connected': arduino is not None and arduino.is_open,
        'camera_running': camera_running,
        'gesture_enabled': gesture_detection_enabled,
        'mimic_enabled': mimic_mode_enabled
    })

# 创建templates文件夹
import os
if not os.path.exists('templates'):
    os.makedirs('templates')

# HTML模板内容
html_content = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>机械手控制系统</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        
        .header {
            text-align: center;
            color: white;
            margin-bottom: 30px;
        }
        
        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
        }
        
        .status-bar {
            background: white;
            border-radius: 10px;
            padding: 15px;
            margin-bottom: 20px;
            display: flex;
            justify-content: space-around;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        
        .status-item {
            display: flex;
            align-items: center;
            gap: 10px;
        }
        
        .status-dot {
            width: 10px;
            height: 10px;
            border-radius: 50%;
            background: #ccc;
        }
        
        .status-dot.connected {
            background: #4caf50;
            animation: pulse 2s infinite;
        }
        
        @keyframes pulse {
            0% { box-shadow: 0 0 0 0 rgba(76, 175, 80, 0.7); }
            70% { box-shadow: 0 0 0 10px rgba(76, 175, 80, 0); }
            100% { box-shadow: 0 0 0 0 rgba(76, 175, 80, 0); }
        }
        
        .main-content {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
        }
        
        .control-panel, .video-panel {
            background: white;
            border-radius: 10px;
            padding: 20px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        
        .control-section {
            margin-bottom: 25px;
        }
        
        .control-section h3 {
            color: #333;
            margin-bottom: 15px;
            font-size: 1.2em;
        }
        
        .number-grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 10px;
        }
        
        .btn {
            padding: 15px;
            border: none;
            border-radius: 8px;
            font-size: 1.2em;
            cursor: pointer;
            transition: all 0.3s;
            font-weight: bold;
        }
        
        .btn-number {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }
        
        .btn-number:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 8px rgba(0,0,0,0.2);
        }
        
        .btn-number:active {
            transform: translateY(0);
        }
        
        .btn-control {
            background: #4caf50;
            color: white;
            width: 100%;
            margin-top: 10px;
        }
        
        .btn-control:hover {
            background: #45a049;
        }
        
        .btn-danger {
            background: #f44336;
        }
        
        .btn-danger:hover {
            background: #da190b;
        }
        
        .video-container {
            position: relative;
            width: 100%;
            background: #000;
            border-radius: 8px;
            overflow: hidden;
            min-height: 400px;
        }
        
        #videoFeed {
            width: 100%;
            height: auto;
            display: block;
        }
        
        .video-placeholder {
            display: flex;
            align-items: center;
            justify-content: center;
            height: 400px;
            color: white;
            font-size: 1.2em;
        }
        
        .log-container {
            grid-column: 1 / -1;
            background: white;
            border-radius: 10px;
            padding: 20px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            max-height: 200px;
        }
        
        .log-container h3 {
            margin-bottom: 10px;
        }
        
        #logContent {
            background: #f5f5f5;
            border-radius: 5px;
            padding: 10px;
            height: 120px;
            overflow-y: auto;
            font-family: monospace;
            font-size: 0.9em;
        }
        
        .log-entry {
            margin-bottom: 5px;
            padding: 2px 0;
        }
        
        @media (max-width: 768px) {
            .main-content {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🤖 机械手控制系统</h1>
            <p>Web控制界面</p>
        </div>
        
        <div class="status-bar">
            <div class="status-item">
                <span class="status-dot" id="arduinoStatus"></span>
                <span>Arduino: <span id="arduinoText">未连接</span></span>
            </div>
            <div class="status-item">
                <span class="status-dot" id="cameraStatus"></span>
                <span>摄像头: <span id="cameraText">未启动</span></span>
            </div>
            <div class="status-item">
                <span class="status-dot" id="gestureStatus"></span>
                <span>手势识别: <span id="gestureText">已禁用</span></span>
            </div>
        </div>
        
        <div class="main-content">
            <div class="control-panel">
                <div class="control-section">
                    <h3>📝 手动控制</h3>
                    <div class="number-grid">
                        <button class="btn btn-number" onclick="sendCommand('1')">1</button>
                        <button class="btn btn-number" onclick="sendCommand('2')">2</button>
                        <button class="btn btn-number" onclick="sendCommand('3')">3</button>
                        <button class="btn btn-number" onclick="sendCommand('4')">4</button>
                        <button class="btn btn-number" onclick="sendCommand('5')">5</button>
                        <button class="btn btn-number" onclick="sendCommand('6')">6</button>
                        <button class="btn btn-number" onclick="sendCommand('7')">7</button>
                        <button class="btn btn-number" onclick="sendCommand('8')">8</button>
                        <button class="btn btn-number" onclick="sendCommand('9')">9</button>
                        <button class="btn btn-number" onclick="sendCommand('0')">0</button>
                        <button class="btn btn-number" onclick="sendCommand('10')">10</button>
                        <button class="btn btn-number" onclick="sendCommand('6')">6️⃣</button>
                    </div>
                </div>
                
                <div class="control-section">
                    <h3>🎮 系统控制</h3>
                    <button class="btn btn-control" onclick="connectArduino()">连接Arduino</button>
                    <button class="btn btn-control" id="cameraBtn" onclick="toggleCamera()">启动摄像头</button>
                    <button class="btn btn-control" id="gestureBtn" onclick="toggleGesture()">启用手势识别</button>
                    <button class="btn btn-control" id="mimicBtn" onclick="toggleMimic()">启用实时模仿</button>
                </div>
            </div>
            
            <div class="video-panel">
                <h3>📹 视频预览</h3>
                <div class="video-container">
                    <div id="videoPlaceholder" class="video-placeholder">
                        摄像头未启动
                    </div>
                    <img id="videoFeed" style="display:none;">
                </div>
            </div>
            
            <div class="log-container">
                <h3>📋 系统日志</h3>
                <div id="logContent"></div>
            </div>
        </div>
    </div>
    
    <script>
        let cameraRunning = false;
        let gestureEnabled = false;
        
        function addLog(message) {
            const logContent = document.getElementById('logContent');
            const time = new Date().toLocaleTimeString();
            const entry = document.createElement('div');
            entry.className = 'log-entry';
            entry.textContent = `[${time}] ${message}`;
            logContent.appendChild(entry);
            logContent.scrollTop = logContent.scrollHeight;
        }
        
        async function connectArduino() {
            addLog('正在连接Arduino...');
            try {
                const response = await fetch('/connect', { method: 'POST' });
                const data = await response.json();
                
                if (data.success) {
                    document.getElementById('arduinoStatus').classList.add('connected');
                    document.getElementById('arduinoText').textContent = '已连接';
                    addLog(`成功连接到Arduino: ${data.port}`);
                } else {
                    addLog('Arduino连接失败');
                }
            } catch (error) {
                addLog('连接错误: ' + error);
            }
        }
        
        async function sendCommand(command) {
            addLog(`发送命令: ${command}`);
            try {
                const response = await fetch('/send_command', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ command: command })
                });
                const data = await response.json();
                
                if (data.success) {
                    addLog(`命令 ${command} 发送成功`);
                } else {
                    addLog(`命令 ${command} 发送失败`);
                }
            } catch (error) {
                addLog('发送错误: ' + error);
            }
        }
        
        async function toggleCamera() {
            const btn = document.getElementById('cameraBtn');
            
            if (!cameraRunning) {
                addLog('启动摄像头...');
                await fetch('/start_camera', { method: 'POST' });
                
                document.getElementById('videoPlaceholder').style.display = 'none';
                document.getElementById('videoFeed').style.display = 'block';
                document.getElementById('videoFeed').src = '/video_feed';
                
                document.getElementById('cameraStatus').classList.add('connected');
                document.getElementById('cameraText').textContent = '运行中';
                btn.textContent = '停止摄像头';
                btn.classList.add('btn-danger');
                cameraRunning = true;
                addLog('摄像头已启动');
            } else {
                addLog('停止摄像头...');
                await fetch('/stop_camera', { method: 'POST' });
                
                document.getElementById('videoPlaceholder').style.display = 'flex';
                document.getElementById('videoFeed').style.display = 'none';
                document.getElementById('videoFeed').src = '';
                
                document.getElementById('cameraStatus').classList.remove('connected');
                document.getElementById('cameraText').textContent = '未启动';
                btn.textContent = '启动摄像头';
                btn.classList.remove('btn-danger');
                cameraRunning = false;
                addLog('摄像头已停止');
            }
        }
        
        async function toggleGesture() {
            const btn = document.getElementById('gestureBtn');
            const mimicBtn = document.getElementById('mimicBtn');
            
            const response = await fetch('/toggle_gesture', { method: 'POST' });
            const data = await response.json();
            
            gestureEnabled = data.enabled;
            
            if (gestureEnabled) {
                document.getElementById('gestureStatus').classList.add('connected');
                document.getElementById('gestureText').textContent = '已启用';
                btn.textContent = '禁用手势识别';
                btn.classList.add('btn-danger');
                addLog('手势识别已启用');
                
                // 确保模仿模式关闭
                mimicBtn.textContent = '启用实时模仿';
                mimicBtn.classList.remove('btn-danger');
            } else {
                document.getElementById('gestureStatus').classList.remove('connected');
                document.getElementById('gestureText').textContent = '已禁用';
                btn.textContent = '启用手势识别';
                btn.classList.remove('btn-danger');
                addLog('手势识别已禁用');
            }
        }
        
        async function toggleMimic() {
            const btn = document.getElementById('mimicBtn');
            const gestureBtn = document.getElementById('gestureBtn');
            
            const response = await fetch('/toggle_mimic', { method: 'POST' });
            const data = await response.json();
            
            if (data.enabled) {
                btn.textContent = '禁用实时模仿';
                btn.classList.add('btn-danger');
                addLog('实时模仿模式已启用 - 机械手将复制您的手势');
                
                // 确保手势识别关闭
                document.getElementById('gestureStatus').classList.remove('connected');
                document.getElementById('gestureText').textContent = '已禁用';
                gestureBtn.textContent = '启用手势识别';
                gestureBtn.classList.remove('btn-danger');
                gestureEnabled = false;
            } else {
                btn.textContent = '启用实时模仿';
                btn.classList.remove('btn-danger');
                addLog('实时模仿模式已禁用');
            }
        }
        
        // 页面加载时自动连接Arduino
        window.onload = function() {
            addLog('系统已就绪');
            connectArduino();
        };
    </script>
</body>
</html>"""

# 写入HTML模板
with open('templates/index.html', 'w', encoding='utf-8') as f:
    f.write(html_content)

if __name__ == '__main__':
    print("=" * 50)
    print("🌐 机械手Web控制系统")
    print("=" * 50)
    print("服务器启动中...")
    print("请在浏览器中访问: http://localhost:5050")
    print("=" * 50)
    
    # 自动连接Arduino
    connect_arduino()
    
    # 启动Flask服务器
    app.run(host='0.0.0.0', port=5050, debug=False)