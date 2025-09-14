#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
完整系统测试脚本
"""

import cv2
import numpy as np
import time
from servo_controller import HybridServoController

def test_full_system():
    print("测试完整系统...")
    
    # 初始化舵机控制器
    print("初始化舵机控制器...")
    servo_controller = HybridServoController(bus_port='/dev/ttyAMA0')
    
    # 初始化摄像头
    print("初始化摄像头...")
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("无法打开摄像头")
        return
        
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    # 加载人脸检测器
    print("加载人脸检测器...")
    face_cascade = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')
    if face_cascade.empty():
        print("无法加载人脸检测器")
        cap.release()
        return
        
    print("人脸检测器加载成功")
    
    # 初始化舵机到90度
    print("设置舵机到90度...")
    servo_controller.move_servo(3, 90, 1000)
    time.sleep(1)
    
    current_angle = 90.0
    
    print("开始人脸追踪测试...")
    print("请面向摄像头，按 Ctrl+C 停止")
    
    frame_count = 0
    detection_count = 0
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("无法读取摄像头画面")
                break
                
            frame_count += 1
            
            # 转换为灰度图
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray = cv2.equalizeHist(gray)
            
            # 检测人脸
            faces = face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.05,
                minNeighbors=3,
                minSize=(20, 20),
                flags=cv2.CASCADE_SCALE_IMAGE
            )
            
            if len(faces) > 0:
                detection_count += 1
                # 选择最大的人脸
                main_face = max(faces, key=lambda f: f[2] * f[3])
                x, y, w, h = main_face
                
                # 计算人脸中心
                face_center_x = x + w // 2
                face_center_y = y + h // 2
                
                # 计算偏移量（归一化到-1到1）
                offset_x = (face_center_x - 320) / 320  # 320是图像宽度的一半
                offset_y = (face_center_y - 240) / 240  # 240是图像高度的一半
                
                # 计算目标角度
                target_angle = 90 + offset_x * 30  # 最大偏移30度
                target_angle = max(30, min(150, target_angle))  # 限制角度范围
                
                # 如果角度变化足够大，移动舵机
                if abs(target_angle - current_angle) > 2:
                    print(f"检测到人脸: 中心=({face_center_x}, {face_center_y}), 偏移=({offset_x:.2f}, {offset_y:.2f})")
                    print(f"移动舵机从 {current_angle:.1f}° 到 {target_angle:.1f}°")
                    
                    result = servo_controller.move_servo(3, target_angle, 100)
                    if result:
                        current_angle = target_angle
                        print(f"舵机移动成功，当前角度: {current_angle:.1f}°")
                    else:
                        print("舵机移动失败！")
                else:
                    if frame_count % 30 == 0:
                        print(f"人脸位置: ({face_center_x}, {face_center_y}), 当前角度: {current_angle:.1f}°")
            else:
                if frame_count % 30 == 0:
                    print(f"帧 {frame_count}: 未检测到人脸")
            
            # 每100帧输出统计信息
            if frame_count % 100 == 0:
                detection_rate = detection_count / frame_count * 100
                print(f"统计: 总帧数={frame_count}, 检测率={detection_rate:.1f}%, 当前角度={current_angle:.1f}°")
            
            time.sleep(0.1)  # 控制帧率
            
    except KeyboardInterrupt:
        print("\n停止测试")
    finally:
        cap.release()
        servo_controller.close()
        print(f"最终统计: 总帧数={frame_count}, 检测到人脸的帧数={detection_count}")

if __name__ == "__main__":
    test_full_system()







