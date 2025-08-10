#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
实时手势模仿模块 - 检测每个手指的状态并同步到机械手
"""

import cv2
import numpy as np
import math

class RealtimeMimic:
    def __init__(self):
        """初始化实时模仿系统"""
        self.last_finger_states = None
        self.stabilization_frames = 5
        self.finger_history = []
        
    def detect_individual_fingers(self, frame):
        """检测每个手指的独立状态"""
        # 预处理
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        
        # 使用YCrCb进行肤色检测
        ycrcb = cv2.cvtColor(frame, cv2.COLOR_BGR2YCrCb)
        lower_skin = np.array([0, 133, 77], dtype=np.uint8)
        upper_skin = np.array([255, 173, 127], dtype=np.uint8)
        mask = cv2.inRange(ycrcb, lower_skin, upper_skin)
        
        # 形态学操作
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
        
        # 找到轮廓
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if not contours:
            return None, None, mask
            
        # 找到最大轮廓（手）
        max_contour = max(contours, key=cv2.contourArea)
        
        if cv2.contourArea(max_contour) < 5000:
            return None, None, mask
            
        # 获取凸包和缺陷
        hull = cv2.convexHull(max_contour, returnPoints=False)
        hull_points = cv2.convexHull(max_contour)
        
        # 计算手部中心和边界框
        M = cv2.moments(max_contour)
        if M["m00"] == 0:
            return None, max_contour, mask
            
        cx = int(M["m10"] / M["m00"])
        cy = int(M["m01"] / M["m00"])
        
        # 找到轮廓的最高点（假设是手指尖）
        topmost = tuple(max_contour[max_contour[:, :, 1].argmin()][0])
        leftmost = tuple(max_contour[max_contour[:, :, 0].argmin()][0])
        rightmost = tuple(max_contour[max_contour[:, :, 0].argmax()][0])
        bottommost = tuple(max_contour[max_contour[:, :, 1].argmax()][0])
        
        # 使用简化的手指检测方法
        fingers_up = self.detect_fingers_simple(max_contour, cx, cy)
        
        return fingers_up, max_contour, mask
    
    def detect_fingers_simple(self, contour, cx, cy):
        """简化的手指检测方法"""
        # 获取凸包
        hull = cv2.convexHull(contour, returnPoints=False)
        
        if len(hull) > 3:
            defects = cv2.convexityDefects(contour, hull)
        else:
            return [0, 0, 0, 0, 0]  # 默认全部闭合
            
        if defects is None:
            return [0, 0, 0, 0, 0]
            
        # 计算有效的手指数量
        finger_tips = []
        finger_count = 0
        
        for i in range(defects.shape[0]):
            s, e, f, d = defects[i, 0]
            
            start = tuple(contour[s][0])
            end = tuple(contour[e][0])
            far = tuple(contour[f][0])
            
            # 计算三角形的边长
            a = math.sqrt((end[0] - start[0])**2 + (end[1] - start[1])**2)
            b = math.sqrt((far[0] - start[0])**2 + (far[1] - start[1])**2)
            c = math.sqrt((end[0] - far[0])**2 + (end[1] - far[1])**2)
            
            # 使用余弦定理计算角度
            try:
                angle = math.acos((b**2 + c**2 - a**2) / (2*b*c)) * 180 / math.pi
            except:
                angle = 180
                
            # 过滤条件
            if d > 8000 and angle < 90:
                # 检查手指尖是否在手掌中心上方
                if start[1] < cy or end[1] < cy:
                    finger_count += 1
                    finger_tips.append((start, end))
        
        # 基于手指数量估计每个手指的状态
        # 这是一个简化的方法，实际应用中可能需要更复杂的算法
        if finger_count == 0:
            return [0, 0, 0, 0, 0]  # 握拳
        elif finger_count == 1:
            return [0, 0, 0, 1, 0]  # 只有食指
        elif finger_count == 2:
            return [0, 0, 1, 1, 0]  # 食指+中指
        elif finger_count == 3:
            return [0, 1, 1, 1, 0]  # 食指+中指+无名指
        elif finger_count == 4:
            return [1, 1, 1, 1, 0]  # 四指
        else:
            return [1, 1, 1, 1, 1]  # 五指全开
    
    def get_mimic_command(self, finger_states, wrist_angle=90):
        """生成模仿命令字符串"""
        if finger_states is None:
            return None
            
        # 格式: M:小指,无名指,中指,食指,大拇指,手腕
        command = f"M:{finger_states[0]},{finger_states[1]},{finger_states[2]},{finger_states[3]},{finger_states[4]},{wrist_angle}"
        return command
    
    def stabilize_detection(self, finger_states):
        """稳定化检测结果，避免抖动"""
        if finger_states is None:
            return None
            
        # 添加到历史记录
        self.finger_history.append(finger_states)
        
        # 保持历史记录长度
        if len(self.finger_history) > self.stabilization_frames:
            self.finger_history.pop(0)
            
        # 如果历史记录不够，返回None
        if len(self.finger_history) < self.stabilization_frames:
            return None
            
        # 对每个手指进行投票
        stabilized = []
        for finger_idx in range(5):
            votes = sum(history[finger_idx] for history in self.finger_history)
            # 如果大多数帧都检测到手指张开，则认为张开
            stabilized.append(1 if votes > self.stabilization_frames // 2 else 0)
            
        return stabilized
    
    def draw_debug_info(self, frame, contour, finger_states):
        """绘制调试信息"""
        if contour is not None:
            # 绘制轮廓
            cv2.drawContours(frame, [contour], -1, (0, 255, 0), 2)
            
            # 绘制凸包
            hull = cv2.convexHull(contour)
            cv2.drawContours(frame, [hull], -1, (255, 0, 0), 2)
            
            # 显示手指状态
            if finger_states:
                finger_names = ["Pinky", "Ring", "Middle", "Index", "Thumb"]
                y_pos = 30
                for i, (name, state) in enumerate(zip(finger_names, finger_states)):
                    color = (0, 255, 0) if state == 1 else (0, 0, 255)
                    status = "UP" if state == 1 else "DOWN"
                    cv2.putText(frame, f"{name}: {status}", (10, y_pos),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                    y_pos += 25
                    
                # 显示模仿命令
                command = self.get_mimic_command(finger_states)
                if command:
                    cv2.putText(frame, command, (10, frame.shape[0] - 20),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
        
        return frame

# 高级手指检测类（使用更精确的算法）
class AdvancedFingerDetector:
    def __init__(self):
        """初始化高级手指检测器"""
        self.finger_regions = []
        
    def detect_fingers_advanced(self, frame, contour):
        """使用更高级的算法检测每个手指"""
        # 获取边界框
        x, y, w, h = cv2.boundingRect(contour)
        
        # 计算手部中心
        M = cv2.moments(contour)
        if M["m00"] == 0:
            return [0, 0, 0, 0, 0]
            
        cx = int(M["m10"] / M["m00"])
        cy = int(M["m01"] / M["m00"])
        
        # 获取凸包点
        hull = cv2.convexHull(contour, returnPoints=True)
        
        # 将凸包点按角度排序
        angles = []
        for point in hull:
            px, py = point[0]
            angle = math.atan2(py - cy, px - cx)
            angles.append((angle, (px, py)))
        
        angles.sort(key=lambda x: x[0])
        
        # 分析每个扇区的手指状态
        finger_states = []
        
        # 定义五个手指的大致角度范围（相对于手掌中心）
        # 这需要根据手的方向进行调整
        finger_angles = [
            (-2.5, -1.5),  # 小拇指
            (-1.5, -0.5),  # 无名指
            (-0.5, 0.5),   # 中指
            (0.5, 1.5),    # 食指
            (1.5, 2.5),    # 大拇指
        ]
        
        for angle_range in finger_angles:
            # 检查该角度范围内是否有凸包点
            found = False
            for angle, point in angles:
                if angle_range[0] <= angle <= angle_range[1]:
                    # 检查该点是否远离中心（表示手指伸出）
                    dist = math.sqrt((point[0] - cx)**2 + (point[1] - cy)**2)
                    if dist > h * 0.3:  # 距离阈值
                        found = True
                        break
            
            finger_states.append(1 if found else 0)
        
        return finger_states