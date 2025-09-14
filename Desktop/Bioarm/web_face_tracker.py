#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Web人脸跟踪系统
带Web UI界面，可在浏览器中查看
包含夹子控制功能
"""

import time
import serial
import cv2
import numpy as np
from flask import Flask, render_template, Response, jsonify
from flask_cors import CORS
import threading
from face_tracker import FaceTracker, PIDController
import signal
import sys
import io

app = Flask(__name__)
CORS(app)

class WebFaceTracker:
    """Web人脸跟踪系统"""
    
    def __init__(self, servo_port='/dev/ttyAMA0', baudrate=115200):
        """初始化系统"""
        # 舵机控制
        self.servo_port = servo_port
        self.baudrate = baudrate
        self.serial = None
        
        # 舵机当前位置
        self.pan_position = 1500    # ID=0 水平
        self.tilt_position = 2000   # ID=1 垂直（初始90度）
        self.arm_position = 2000    # ID=2 第三个舵机（手臂，初始90度）
        self.gripper_position = 1500 # ID=3 夹子
        
        # 舵机限位
        self.pan_min, self.pan_max = 1000, 2000
        self.tilt_min, self.tilt_max = 1000, 2000
        self.arm_min, self.arm_max = 1000, 2000
        self.gripper_open = 1000   # 夹子打开
        self.gripper_close = 2000  # 夹子关闭
        
        # 人脸跟踪器（使用更低分辨率以提高速度）
        self.face_tracker = FaceTracker(resolution=(320, 240))
        self.face_tracker.show_preview = False
        
        # 控制标志
        self.running = False
        self.tracking_enabled = False
        self.face_locked = False  # 是否锁定到人脸
        self.last_grip_time = 0   # 上次夹取时间
        
        # 视频流
        self.current_frame = None
        self.frame_lock = threading.Lock()
        
        # 状态信息（确保使用Python原生类型）
        self.status = {
            'tracking': False,
            'face_detected': False,
            'servo_positions': {
                'pan': int(1500),
                'tilt': int(2000),
                'arm': int(2000),
                'gripper': int(1500)
            },
            'face_position': None
        }
    
    def connect_servo(self):
        """连接舵机"""
        try:
            if self.serial:
                self.serial.close()
            self.serial = serial.Serial(self.servo_port, self.baudrate, timeout=1)
            time.sleep(0.5)
            print(f"✅ 舵机连接成功")
            self.initialize_servos()
            return True
        except Exception as e:
            print(f"❌ 舵机连接失败: {e}")
            return False
    
    def initialize_servos(self):
        """初始化所有舵机"""
        print("初始化舵机...")
        
        # 恢复所有舵机扭力
        for i in range(4):
            self.send_command(f"#{i:03d}PULR!")
        time.sleep(0.5)
        
        # 初始位置
        print("移动到初始位置...")
        self.move_servo(0, 1500, 1500)  # 水平中位
        self.move_servo(1, 2000, 1500)  # 垂直90度
        self.move_servo(2, 2000, 1500)  # 第三个舵机90度弯曲
        self.move_servo(3, self.gripper_open, 1000)  # 夹子打开
        time.sleep(2)
        
        # 更新位置
        self.pan_position = 1500
        self.tilt_position = 2000
        self.arm_position = 2000
        self.gripper_position = self.gripper_open
        
        # 更新状态（使用Python原生类型）
        self.status['servo_positions']['pan'] = int(self.pan_position)
        self.status['servo_positions']['tilt'] = int(self.tilt_position)
        self.status['servo_positions']['arm'] = int(self.arm_position)
        self.status['servo_positions']['gripper'] = int(self.gripper_position)
        
        print("✅ 舵机初始化完成")
    
    def send_command(self, command):
        """发送舵机命令"""
        if not self.serial:
            return False
        try:
            self.serial.write(command.encode('ascii'))
            time.sleep(0.01)  # 减少延迟
            return True
        except:
            return False
    
    def move_servo(self, servo_id, position, time_ms=100):
        """移动舵机"""
        position = int(position)
        command = f"#{servo_id:03d}P{position:04d}T{time_ms:04d}!"
        return self.send_command(command)
    
    def grip_action(self):
        """执行夹取动作"""
        current_time = time.time()
        # 防止频繁夹取
        if current_time - self.last_grip_time < 2:
            return
        
        self.last_grip_time = current_time
        
        # 快速夹取动作
        print("🤏 执行夹取动作")
        self.move_servo(3, self.gripper_close, 200)  # 快速夹
        time.sleep(0.3)
        self.move_servo(3, self.gripper_open, 200)   # 快速开
        self.gripper_position = self.gripper_open
        
        # 更新状态（使用Python原生类型）
        self.status['servo_positions']['gripper'] = int(self.gripper_position)
    
    def tracking_callback(self, angles):
        """人脸跟踪回调"""
        if not self.tracking_enabled:
            return
        
        angle_x, angle_y = angles
        
        # 死区判断
        if abs(angle_x) < 0.05 and abs(angle_y) < 0.05:
            # 人脸已对准，执行夹取
            if not self.face_locked:
                self.face_locked = True
                threading.Thread(target=self.grip_action).start()
            return
        else:
            self.face_locked = False
        
        # 修正镜像问题 - 水平方向取反
        # 人脸在右边时，舵机向右转（改为正向）
        self.pan_position = np.clip(self.pan_position + angle_x * 60, self.pan_min, self.pan_max)
        self.tilt_position = np.clip(self.tilt_position + angle_y * 40, self.tilt_min, self.tilt_max)
        
        # 移动舵机（更快响应）
        self.move_servo(0, int(self.pan_position), 50)
        self.move_servo(1, int(self.tilt_position), 50)
        
        # 更新状态（转换为Python原生int类型）
        self.status['servo_positions']['pan'] = int(self.pan_position)
        self.status['servo_positions']['tilt'] = int(self.tilt_position)
    
    def tracking_loop(self):
        """主跟踪循环"""
        print("✅ 开始跟踪循环")
        
        while self.running:
            try:
                ret, frame = self.face_tracker.cap.read()
                if not ret:
                    continue
                
                # 处理帧
                angles = self.face_tracker.process_frame(frame)
                
                # 绘制UI信息
                self.draw_ui(frame)
                
                # 更新当前帧
                with self.frame_lock:
                    self.current_frame = frame.copy()
                
                # 更新状态
                self.status['face_detected'] = angles is not None
                if angles:
                    self.tracking_callback(angles)
                    # 转换face_center为Python原生类型
                    if self.face_tracker.face_center:
                        self.status['face_position'] = [int(self.face_tracker.face_center[0]), 
                                                       int(self.face_tracker.face_center[1])]
                    else:
                        self.status['face_position'] = None
                else:
                    self.face_locked = False
                    self.status['face_position'] = None
                
                time.sleep(0.01)  # 减少延迟，提高帧率
                
            except Exception as e:
                print(f"跟踪错误: {e}")
                continue
    
    def draw_ui(self, frame):
        """在画面上绘制UI信息"""
        # 绘制状态栏背景
        cv2.rectangle(frame, (0, 0), (frame.shape[1], 80), (0, 0, 0), -1)
        
        # 状态文字
        status_text = "🟢 跟踪中" if self.tracking_enabled else "🔴 待机"
        cv2.putText(frame, status_text, (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0) if self.tracking_enabled else (0, 0, 255), 2)
        
        # 舵机位置
        servo_text = f"Pan:{int(self.pan_position)} Tilt:{int(self.tilt_position)} Arm:{int(self.arm_position)}"
        cv2.putText(frame, servo_text, (10, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        
        # 人脸检测状态
        if self.face_tracker.face_center:
            face_text = f"Face: {self.face_tracker.face_center}"
            cv2.putText(frame, face_text, (300, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 1)
            
            # 如果锁定，显示准心
            if self.face_locked:
                cx, cy = self.face_tracker.face_center
                cv2.circle(frame, (cx, cy), 30, (0, 255, 0), 3)
                cv2.putText(frame, "LOCKED", (cx-30, cy-40), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    
    def get_frame(self):
        """获取当前帧（用于视频流）"""
        with self.frame_lock:
            if self.current_frame is None:
                # 创建默认画面
                frame = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(frame, "Waiting for camera...", (200, 240),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            else:
                frame = self.current_frame.copy()
        
        # 编码为JPEG（降低质量以提高速度）
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 70]  # 质量70%，更快
        ret, jpeg = cv2.imencode('.jpg', frame, encode_param)
        return jpeg.tobytes()
    
    def start(self):
        """启动系统"""
        if not self.face_tracker.start_camera():
            return False
        
        if not self.connect_servo():
            self.face_tracker.stop_camera()
            return False
        
        self.running = True
        self.tracking_enabled = True
        
        # 启动跟踪线程
        self.tracking_thread = threading.Thread(target=self.tracking_loop)
        self.tracking_thread.start()
        
        return True
    
    def stop(self):
        """停止系统"""
        print("正在停止系统...")
        self.running = False
        self.tracking_enabled = False
        
        if hasattr(self, 'tracking_thread'):
            self.tracking_thread.join()
        
        # 舵机复位
        if self.serial:
            self.move_servo(0, 1500, 1000)
            self.move_servo(1, 2000, 1000)
            self.move_servo(2, 2000, 1000)
            self.move_servo(3, self.gripper_open, 1000)
            time.sleep(1.5)
            
            for i in range(4):
                self.send_command(f"#{i:03d}PULK!")
            
            self.serial.close()
        
        self.face_tracker.stop_camera()
        print("✅ 系统已停止")

# 全局追踪器实例
tracker = WebFaceTracker()

@app.route('/')
def index():
    """主页"""
    return render_template('index.html')

@app.route('/video_feed')
def video_feed():
    """视频流"""
    def generate():
        while True:
            frame = tracker.get_frame()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
            time.sleep(0.01)  # 减少延迟，提高帧率到100fps
    
    return Response(generate(),
                   mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/status')
def status():
    """获取状态"""
    return jsonify(tracker.status)

@app.route('/start_tracking')
def start_tracking():
    """开始跟踪"""
    if not tracker.running:
        if tracker.start():
            return jsonify({'success': True, 'message': '跟踪已启动'})
        else:
            return jsonify({'success': False, 'message': '启动失败'})
    return jsonify({'success': True, 'message': '已在运行'})

@app.route('/stop_tracking')
def stop_tracking():
    """停止跟踪"""
    tracker.stop()
    return jsonify({'success': True, 'message': '跟踪已停止'})

@app.route('/toggle_tracking')
def toggle_tracking():
    """切换跟踪状态"""
    tracker.tracking_enabled = not tracker.tracking_enabled
    return jsonify({'success': True, 'enabled': tracker.tracking_enabled})

@app.route('/grip')
def grip():
    """手动夹取"""
    threading.Thread(target=tracker.grip_action).start()
    return jsonify({'success': True})

def signal_handler(sig, frame):
    """信号处理"""
    print("\n收到退出信号...")
    tracker.stop()
    sys.exit(0)

if __name__ == '__main__':
    signal.signal(signal.SIGINT, signal_handler)
    
    print("=== Web人脸跟踪系统 ===")
    print("启动Web服务器...")
    print("\n📱 请在浏览器中访问:")
    print("   http://树莓派IP:5000")
    print("   例如: http://192.168.1.100:5000")
    print("\n按 Ctrl+C 退出")
    
    # 启动系统
    if tracker.start():
        print("✅ 系统启动成功")
        # 启动Flask服务器
        app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
    else:
        print("❌ 系统启动失败")
