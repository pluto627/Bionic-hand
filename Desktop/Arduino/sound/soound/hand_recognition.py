#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
改进的手势识别模块 - 使用更准确的轮廓和凸包分析
"""

import cv2
import numpy as np
import math

class HandGestureRecognizer:
    def __init__(self):
        """初始化手势识别器"""
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(detectShadows=False)
        self.calibrated = False
        
    def preprocess_frame(self, frame):
        """预处理图像框架"""
        # 高斯模糊减少噪声
        blurred = cv2.GaussianBlur(frame, (7, 7), 0)
        
        # 转换到YCrCb色彩空间（更适合肤色检测）
        ycrcb = cv2.cvtColor(blurred, cv2.COLOR_BGR2YCrCb)
        
        # 定义肤色范围（YCrCb空间）
        lower_skin = np.array([0, 133, 77], dtype=np.uint8)
        upper_skin = np.array([255, 173, 127], dtype=np.uint8)
        
        # 创建肤色掩码
        mask = cv2.inRange(ycrcb, lower_skin, upper_skin)
        
        # 形态学操作优化掩码
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=2)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
        
        # 额外的膨胀操作填充间隙
        mask = cv2.dilate(mask, kernel, iterations=2)
        
        return mask
    
    def find_hand_contour(self, mask):
        """找到手部轮廓"""
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if not contours:
            return None
            
        # 找到最大的轮廓（假设是手）
        max_contour = max(contours, key=cv2.contourArea)
        
        # 过滤太小的轮廓
        if cv2.contourArea(max_contour) < 5000:
            return None
            
        return max_contour
    
    def get_hand_features(self, contour):
        """提取手部特征"""
        # 计算凸包
        hull = cv2.convexHull(contour, returnPoints=False)
        
        # 计算凸包缺陷
        if len(hull) > 3:
            defects = cv2.convexityDefects(contour, hull)
        else:
            return None
            
        if defects is None:
            return None
            
        # 获取手部中心和边界框
        M = cv2.moments(contour)
        if M["m00"] == 0:
            return None
            
        cx = int(M["m10"] / M["m00"])
        cy = int(M["m01"] / M["m00"])
        
        # 计算有效的手指数量
        finger_count = 0
        valid_defects = []
        
        for i in range(defects.shape[0]):
            s, e, f, d = defects[i, 0]
            
            # 获取缺陷点
            start = tuple(contour[s][0])
            end = tuple(contour[e][0])
            far = tuple(contour[f][0])
            
            # 计算三角形的边长
            a = math.sqrt((end[0] - start[0])**2 + (end[1] - start[1])**2)
            b = math.sqrt((far[0] - start[0])**2 + (far[1] - start[1])**2)
            c = math.sqrt((end[0] - far[0])**2 + (end[1] - far[1])**2)
            
            # 计算角度（使用余弦定理）
            angle = math.acos((b**2 + c**2 - a**2) / (2*b*c)) * 180 / math.pi
            
            # 过滤条件：深度大于阈值，角度小于90度
            if d > 10000 and angle < 90:
                finger_count += 1
                valid_defects.append((start, end, far))
        
        # 计算轮廓面积和凸包面积的比率
        hull_points = cv2.convexHull(contour)
        hull_area = cv2.contourArea(hull_points)
        contour_area = cv2.contourArea(contour)
        solidity = contour_area / hull_area if hull_area > 0 else 0
        
        # 获取边界矩形
        x, y, w, h = cv2.boundingRect(contour)
        aspect_ratio = w / h if h > 0 else 0
        
        return {
            'finger_count': finger_count,
            'center': (cx, cy),
            'defects': valid_defects,
            'solidity': solidity,
            'aspect_ratio': aspect_ratio,
            'bbox': (x, y, w, h)
        }
    
    def classify_gesture(self, features):
        """根据特征分类手势"""
        if features is None:
            return None
            
        finger_count = features['finger_count']
        solidity = features['solidity']
        aspect_ratio = features['aspect_ratio']
        
        # 根据手指数量和其他特征判断手势
        # 注意：检测到的缺陷数量通常比实际手指数少1
        
        if solidity > 0.95:
            # 高固实度表示握拳或手掌闭合
            return 0  # 握拳
            
        if finger_count == 0:
            if solidity > 0.8:
                return 0  # 握拳
            else:
                return 1  # 可能是单个手指
                
        elif finger_count == 1:
            if aspect_ratio > 1.3:
                return 2  # 两个手指（剪刀手）
            else:
                return 1  # 食指
                
        elif finger_count == 2:
            return 3  # 三个手指
            
        elif finger_count == 3:
            return 4  # 四个手指
            
        elif finger_count >= 4:
            return 5  # 五指张开
            
        return None
    
    def recognize_gesture(self, frame):
        """识别手势的主函数"""
        # 预处理
        mask = self.preprocess_frame(frame)
        
        # 找到手部轮廓
        contour = self.find_hand_contour(mask)
        if contour is None:
            return None, None, mask
            
        # 提取特征
        features = self.get_hand_features(contour)
        if features is None:
            return None, contour, mask
            
        # 分类手势
        gesture = self.classify_gesture(features)
        
        return gesture, contour, mask
    
    def draw_debug_info(self, frame, contour, features, gesture):
        """绘制调试信息"""
        if contour is not None:
            # 绘制轮廓
            cv2.drawContours(frame, [contour], -1, (0, 255, 0), 2)
            
            if features:
                # 绘制凸包缺陷
                for (start, end, far) in features['defects']:
                    cv2.line(frame, start, end, (0, 0, 255), 2)
                    cv2.circle(frame, far, 5, (255, 0, 0), -1)
                
                # 绘制中心点
                cv2.circle(frame, features['center'], 7, (255, 255, 0), -1)
                
                # 显示检测信息
                x, y, w, h = features['bbox']
                cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 255), 2)
                
                # 显示手势编号
                if gesture is not None:
                    cv2.putText(frame, f"Gesture: {gesture}", (x, y-10),
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    cv2.putText(frame, f"Fingers: {features['finger_count']+1}", (x, y-40),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        
        return frame

# 单例实例
_recognizer_instance = None

def get_recognizer():
    """获取手势识别器单例"""
    global _recognizer_instance
    if _recognizer_instance is None:
        _recognizer_instance = HandGestureRecognizer()
    return _recognizer_instance