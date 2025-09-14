#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
面部检测和追踪模块
使用MediaPipe实现实时面部检测
"""

import cv2
import numpy as np
try:
    import mediapipe as mp  # 可选依赖；若不可用将自动回退
except Exception:
    mp = None
import time
from threading import Thread, Event
import queue

class FaceTracker:
    def __init__(self, camera_id=0):
        """
        初始化面部追踪器
        Args:
            camera_id: 摄像头ID，默认0
        """
        self.camera_id = camera_id
        self.cap = None
        self.running = Event()
        
        # 初始化面部检测器（优先MediaPipe，不可用则回退Haar Cascade）
        self.use_mediapipe = mp is not None
        if self.use_mediapipe:
            self.mp_face_detection = mp.solutions.face_detection
            self.mp_drawing = mp.solutions.drawing_utils
            self.face_detection = self.mp_face_detection.FaceDetection(
                model_selection=0, min_detection_confidence=0.5)
        else:
            cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            self.cascade = cv2.CascadeClassifier(cascade_path)
        
        # 面部位置信息队列
        self.face_position_queue = queue.Queue(maxsize=10)
        
        # 图像尺寸
        self.frame_width = 640
        self.frame_height = 480
        
        # 面部追踪状态
        self.face_detected = False
        self.face_center = (0, 0)
        self.face_size = 0
        
        # 平滑滤波参数
        self.alpha = 0.7  # 平滑系数
        self.prev_center = (320, 240)  # 上一次的面部中心位置
        
        print("面部追踪器初始化完成")

    def start_camera(self):
        """
        启动摄像头
        """
        try:
            self.cap = cv2.VideoCapture(self.camera_id)
            if not self.cap.isOpened():
                raise Exception("无法打开摄像头")
            
            # 设置摄像头参数
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.frame_width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.frame_height)
            self.cap.set(cv2.CAP_PROP_FPS, 30)
            
            # 获取实际的摄像头分辨率
            self.frame_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            self.frame_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            print(f"摄像头启动成功，分辨率: {self.frame_width}x{self.frame_height}")
            return True
            
        except Exception as e:
            print(f"摄像头启动失败: {e}")
            return False

    def detect_faces(self, frame):
        """
        检测图像中的面部
        Args:
            frame: 输入图像
        Returns:
            tuple: (是否检测到面部, 面部中心坐标, 面部大小)
        """
        if self.use_mediapipe:
            # 使用MediaPipe检测
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.face_detection.process(rgb_frame)
            if results.detections:
                detection = results.detections[0]
                bboxC = detection.location_data.relative_bounding_box
                h, w, _ = frame.shape
                face_center_x = int((bboxC.xmin + bboxC.width / 2) * w)
                face_center_y = int((bboxC.ymin + bboxC.height / 2) * h)
                face_width = int(bboxC.width * w)
                face_height = int(bboxC.height * h)
                face_size = max(face_width, face_height)
                cv2.rectangle(frame,
                              (int(bboxC.xmin * w), int(bboxC.ymin * h)),
                              (int((bboxC.xmin + bboxC.width) * w),
                               int((bboxC.ymin + bboxC.height) * h)),
                              (0, 255, 0), 2)
                cv2.circle(frame, (face_center_x, face_center_y), 5, (0, 0, 255), -1)
                cv2.line(frame, (w//2, 0), (w//2, h), (255, 0, 0), 1)
                cv2.line(frame, (0, h//2), (w, h//2), (255, 0, 0), 1)
                return True, (face_center_x, face_center_y), face_size
            return False, (0, 0), 0
        else:
            # 使用Haar级联检测
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(60, 60))
            if len(faces) > 0:
                (x, y, w, h) = max(faces, key=lambda r: r[2] * r[3])
                face_center_x = x + w // 2
                face_center_y = y + h // 2
                face_size = max(w, h)
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                cv2.circle(frame, (face_center_x, face_center_y), 5, (0, 0, 255), -1)
                cv2.line(frame, (self.frame_width // 2, 0), (self.frame_width // 2, self.frame_height), (255, 0, 0), 1)
                cv2.line(frame, (0, self.frame_height // 2), (self.frame_width, self.frame_height // 2), (255, 0, 0), 1)
                return True, (face_center_x, face_center_y), face_size
            return False, (0, 0), 0

    def smooth_position(self, new_center):
        """
        平滑面部位置，减少抖动
        Args:
            new_center: 新的面部中心位置
        Returns:
            tuple: 平滑后的位置
        """
        smooth_x = int(self.alpha * new_center[0] + (1 - self.alpha) * self.prev_center[0])
        smooth_y = int(self.alpha * new_center[1] + (1 - self.alpha) * self.prev_center[1])
        
        self.prev_center = (smooth_x, smooth_y)
        return (smooth_x, smooth_y)

    def calculate_servo_angles(self, face_center):
        """
        根据面部位置计算舵机角度
        Args:
            face_center: 面部中心坐标 (x, y)
        Returns:
            dict: 各舵机的目标角度
        """
        center_x = self.frame_width // 2
        center_y = self.frame_height // 2
        
        # 计算面部相对于屏幕中心的偏移
        offset_x = face_center[0] - center_x
        offset_y = face_center[1] - center_y
        
        # 将像素偏移转换为角度（调节灵敏度）
        # 水平方向控制底座旋转
        base_angle = -offset_x * 0.15  # 负号用于反转方向
        base_angle = max(-45, min(45, base_angle))  # 限制角度范围
        
        # 垂直方向控制肩关节俯仰
        shoulder_angle = -offset_y * 0.1
        shoulder_angle = max(-30, min(30, shoulder_angle))  # 限制角度范围
        
        return {
            'base': base_angle,
            'shoulder': shoulder_angle,
            'elbow': 90,  # 保持第三个机械臂90度
            'wrist_pitch': 0,
            'wrist_roll': 0,
            'gripper': 0
        }

    def start_tracking(self, display=True):
        """
        开始面部追踪线程
        Args:
            display: 是否显示图像窗口
        """
        if not self.start_camera():
            return False
        
        self.running.set()
        
        def tracking_loop():
            while self.running.is_set():
                ret, frame = self.cap.read()
                if not ret:
                    print("无法读取摄像头画面")
                    break
                
                # 水平翻转图像（镜像效果）
                frame = cv2.flip(frame, 1)
                
                # 检测面部
                face_detected, face_center, face_size = self.detect_faces(frame)
                
                if face_detected:
                    # 平滑位置
                    smooth_center = self.smooth_position(face_center)
                    
                    # 计算舵机角度
                    servo_angles = self.calculate_servo_angles(smooth_center)
                    
                    # 将位置信息放入队列
                    if not self.face_position_queue.full():
                        self.face_position_queue.put({
                            'detected': True,
                            'center': smooth_center,
                            'size': face_size,
                            'servo_angles': servo_angles,
                            'timestamp': time.time()
                        })
                    
                    # 更新状态
                    self.face_detected = True
                    self.face_center = smooth_center
                    self.face_size = face_size
                    
                    # 在图像上显示信息
                    cv2.putText(frame, f"Face: {smooth_center}", (10, 30), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    cv2.putText(frame, f"Base: {servo_angles['base']:.1f}°", (10, 60), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
                    cv2.putText(frame, f"Shoulder: {servo_angles['shoulder']:.1f}°", (10, 90), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
                else:
                    self.face_detected = False
                    # 没有检测到面部时，放入默认位置
                    if not self.face_position_queue.full():
                        self.face_position_queue.put({
                            'detected': False,
                            'center': (self.frame_width//2, self.frame_height//2),
                            'size': 0,
                            'servo_angles': {'base': 0, 'shoulder': 0, 'elbow': 90, 
                                           'wrist_pitch': 0, 'wrist_roll': 0, 'gripper': 0},
                            'timestamp': time.time()
                        })
                    
                    cv2.putText(frame, "No Face Detected", (10, 30), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                
                # 显示画面
                if display:
                    cv2.imshow('Face Tracking', frame)
                    if cv2.waitKey(1) & 0xFF == ord('q'):
                        break
        
        # 启动追踪线程
        self.tracking_thread = Thread(target=tracking_loop)
        self.tracking_thread.daemon = True
        self.tracking_thread.start()
        
        print("面部追踪已启动")
        return True

    def get_face_position(self):
        """
        获取最新的面部位置信息
        Returns:
            dict: 面部位置信息，如果队列为空返回None
        """
        try:
            return self.face_position_queue.get_nowait()
        except queue.Empty:
            return None

    def stop_tracking(self):
        """
        停止面部追踪
        """
        self.running.clear()
        
        if hasattr(self, 'tracking_thread'):
            self.tracking_thread.join(timeout=2)
        
        if self.cap:
            self.cap.release()
        
        cv2.destroyAllWindows()
        print("面部追踪已停止")

if __name__ == "__main__":
    # 测试代码
    tracker = FaceTracker()
    
    try:
        tracker.start_tracking(display=True)
        
        # 运行30秒测试
        start_time = time.time()
        while time.time() - start_time < 30:
            face_info = tracker.get_face_position()
            if face_info:
                print(f"面部信息: {face_info}")
            time.sleep(0.1)
            
    except KeyboardInterrupt:
        print("程序被用户中断")
    finally:
        tracker.stop_tracking()