#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试摄像头是否正常工作
"""

import os
os.environ['OPENCV_AVFOUNDATION_SKIP_AUTH'] = '1'

import cv2
import numpy as np

def test_camera():
    print("测试摄像头...")
    
    # 尝试打开摄像头
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("❌ 无法打开摄像头")
        print("\n请检查：")
        print("1. 系统偏好设置 > 隐私与安全性 > 摄像头")
        print("2. 确保'终端'或'Terminal'已被勾选")
        return False
    
    print("✅ 摄像头已打开")
    
    # 设置摄像头参数
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    # 尝试读取几帧
    success_count = 0
    for i in range(5):
        ret, frame = cap.read()
        if ret:
            success_count += 1
            print(f"✅ 成功读取第 {i+1} 帧，图像尺寸: {frame.shape}")
        else:
            print(f"❌ 无法读取第 {i+1} 帧")
    
    # 显示一个测试窗口
    if success_count > 0:
        print("\n正在显示测试窗口（按'q'键关闭）...")
        
        while True:
            ret, frame = cap.read()
            if ret:
                # 翻转图像
                frame = cv2.flip(frame, 1)
                
                # 添加文字
                cv2.putText(frame, "Camera Test - Press 'q' to quit", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                
                # 显示图像
                cv2.imshow('Camera Test', frame)
                
                # 检查按键
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
            else:
                print("无法读取帧")
                break
    
    # 清理
    cap.release()
    cv2.destroyAllWindows()
    
    print("\n测试完成")
    return success_count > 0

if __name__ == "__main__":
    print("=" * 50)
    print("摄像头测试程序")
    print("=" * 50)
    
    if test_camera():
        print("\n✅ 摄像头工作正常！")
        print("您可以在Web界面中使用视频功能了")
    else:
        print("\n❌ 摄像头测试失败")
        print("\n解决方案：")
        print("1. 打开系统偏好设置")
        print("2. 选择'隐私与安全性'")
        print("3. 选择'摄像头'")
        print("4. 勾选'终端'或'Terminal'")
        print("5. 重新运行此测试")