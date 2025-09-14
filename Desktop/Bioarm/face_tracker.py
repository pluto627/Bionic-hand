#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
人脸检测和追踪模块
使用OpenCV进行人脸检测，计算人脸位置并生成舵机控制信号
"""

import cv2
import numpy as np
import time
from typing import Optional, Tuple, List
from threading import Thread, Lock
import os

class FaceTracker:
    """人脸追踪器"""
    
    def __init__(self, camera_index: int = 0, resolution: Tuple[int, int] = (640, 480)):
        """
        初始化人脸追踪器
        :param camera_index: 摄像头索引
        :param resolution: 摄像头分辨率
        """
        self.camera_index = camera_index
        self.resolution = resolution
        self.cap = None
        self.face_cascade = None
        self.eye_cascade = None
        
        # 人脸位置信息
        self.face_center = None
        self.face_size = None
        self.face_lock = Lock()
        
        # 追踪参数
        self.tracking_enabled = False
        self.show_preview = True
        
        # PID控制参数
        self.pid_x = PIDController(kp=0.3, ki=0.01, kd=0.05)
        self.pid_y = PIDController(kp=0.3, ki=0.01, kd=0.05)
        
        # 初始化级联分类器
        self._init_cascade_classifiers()
        
    def _init_cascade_classifiers(self):
        """初始化Haar级联分类器"""
        # OpenCV自带的级联分类器路径
        try:
            cascade_path = cv2.data.haarcascades
        except AttributeError:
            # 对于较新版本的OpenCV，使用不同的路径
            cascade_path = os.path.join(os.path.dirname(cv2.__file__), 'data', 'haarcascades')
        
        face_cascade_path = os.path.join(cascade_path, 'haarcascade_frontalface_default.xml')
        eye_cascade_path = os.path.join(cascade_path, 'haarcascade_eye.xml')
        
        # 如果系统路径不存在，尝试使用本地文件
        if not os.path.exists(face_cascade_path):
            face_cascade_path = 'haarcascade_frontalface_default.xml'
            eye_cascade_path = 'haarcascade_eye.xml'
            
            # 如果本地也不存在，下载文件
            if not os.path.exists(face_cascade_path):
                print("正在下载Haar级联分类器文件...")
                import urllib.request
                base_url = "https://raw.githubusercontent.com/opencv/opencv/master/data/haarcascades/"
                urllib.request.urlretrieve(
                    base_url + "haarcascade_frontalface_default.xml",
                    "haarcascade_frontalface_default.xml"
                )
                urllib.request.urlretrieve(
                    base_url + "haarcascade_eye.xml",
                    "haarcascade_eye.xml"
                )
        
        # 确保使用本地文件
        face_cascade_path = 'haarcascade_frontalface_default.xml'
        eye_cascade_path = 'haarcascade_eye.xml'
                
        self.face_cascade = cv2.CascadeClassifier(face_cascade_path)
        self.eye_cascade = cv2.CascadeClassifier(eye_cascade_path)
        
        if self.face_cascade.empty():
            raise Exception("无法加载人脸级联分类器")
            
    def start_camera(self) -> bool:
        """启动摄像头"""
        try:
            # 尝试使用不同的摄像头接口
            # 首先尝试使用V4L2
            self.cap = cv2.VideoCapture(self.camera_index, cv2.CAP_V4L2)
            
            if not self.cap.isOpened():
                # 如果V4L2失败，尝试默认接口
                self.cap = cv2.VideoCapture(self.camera_index)
                
            if not self.cap.isOpened():
                print("无法打开摄像头")
                return False
                
            # 设置摄像头分辨率
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.resolution[0])
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resolution[1])
            
            # 设置摄像头缓冲区大小为1，减少延迟
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            
            print(f"摄像头启动成功，分辨率: {self.resolution}")
            return True
            
        except Exception as e:
            print(f"启动摄像头失败: {e}")
            return False
            
    def stop_camera(self):
        """停止摄像头"""
        if self.cap:
            self.cap.release()
            cv2.destroyAllWindows()
            
    def detect_faces(self, frame: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """
        检测图像中的人脸
        :param frame: 输入图像
        :return: 人脸位置列表 [(x, y, w, h), ...]
        """
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # 使用直方图均衡化改善检测效果
        gray = cv2.equalizeHist(gray)
        
        # 检测人脸 - 优化参数提高速度
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,   # 增大步长，提高速度
            minNeighbors=3,    # 减少邻居要求
            minSize=(30, 30),  # 适中的最小尺寸
            flags=cv2.CASCADE_SCALE_IMAGE
        )
        
        return faces
        
    def select_main_face(self, faces: List[Tuple[int, int, int, int]]) -> Optional[Tuple[int, int, int, int]]:
        """
        选择主要人脸（最大的人脸）
        :param faces: 人脸列表
        :return: 主要人脸位置
        """
        if len(faces) == 0:
            return None
            
        # 选择最大的人脸
        main_face = max(faces, key=lambda f: f[2] * f[3])
        return main_face
        
    def calculate_face_center(self, face: Tuple[int, int, int, int]) -> Tuple[int, int]:
        """
        计算人脸中心位置
        :param face: 人脸位置 (x, y, w, h)
        :return: 中心位置 (cx, cy)
        """
        x, y, w, h = face
        cx = x + w // 2
        cy = y + h // 2
        return (cx, cy)
        
    def calculate_servo_angles(self, face_center: Tuple[int, int], 
                             frame_size: Tuple[int, int]) -> Tuple[float, float]:
        """
        根据人脸位置计算舵机角度
        :param face_center: 人脸中心位置
        :param frame_size: 图像尺寸
        :return: (水平角度偏移, 垂直角度偏移)
        """
        width, height = frame_size
        cx, cy = face_center
        
        # 计算偏移量（归一化到-1到1）
        offset_x = (cx - width / 2) / (width / 2)
        offset_y = (cy - height / 2) / (height / 2)
        
        # 使用PID控制器计算角度调整量
        angle_x = self.pid_x.update(offset_x)
        angle_y = self.pid_y.update(offset_y)
        
        # 限制角度范围
        angle_x = np.clip(angle_x, -30, 30)
        angle_y = np.clip(angle_y, -30, 30)
        
        return (angle_x, angle_y)
        
    def process_frame(self, frame: np.ndarray) -> Optional[Tuple[float, float]]:
        """
        处理单帧图像
        :param frame: 输入图像
        :return: 舵机角度调整量 (angle_x, angle_y)
        """
        # 检测人脸
        faces = self.detect_faces(frame)
        
        # 选择主要人脸
        main_face = self.select_main_face(faces)
        
        if main_face is not None:
            # 计算人脸中心
            face_center = self.calculate_face_center(main_face)
            
            # 更新人脸信息
            with self.face_lock:
                self.face_center = face_center
                self.face_size = (main_face[2], main_face[3])
                
            # 计算舵机角度
            frame_size = (frame.shape[1], frame.shape[0])
            angles = self.calculate_servo_angles(face_center, frame_size)
            
            # 绘制检测结果
            if self.show_preview:
                self._draw_detection(frame, main_face, face_center)
                
            return angles
        else:
            # 没有检测到人脸
            with self.face_lock:
                self.face_center = None
                self.face_size = None
                
            return None
            
    def _draw_detection(self, frame: np.ndarray, face: Tuple[int, int, int, int], 
                       center: Tuple[int, int]):
        """绘制检测结果"""
        x, y, w, h = face
        
        # 绘制人脸框
        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
        
        # 绘制中心点
        cv2.circle(frame, center, 5, (0, 0, 255), -1)
        
        # 绘制十字准线
        cv2.line(frame, (center[0] - 20, center[1]), 
                (center[0] + 20, center[1]), (0, 0, 255), 2)
        cv2.line(frame, (center[0], center[1] - 20), 
                (center[0], center[1] + 20), (0, 0, 255), 2)
                
        # 绘制图像中心
        img_center = (frame.shape[1] // 2, frame.shape[0] // 2)
        cv2.circle(frame, img_center, 3, (255, 0, 0), -1)
        
        # 绘制连接线
        cv2.line(frame, center, img_center, (255, 255, 0), 1)
        
    def tracking_loop(self, callback=None):
        """
        追踪循环
        :param callback: 回调函数，接收角度调整量 (angle_x, angle_y)
        """
        if not self.cap or not self.cap.isOpened():
            print("摄像头未启动")
            return
            
        self.tracking_enabled = True
        frame_count = 0
        fps_time = time.time()
        
        while self.tracking_enabled:
            ret, frame = self.cap.read()
            if not ret:
                print("无法读取摄像头画面")
                break
                
            # 处理帧
            angles = self.process_frame(frame)
            
            # 调用回调函数
            if callback and angles:
                callback(angles)
                
            # 显示预览
            if self.show_preview:
                # 计算FPS
                frame_count += 1
                if frame_count % 30 == 0:
                    current_time = time.time()
                    fps = 30 / (current_time - fps_time)
                    fps_time = current_time
                    
                    # 显示FPS
                    cv2.putText(frame, f"FPS: {fps:.1f}", (10, 30),
                              cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    
                # 显示状态信息
                if self.face_center:
                    cv2.putText(frame, f"Face: {self.face_center}", (10, 60),
                              cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
                    if angles:
                        cv2.putText(frame, f"Angles: ({angles[0]:.1f}, {angles[1]:.1f})", 
                                  (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
                else:
                    cv2.putText(frame, "No face detected", (10, 60),
                              cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
            
            # 添加调试输出（不显示预览时也能看到状态）
            if frame_count % 30 == 0:  # 每30帧输出一次
                if self.face_center:
                    print(f"检测到人脸: 位置={self.face_center}, 角度调整={angles if angles else '无'}")
                else:
                    print("未检测到人脸")
                    
                cv2.imshow('Face Tracking', frame)
                
                # 按'q'退出
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
                    
        self.tracking_enabled = False
        
    def stop_tracking(self):
        """停止追踪"""
        self.tracking_enabled = False


class PIDController:
    """PID控制器"""
    
    def __init__(self, kp: float = 1.0, ki: float = 0.0, kd: float = 0.0):
        """
        初始化PID控制器
        :param kp: 比例系数
        :param ki: 积分系数
        :param kd: 微分系数
        """
        self.kp = kp
        self.ki = ki
        self.kd = kd
        
        self.last_error = 0
        self.integral = 0
        self.last_time = time.time()
        
    def update(self, error: float) -> float:
        """
        更新PID控制器
        :param error: 当前误差
        :return: 控制输出
        """
        current_time = time.time()
        dt = current_time - self.last_time
        
        if dt <= 0:
            dt = 0.001
            
        # 计算PID各项
        p_term = self.kp * error
        
        self.integral += error * dt
        i_term = self.ki * self.integral
        
        derivative = (error - self.last_error) / dt
        d_term = self.kd * derivative
        
        # 更新状态
        self.last_error = error
        self.last_time = current_time
        
        # 计算输出
        output = p_term + i_term + d_term
        
        return output
        
    def reset(self):
        """重置PID控制器"""
        self.last_error = 0
        self.integral = 0
        self.last_time = time.time()


if __name__ == "__main__":
    # 测试代码
    tracker = FaceTracker()
    
    if tracker.start_camera():
        print("开始人脸追踪，按'q'退出")
        
        def angle_callback(angles):
            print(f"角度调整: X={angles[0]:.2f}, Y={angles[1]:.2f}")
            
        try:
            tracker.tracking_loop(callback=angle_callback)
        finally:
            tracker.stop_camera()
    else:
        print("无法启动摄像头")
