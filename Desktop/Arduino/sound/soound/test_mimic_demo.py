#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
实时手势模仿演示系统
不需要Arduino连接，只显示手势识别效果
"""

import cv2
import numpy as np
import time
import math
from collections import deque

class MimicDemo:
    def __init__(self):
        # 手势参数
        self.finger_states = [0, 0, 0, 0, 0]  # 小指,无名指,中指,食指,大拇指
        self.wrist_angle = 90
        self.last_command = None
        
        # 平滑处理
        self.smoothing_window = 5
        self.finger_history = deque(maxlen=self.smoothing_window)
        self.wrist_history = deque(maxlen=self.smoothing_window)
        
        # 控制参数
        self.update_rate = 0.2  # 200ms更新一次
        self.last_update = 0
        self.min_angle_change = 10  # 最小角度变化阈值
        
        # 状态
        self.is_running = False
        self.debug_mode = False
        
        # 肤色检测参数
        self.lower_skin = np.array([0, 20, 70])
        self.upper_skin = np.array([20, 255, 255])
        
        print("🤖 实时手势模仿演示系统初始化完成")
        print("📝 演示模式 - 不需要Arduino连接")
        
    def detect_hand_region(self, frame):
        """检测手部区域"""
        # 转换为HSV色彩空间
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # 创建肤色掩码
        mask = cv2.inRange(hsv, self.lower_skin, self.upper_skin)
        
        # 形态学操作
        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        
        return mask
        
    def count_fingers(self, mask):
        """计算手指数量"""
        # 查找轮廓
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if not contours:
            return 0, None
            
        # 找到最大的轮廓（假设是手）
        max_contour = max(contours, key=cv2.contourArea)
        
        # 计算凸包
        hull = cv2.convexHull(max_contour, returnPoints=False)
        
        # 计算凸包缺陷
        defects = cv2.convexityDefects(max_contour, hull)
        
        if defects is None:
            return 1, max_contour
            
        # 计算手指数量
        finger_count = 0
        for i in range(defects.shape[0]):
            s, e, f, d = defects[i][0]
            start = tuple(max_contour[s][0])
            end = tuple(max_contour[e][0])
            far = tuple(max_contour[f][0])
            
            # 计算三角形边长
            a = math.sqrt((end[0] - start[0])**2 + (end[1] - start[1])**2)
            b = math.sqrt((far[0] - start[0])**2 + (far[1] - start[1])**2)
            c = math.sqrt((end[0] - far[0])**2 + (end[1] - far[1])**2)
            
            # 计算角度
            angle = math.acos((b**2 + c**2 - a**2) / (2*b*c)) * 57
            
            # 如果角度小于90度，认为是手指
            if angle <= 90:
                finger_count += 1
                
        return finger_count + 1, max_contour
        
    def estimate_finger_states(self, finger_count):
        """根据手指数量估算手指状态"""
        # 简化的手指状态估算
        if finger_count == 0:
            return [0, 0, 0, 0, 0]  # 握拳
        elif finger_count == 1:
            return [0, 0, 0, 1, 0]  # 食指
        elif finger_count == 2:
            return [0, 0, 1, 1, 0]  # 剪刀手
        elif finger_count == 3:
            return [0, 1, 1, 1, 0]  # 三指
        elif finger_count == 4:
            return [1, 1, 1, 1, 0]  # 四指
        elif finger_count >= 5:
            return [1, 1, 1, 1, 1]  # 五指张开
        else:
            return [0, 0, 0, 0, 0]  # 默认握拳
            
    def calculate_wrist_angle(self, contour):
        """计算手腕角度（简化版）"""
        if contour is None:
            return 90
            
        # 获取轮廓的边界矩形
        x, y, w, h = cv2.boundingRect(contour)
        
        # 简化的角度计算
        aspect_ratio = w / h if h > 0 else 1
        
        if aspect_ratio > 1.5:  # 宽大于高，可能是水平手势
            return 90
        elif aspect_ratio < 0.7:  # 高大于宽，可能是垂直手势
            return 45
        else:
            return 90
            
    def smooth_values(self, current_values, history):
        """平滑处理数值"""
        history.append(current_values)
        
        if len(history) < 2:
            return current_values
            
        # 计算平均值
        if isinstance(current_values, list):
            smoothed = []
            for i in range(len(current_values)):
                values = [item[i] for item in history]
                smoothed.append(int(sum(values) / len(values)))
            return smoothed
        else:
            return int(sum(history) / len(history))
            
    def draw_hand_info(self, frame, finger_states, wrist_angle, finger_count):
        """在画面上绘制手部信息"""
        # 绘制手指数量
        cv2.putText(frame, f"检测到手指: {finger_count}个", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                   
        # 绘制手指状态
        finger_names = ['小指', '无名指', '中指', '食指', '大拇指']
        y_offset = 60
        
        for i, (name, state) in enumerate(zip(finger_names, finger_states)):
            color = (0, 255, 0) if state == 1 else (0, 0, 255)
            status = "张开" if state == 1 else "弯曲"
            cv2.putText(frame, f"{name}: {status}", (10, y_offset + i * 25),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                       
        # 绘制手腕角度
        cv2.putText(frame, f"手腕角度: {wrist_angle}°", (10, y_offset + 150),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
                   
        # 绘制模式信息
        cv2.putText(frame, "演示模式 - 手势识别", (10, y_offset + 180),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                   
        # 绘制机械手模拟状态
        cv2.putText(frame, "机械手模拟状态:", (10, y_offset + 210),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        gesture_name = self.get_gesture_name(finger_count)
        cv2.putText(frame, f"当前手势: {gesture_name}", (10, y_offset + 235),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
                   
        # 绘制命令信息
        command = f"M:{','.join(map(str, finger_states))},{wrist_angle}"
        cv2.putText(frame, f"命令: {command}", (10, y_offset + 260),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 2)
                   
        return frame
        
    def get_gesture_name(self, finger_count):
        """获取手势名称"""
        gesture_names = {
            0: "握拳",
            1: "食指指向",
            2: "剪刀手",
            3: "三指手势",
            4: "四指手势",
            5: "五指张开"
        }
        return gesture_names.get(finger_count, "未知手势")
        
    def start_demo(self):
        """开始演示"""
        # 启动摄像头
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            print("❌ 无法打开摄像头")
            return
            
        print("🎮 实时手势模仿演示已启动")
        print("📝 操作说明:")
        print("  - 将手放在摄像头前")
        print("  - 系统会检测您的手指数量")
        print("  - 观察识别结果和模拟的机械手状态")
        print("  - 按 'd' 切换调试模式")
        print("  - 按 'q' 退出")
        
        self.is_running = True
        
        try:
            while self.is_running:
                ret, frame = cap.read()
                if not ret:
                    continue
                    
                # 检测手部区域
                mask = self.detect_hand_region(frame)
                
                # 计算手指数量
                finger_count, contour = self.count_fingers(mask)
                
                if finger_count > 0:
                    # 估算手指状态
                    finger_states = self.estimate_finger_states(finger_count)
                    
                    # 计算手腕角度
                    wrist_angle = self.calculate_wrist_angle(contour)
                    
                    # 平滑处理
                    smoothed_fingers = self.smooth_values(finger_states, self.finger_history)
                    smoothed_wrist = self.smooth_values(wrist_angle, self.wrist_history)
                    
                    # 检查是否需要更新
                    current_time = time.time()
                    if current_time - self.last_update >= self.update_rate:
                        # 检查是否有显著变化
                        if (smoothed_fingers != self.finger_states or 
                            abs(smoothed_wrist - self.wrist_angle) > self.min_angle_change):
                            
                            self.finger_states = smoothed_fingers
                            self.wrist_angle = smoothed_wrist
                            
                            # 显示命令（演示模式）
                            command = f"M:{','.join(map(str, self.finger_states))},{self.wrist_angle}"
                            print(f"📤 模拟发送命令: {command}")
                            self.last_update = current_time
                            
                    # 绘制信息
                    frame = self.draw_hand_info(frame, self.finger_states, self.wrist_angle, finger_count)
                    
                    # 绘制手部轮廓
                    if contour is not None:
                        cv2.drawContours(frame, [contour], -1, (0, 255, 0), 2)
                        
                # 显示掩码（调试用）
                if self.debug_mode:
                    cv2.imshow("Hand Mask", mask)
                    
                # 显示图像
                cv2.imshow("实时手势模仿演示", frame)
                
                # 键盘控制
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key == ord('d'):
                    self.debug_mode = not self.debug_mode
                    print(f"🔧 调试模式: {'开启' if self.debug_mode else '关闭'}")
                    
        except KeyboardInterrupt:
            print("\n⏹️  程序被用户中断")
        finally:
            self.is_running = False
            cap.release()
            cv2.destroyAllWindows()
            print("👋 实时手势模仿演示已停止")
            
    def run(self):
        """运行系统"""
        try:
            self.start_demo()
        except Exception as e:
            print(f"❌ 运行错误: {e}")
        finally:
            self.cleanup()
            
    def cleanup(self):
        """清理资源"""
        self.is_running = False

def main():
    """主函数"""
    print("🚀 启动实时手势模仿演示系统...")
    
    # 创建演示系统
    demo_system = MimicDemo()
    
    # 运行系统
    demo_system.run()

if __name__ == "__main__":
    main()
