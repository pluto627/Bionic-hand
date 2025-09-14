#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
人脸检测调试脚本
"""

import cv2
import numpy as np
import time

def debug_face_detection():
    print("开始人脸检测调试...")
    
    # 打开摄像头
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("无法打开摄像头")
        return
        
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    # 加载人脸检测器
    face_cascade = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')
    if face_cascade.empty():
        print("无法加载人脸检测器")
        cap.release()
        return
        
    print("人脸检测器加载成功")
    
    frame_count = 0
    detection_count = 0
    
    print("开始检测，请面向摄像头...")
    print("按 Ctrl+C 停止")
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("无法读取摄像头画面")
                break
                
            frame_count += 1
            
            # 转换为灰度图
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # 直方图均衡化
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
                print(f"帧 {frame_count}: 检测到 {len(faces)} 个人脸")
                for i, (x, y, w, h) in enumerate(faces):
                    print(f"  人脸 {i+1}: 位置=({x}, {y}), 大小=({w}, {h})")
            else:
                if frame_count % 30 == 0:  # 每30帧输出一次
                    print(f"帧 {frame_count}: 未检测到人脸")
            
            # 每100帧输出统计信息
            if frame_count % 100 == 0:
                detection_rate = detection_count / frame_count * 100
                print(f"统计: 总帧数={frame_count}, 检测到人脸的帧数={detection_count}, 检测率={detection_rate:.1f}%")
            
            time.sleep(0.1)  # 控制帧率
            
    except KeyboardInterrupt:
        print("\n停止检测")
    finally:
        cap.release()
        print(f"最终统计: 总帧数={frame_count}, 检测到人脸的帧数={detection_count}")

if __name__ == "__main__":
    debug_face_detection()








