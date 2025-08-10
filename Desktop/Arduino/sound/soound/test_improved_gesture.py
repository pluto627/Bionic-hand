#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试改进的手势识别系统
"""

import os
os.environ['OPENCV_AVFOUNDATION_SKIP_AUTH'] = '1'

import cv2
import numpy as np
from hand_recognition import HandGestureRecognizer

def main():
    print("=" * 50)
    print("改进的手势识别测试")
    print("=" * 50)
    print("\n手势说明：")
    print("0 - 握拳")
    print("1 - 食指")
    print("2 - 剪刀手（食指+中指）")
    print("3 - 三指")
    print("4 - 四指")
    print("5 - 五指张开")
    print("\n按 'q' 退出，按 'd' 切换调试模式")
    print("=" * 50)
    
    # 初始化识别器
    recognizer = HandGestureRecognizer()
    
    # 打开摄像头
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("错误：无法打开摄像头")
        return
    
    # 设置摄像头参数
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    debug_mode = False
    gesture_history = []
    stable_gesture = None
    stable_count = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            continue
        
        # 翻转图像（镜像）
        frame = cv2.flip(frame, 1)
        
        # 识别手势
        gesture, contour, mask = recognizer.recognize_gesture(frame)
        
        # 手势稳定性检测
        if gesture is not None:
            if gesture == stable_gesture:
                stable_count += 1
                if stable_count >= 10:  # 需要10帧稳定
                    # 显示稳定的手势
                    cv2.putText(frame, f"STABLE GESTURE: {gesture}", (10, 90),
                               cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)
            else:
                stable_gesture = gesture
                stable_count = 0
                
            # 记录手势历史
            gesture_history.append(gesture)
            if len(gesture_history) > 30:
                gesture_history.pop(0)
        
        # 调试模式：显示详细信息
        if debug_mode and contour is not None:
            features = recognizer.get_hand_features(contour)
            frame = recognizer.draw_debug_info(frame, contour, features, gesture)
            
            # 显示掩码
            mask_colored = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
            mask_small = cv2.resize(mask_colored, (200, 150))
            frame[10:160, 430:630] = mask_small
            cv2.putText(frame, "Mask", (435, 175),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        # 显示当前手势
        if gesture is not None:
            cv2.putText(frame, f"Current: {gesture}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 2)
            
            # 显示手势名称
            gesture_names = {
                0: "Fist",
                1: "Index",
                2: "Peace",
                3: "Three",
                4: "Four",
                5: "Five/Open"
            }
            name = gesture_names.get(gesture, "Unknown")
            cv2.putText(frame, f"Name: {name}", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        
        # 显示状态
        status = "Debug: ON" if debug_mode else "Debug: OFF"
        cv2.putText(frame, status, (10, frame.shape[0] - 20),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        
        # 显示手势历史
        if gesture_history:
            hist_text = "History: " + " ".join(map(str, gesture_history[-10:]))
            cv2.putText(frame, hist_text, (10, frame.shape[0] - 50),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        
        # 显示提示
        cv2.putText(frame, "Press 'q' to quit, 'd' for debug", (10, frame.shape[0] - 80),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (150, 150, 150), 1)
        
        # 显示图像
        cv2.imshow('Improved Gesture Recognition', frame)
        
        # 按键处理
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('d'):
            debug_mode = not debug_mode
            print(f"调试模式: {'开启' if debug_mode else '关闭'}")
    
    # 清理
    cap.release()
    cv2.destroyAllWindows()
    
    print("\n测试结束")
    
    # 显示统计
    if gesture_history:
        from collections import Counter
        counts = Counter(gesture_history)
        print("\n手势统计：")
        for gesture, count in sorted(counts.items()):
            percentage = (count / len(gesture_history)) * 100
            print(f"  手势 {gesture}: {count}次 ({percentage:.1f}%)")

if __name__ == "__main__":
    main()