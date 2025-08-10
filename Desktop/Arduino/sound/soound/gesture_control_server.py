#!/usr/bin/env python3
"""
手势控制Web服务器
集成Web界面、手势识别和Arduino控制
"""

from flask import Flask, request, jsonify, send_file, Response
from flask_cors import CORS
import asyncio
import websockets
import json
import threading
import serial
import time
import cv2
import numpy as np
import os
from datetime import datetime
import base64

# 导入手势识别模块
from hand_gesture_recognition import GestureRecognizer, ArduinoController

app = Flask(__name__)
CORS(app)

# 全局变量
gesture_recognizer = None
arduino_controller = None
camera_thread = None
camera_running = False
connected_clients = set()
current_gesture = "无"
current_accuracy = 0.0
current_fps = 0.0

# 初始化组件
def init_components():
    global gesture_recognizer, arduino_controller
    
    # 初始化手势识别器
    gesture_recognizer = GestureRecognizer()
    print("✅ 手势识别器已初始化")
    
    # 查找Arduino端口
    import glob
    ports = glob.glob('/dev/cu.usbmodem*') + glob.glob('/dev/ttyUSB*') + glob.glob('COM*')
    
    if ports:
        print(f"找到Arduino端口: {ports[0]}")
        arduino_controller = ArduinoController(ports[0])
    else:
        print("⚠️ 未找到Arduino端口，使用模拟模式")
        arduino_controller = None

# Flask路由
@app.route('/')
def index():
    """返回控制界面"""
    return send_file('gesture_control.html')

@app.route('/api/status')
def get_status():
    """获取系统状态"""
    return jsonify({
        'connected': arduino_controller is not None,
        'camera_running': camera_running,
        'current_gesture': current_gesture,
        'accuracy': current_accuracy,
        'fps': current_fps
    })

@app.route('/api/gesture', methods=['POST'])
def send_gesture():
    """发送手势命令到Arduino"""
    data = request.get_json()
    gesture = data.get('gesture', '')
    
    if arduino_controller:
        if gesture == '6R':
            arduino_controller.send_gesture(6, mode='rotate')
        else:
            try:
                gesture_id = int(gesture)
                arduino_controller.send_gesture(gesture_id)
            except ValueError:
                return jsonify({'success': False, 'error': '无效的手势'}), 400
        
        return jsonify({'success': True, 'gesture': gesture})
    else:
        print(f"模拟发送手势: {gesture}")
        return jsonify({'success': True, 'gesture': gesture, 'simulated': True})

@app.route('/api/camera/start', methods=['POST'])
def start_camera_api():
    """启动摄像头"""
    global camera_thread, camera_running
    
    if not camera_running:
        camera_running = True
        camera_thread = threading.Thread(target=camera_recognition_loop)
        camera_thread.start()
        return jsonify({'success': True, 'message': '摄像头已启动'})
    else:
        return jsonify({'success': False, 'message': '摄像头已在运行'})

@app.route('/api/camera/stop', methods=['POST'])
def stop_camera_api():
    """停止摄像头"""
    global camera_running
    
    camera_running = False
    return jsonify({'success': True, 'message': '摄像头已停止'})

