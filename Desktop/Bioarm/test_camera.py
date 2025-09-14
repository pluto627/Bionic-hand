#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
摄像头测试脚本
"""

import cv2
import numpy as np

def test_camera():
    print("测试摄像头...")
    
    # 测试摄像头
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("无法打开摄像头")
        return False
        
    print("摄像头打开成功")
    
    # 设置分辨率
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    # 读取一帧
    ret, frame = cap.read()
    if not ret:
        print("无法读取摄像头画面")
        cap.release()
        return False
        
    print(f"图像尺寸: {frame.shape}")
    
    # 测试人脸检测
    try:
        # 尝试不同的级联分类器路径
        try:
            cascade_path = cv2.data.haarcascades
        except AttributeError:
            import os
            cascade_path = os.path.join(os.path.dirname(cv2.__file__), 'data', 'haarcascades')
            
        # 使用本地下载的文件
        face_cascade = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')
        if face_cascade.empty():
            print("无法加载人脸检测器")
            cap.release()
            return False
            
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(30, 30))
        
        print(f"检测到人脸数量: {len(faces)}")
        if len(faces) > 0:
            print(f"第一个人脸位置: {faces[0]}")
            return True
        else:
            print("未检测到人脸")
            return False
            
    except Exception as e:
        print(f"人脸检测错误: {e}")
        return False
    finally:
        cap.release()

if __name__ == "__main__":
    test_camera()