@app.route('/api/camera/feed')
def camera_feed():
    """视频流端点"""
    def generate():
        cap = cv2.VideoCapture(0)
        
        while camera_running:
            ret, frame = cap.read()
            if not ret:
                continue
            
            # 镜像翻转
            frame = cv2.flip(frame, 1)
            
            # 识别手势
            if gesture_recognizer:
                gesture_id, confidence, landmarks = gesture_recognizer.recognize_gesture(frame)
                
                if gesture_id is not None and gesture_id != -1:
                    # 更新全局状态
                    global current_gesture, current_accuracy
                    current_gesture = str(gesture_id)
                    current_accuracy = confidence
                    
                    # 在画面上显示
                    cv2.putText(frame, f"Gesture: {gesture_id} ({confidence:.2f})", 
                               (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # 编码为JPEG
            ret, buffer = cv2.imencode('.jpg', frame)
            frame = buffer.tobytes()
            
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
        
        cap.release()
    
    return Response(generate(),
                   mimetype='multipart/x-mixed-replace; boundary=frame')

def camera_recognition_loop():
    """摄像头识别循环"""
    global camera_running, current_fps, current_gesture, current_accuracy
    
    cap = cv2.VideoCapture(0)
    prev_time = time.time()
    last_gesture = -1
    six_mode = "normal"  # 默认数字6模式
    
    print("📷 摄像头识别已启动")
    
    while camera_running:
        ret, frame = cap.read()
        if not ret:
            continue
        
        # 镜像翻转
        frame = cv2.flip(frame, 1)
        
        # 识别手势
        gesture_id, confidence, landmarks = gesture_recognizer.recognize_gesture(frame)
        
        # 计算FPS
        curr_time = time.time()
        current_fps = 1 / (curr_time - prev_time)
        prev_time = curr_time
        
        if gesture_id is not None and gesture_id != -1:
            current_gesture = str(gesture_id)
            current_accuracy = confidence
            
            # 发送到Arduino（避免重复）
            if gesture_id != last_gesture and arduino_controller:
                if gesture_id == 6:
                    arduino_controller.send_gesture(gesture_id, six_mode)
                else:
                    arduino_controller.send_gesture(gesture_id)
                last_gesture = gesture_id
                
                # 广播到WebSocket客户端
                broadcast_message({
                    'type': 'gesture',
                    'gesture': str(gesture_id),
                    'confidence': confidence
                })
        
        # 显示调试窗口（可选）
        if False:  # 设置为True以显示调试窗口
            cv2.putText(frame, f"FPS: {current_fps:.1f}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(frame, f"Gesture: {current_gesture}", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.imshow('Hand Gesture Recognition', frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                camera_running = False
            elif key == ord('6'):
                six_mode = "normal"
                print("数字6模式: 普通")
            elif key == ord('r'):
                six_mode = "rotate"
                print("数字6模式: 旋转")
        
        time.sleep(0.03)  # 约30 FPS
    
    cap.release()
    cv2.destroyAllWindows()
    print("📷 摄像头识别已停止")

# WebSocket服务器
async def websocket_handler(websocket, path):
    """处理WebSocket连接"""
    connected_clients.add(websocket)
    print(f"新客户端连接: {websocket.remote_address}")
    
    try:
        # 发送初始状态
        await websocket.send(json.dumps({
            'type': 'status',
            'status': '已连接',
            'fps': current_fps
        }))
        
        # 接收和处理消息
        async for message in websocket:
            data = json.loads(message)
            
            if data['type'] == 'gesture':
                # 处理手势命令
                gesture = data['gesture']
                if arduino_controller:
                    if gesture == '6R':
                        arduino_controller.send_gesture(6, mode='rotate')
                    else:
                        arduino_controller.send_gesture(int(gesture))
                
                # 广播给所有客户端
                await broadcast_async({
                    'type': 'gesture',
                    'gesture': gesture,
                    'confidence': 1.0
                })
                
            elif data['type'] == 'mode':
                # 切换模式
                mode = data['mode']
                print(f"切换到{mode}模式")
                
            elif data['type'] == 'camera':
                # 控制摄像头
                action = data['action']
                if action == 'start':
                    start_camera_api()
                elif action == 'stop':
                    stop_camera_api()
    
    except websockets.exceptions.ConnectionClosed:
        pass
    finally:
        connected_clients.remove(websocket)
        print(f"客户端断开: {websocket.remote_address}")

def broadcast_message(message):
    """广播消息到所有WebSocket客户端"""
    if connected_clients:
        asyncio.run(broadcast_async(message))

async def broadcast_async(message):
    """异步广播消息"""
    if connected_clients:
        await asyncio.gather(
            *[client.send(json.dumps(message)) for client in connected_clients],
            return_exceptions=True
        )

def start_websocket_server():
    """启动WebSocket服务器"""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    start_server = websockets.serve(websocket_handler, 'localhost', 8765)
    loop.run_until_complete(start_server)
    print("🔌 WebSocket服务器已启动 (ws://localhost:8765)")
    loop.run_forever()

# 训练数据收集
class TrainingDataCollector:
    """收集训练数据以提升识别准确度"""
    
    def __init__(self):
        self.data_dir = "training_data"
        os.makedirs(self.data_dir, exist_ok=True)
        self.samples = []
        
    def collect_sample(self, frame, gesture_label):
        """收集一个训练样本"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{self.data_dir}/gesture_{gesture_label}_{timestamp}.jpg"
        cv2.imwrite(filename, frame)
        
        self.samples.append({
            'filename': filename,
            'label': gesture_label,
            'timestamp': timestamp
        })
        
        print(f"✅ 收集样本: 手势{gesture_label}")
        
    def save_metadata(self):
        """保存元数据"""
        with open(f"{self.data_dir}/metadata.json", 'w') as f:
            json.dump(self.samples, f, indent=2)
        print(f"💾 已保存{len(self.samples)}个训练样本")

# 主函数
def main():
    """启动服务器"""
    print("🚀 启动手势控制系统...")
    
    # 初始化组件
    init_components()
    
    # 启动WebSocket服务器线程
    ws_thread = threading.Thread(target=start_websocket_server)
    ws_thread.daemon = True
    ws_thread.start()
    
    # 启动Flask服务器
    print("🌐 Web服务器已启动 (http://localhost:8080)")
    print("📱 请在浏览器中访问: http://localhost:8080")
    print("\n功能说明:")
    print("  - 点击数字按钮发送手势命令")
    print("  - 点击'6'显示数字6手势")
    print("  - 点击'6️⃣'显示数字6并快速旋转手腕")
    print("  - 点击'启动摄像头'开始实时手势识别")
    print("\n按 Ctrl+C 退出系统\n")
    
    try:
        app.run(host='0.0.0.0', port=8080, debug=False)
    except KeyboardInterrupt:
        print("\n👋 系统关闭中...")
        if arduino_controller:
            arduino_controller.close()
        camera_running = False
        print("✅ 系统已安全关闭")

if __name__ == "__main__":
    main()
