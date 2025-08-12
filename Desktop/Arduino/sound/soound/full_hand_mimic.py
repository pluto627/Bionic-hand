#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
完整的魔方手+手腕控制系统
- 五指开合：根据你的手指状态实时控制机械手的五指
- 手腕转动：根据你手腕的左右转动实时控制机械手手腕
- 实时发送：M:pinky,ring,middle,index,thumb,wristAngle
- 支持：'q'退出，'s'保存截图，'r'重新校准，'6R'触发快速旋转
"""

import cv2
import time
import glob
import serial
import queue
import threading
import numpy as np

try:
    import mediapipe as mp
except Exception:
    raise SystemExit("未找到 mediapipe，请在兼容的 Python 环境中安装：pip install mediapipe")

# 手部关键点索引
FINGER_TIPS = [4, 8, 12, 16, 20]   # 拇指、食指、中指、无名指、小指 指尖
FINGER_PIPS = [3, 7, 11, 15, 19]   # 对应 PIP 关节（或拇指 IP）

class Arduino:
    def __init__(self, port=None, baudrate=9600):
        if port is None:
            ports = (
                glob.glob('/dev/cu.usbmodem*') +
                glob.glob('/dev/cu.usbserial*') +
                glob.glob('/dev/ttyUSB*') +
                glob.glob('COM*')
            )
            port = ports[0] if ports else '/dev/cu.usbserial-210'
        try:
            self.ser = serial.Serial(port, baudrate, timeout=1)
            time.sleep(2)
            print(f"✅ 已连接 Arduino: {port}")
        except Exception as e:
            print(f"⚠️ 无法连接 Arduino: {e}")
            self.ser = None
        self.q = queue.Queue()
        self.running = True
        threading.Thread(target=self._worker, daemon=True).start()

    def _worker(self):
        while self.running:
            try:
                cmd = self.q.get(timeout=0.1)
            except queue.Empty:
                continue
            if self.ser:
                try:
                    self.ser.write((cmd + "\n").encode())
                    print(f"📤 {cmd}")
                except Exception as e:
                    print(f"❌ 串口发送失败: {e}")

    def send_mimic(self, pinky, ring, middle, index, thumb, wrist_angle):
        cmd = f"M:{pinky},{ring},{middle},{index},{thumb},{wrist_angle}"
        self.q.put(cmd)

    def send_rotate_6R(self):
        self.q.put("6R")

    def close(self):
        self.running = False
        time.sleep(0.2)
        if self.ser:
            self.ser.close()

class FullHandMimicController:
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            model_complexity=1,
            min_detection_confidence=0.6,
            min_tracking_confidence=0.5,
            max_num_hands=1
        )
        self.drawer = mp.solutions.drawing_utils
        self.drawer_style = mp.solutions.drawing_styles
        self.arduino = Arduino()
        self.last_send_time = 0.0
        self.send_interval = 0.08   # 控制发送频率（秒）
        
        # 手势历史记录（用于平滑）
        self.finger_history = [[0, 0, 0, 0, 0]]  # 5根手指的历史
        self.wrist_history = [90]  # 手腕角度历史
        self.history_size = 3
        
        # 手势名称
        self.gesture_names = {
            0: "Fist", 1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five"
        }

    def _is_finger_extended(self, landmarks, tip_idx, pip_idx, handedness):
        """判断手指是否伸出"""
        tip = landmarks[tip_idx]
        pip = landmarks[pip_idx]
        
        # 对于拇指，需要特殊处理（水平方向）
        if tip_idx == 4:  # 拇指
            if handedness == "Right":
                # 右手拇指：x坐标比较
                return tip.x < pip.x
            else:
                # 左手拇指：x坐标比较
                return tip.x > pip.x
        else:
            # 其他手指：y坐标比较（图像坐标系，y越小越上方）
            return tip.y < pip.y

    def _estimate_wrist_angle_deg(self, landmarks, mirror=True):
        """估算手腕角度"""
        # 使用手腕(0)到中指 MCP(9) 的方向估算水平角度
        wrist = landmarks[0]
        middle_mcp = landmarks[9]
        dx = middle_mcp.x - wrist.x
        dy = middle_mcp.y - wrist.y
        angle = np.degrees(np.arctan2(dy, dx))
        
        # 将 -60~60 映射为 30~150 舵机角度
        angle = np.clip(angle, -60, 60)
        servo = 90 - (angle / 60.0) * 60.0
        servo = int(np.clip(servo, 30, 150))
        
        if mirror:
            # 镜像模式时，左右反向
            servo = 180 - servo
            
        return servo

    def _smooth_values(self, current_values, history_list):
        """平滑数值，减少抖动"""
        if len(history_list) >= self.history_size:
            history_list.pop(0)
        history_list.append(current_values)
        
        # 返回平均值
        if isinstance(current_values, (list, tuple)):
            return [int(sum(x) / len(x)) for x in zip(*history_list)]
        else:
            return int(sum(history_list) / len(history_list))

    def _detect_fingers_and_wrist(self, landmarks, handedness):
        """检测五指状态和手腕角度"""
        finger_states = []
        
        # 检测每根手指
        for i, tip_idx in enumerate(FINGER_TIPS):
            pip_idx = FINGER_PIPS[i]
            is_extended = self._is_finger_extended(landmarks, tip_idx, pip_idx, handedness)
            finger_states.append(1 if is_extended else 0)
        
        # 估算手腕角度
        wrist_angle = self._estimate_wrist_angle_deg(landmarks, mirror=True)
        
        # 平滑处理
        smooth_fingers = self._smooth_values(finger_states, self.finger_history)
        smooth_wrist = self._smooth_values(wrist_angle, self.wrist_history)
        
        return smooth_fingers, smooth_wrist

    def _calibrate_hand(self, frame):
        """校准手部检测"""
        print("🔄 Hand Calibration Mode")
        print("📱 Please place your hand in front of camera, ensure clear visibility")
        print("💡 Tip: Keep hand at proper distance under even lighting")
        
        # 等待用户确认
        cv2.putText(frame, "Press SPACE to continue calibration", (10, 100),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        cv2.imshow('Hand Calibration', frame)
        
        while True:
            key = cv2.waitKey(1) & 0xFF
            if key == ord(' '):  # 空格键
                break
            elif key == ord('q'):
                return False
        
        cv2.destroyAllWindows()
        print("✅ Calibration completed!")
        return True

    def run(self):
        """主运行循环"""
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        
        print("🚀 Full Hand Mimic + Wrist Control System Started")
        print("📋 Key Controls:")
        print("  'q' - Quit system")
        print("  's' - Save screenshot")
        print("  'r' - Recalibrate hand")
        print("  '6R' - Trigger fast rotation")
        print("  'SPACE' - Calibration mode")
        
        last_finger_state = None
        last_wrist_angle = None
        
        while True:
            ret, frame = cap.read()
            if not ret:
                continue
                
            # 镜像翻转
            frame = cv2.flip(frame, 1)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # 进行手部检测
            results = self.hands.process(rgb_frame)
            
            if results.multi_hand_landmarks:
                hand_landmarks = results.multi_hand_landmarks[0]
                handedness = results.multi_handedness[0].classification[0].label
                
                # 绘制手部关键点和连接线
                self.drawer.draw_landmarks(
                    frame,
                    hand_landmarks,
                    self.mp_hands.HAND_CONNECTIONS,
                    self.drawer_style.get_default_hand_landmarks_style(),
                    self.drawer_style.get_default_hand_connections_style()
                )
                
                # 检测五指状态和手腕角度
                finger_states, wrist_angle = self._detect_fingers_and_wrist(
                    hand_landmarks.landmark, handedness
                )
                
                # 获取手部边界框
                h, w, _ = frame.shape
                x_coords = [int(lm.x * w) for lm in hand_landmarks.landmark]
                y_coords = [int(lm.y * h) for lm in hand_landmarks.landmark]
                
                bbox = {
                    'xmin': min(x_coords),
                    'xmax': max(x_coords),
                    'ymin': min(y_coords),
                    'ymax': max(y_coords)
                }
                
                # 绘制边界框
                cv2.rectangle(frame, (bbox['xmin'], bbox['ymin']), 
                             (bbox['xmax'], bbox['ymax']), (0, 255, 0), 2)
                
                # 显示手部信息
                finger_names = ['Pinky', 'Ring', 'Middle', 'Index', 'Thumb']
                y_offset = bbox['ymin'] - 10
                
                for i, (name, state) in enumerate(zip(finger_names, finger_states)):
                    color = (0, 255, 0) if state else (0, 0, 255)
                    text = f"{name}: {'OPEN' if state else 'CLOSE'}"
                    cv2.putText(frame, text, (bbox['xmin'], y_offset - i * 25),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                
                # 显示手腕角度
                cv2.putText(frame, f"Wrist: {wrist_angle} deg", (bbox['xmin'], y_offset - 125),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
                
                # 计算手指数
                finger_count = sum(finger_states)
                gesture_name = self.gesture_names.get(finger_count, "Unknown")
                cv2.putText(frame, f"Gesture: {gesture_name} ({finger_count} fingers)", 
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
                
                # 发送命令到Arduino（避免重复发送）
                current_state = (tuple(finger_states), wrist_angle)
                if current_state != last_finger_state:
                    # 限频发送
                    now = time.time()
                    if now - self.last_send_time > self.send_interval:
                        self.arduino.send_mimic(
                            finger_states[4],  # 小指
                            finger_states[3],  # 无名指
                            finger_states[2],  # 中指
                            finger_states[1],  # 食指
                            finger_states[0],  # 拇指
                            wrist_angle
                        )
                        self.last_send_time = now
                        last_finger_state = current_state
                        
                        print(f"🎯 Send: Pinky{finger_states[4]} Ring{finger_states[3]} Middle{finger_states[2]} "
                              f"Index{finger_states[1]} Thumb{finger_states[0]} Wrist{wrist_angle}deg")
            else:
                # 没有检测到手部
                cv2.putText(frame, "Please show your hand to the camera...", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            
            # 显示控制信息
            cv2.putText(frame, "Controls: q=quit s=save r=calibrate 6R=auto-rotate", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            # 显示框架
            cv2.imshow('完整魔方手+手腕控制系统', frame)
            
            # 按键处理
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('s'):
                # 保存当前帧
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                filename = f"full_hand_mimic_{timestamp}.jpg"
                cv2.imwrite(filename, frame)
                print(f"💾 已保存截图: {filename}")
            elif key == ord('r'):
                # 重新校准
                if self._calibrate_hand(frame):
                    print("🔄 校准完成，继续运行...")
            elif key == ord('6'):
                # 检查是否按下R键（6R命令）
                cv2.waitKey(100)  # 等待100ms
                if cv2.waitKey(1) & 0xFF == ord('R'):
                    self.arduino.send_rotate_6R()
                    print("🔄 Triggered fast rotation")
                
        cap.release()
        cv2.destroyAllWindows()
        self.hands.close()
        self.arduino.close()
        print("🔒 System closed")

def main():
    """主函数"""
    print("=" * 70)
    print("🤖 Full Hand Mimic + Wrist Control System")
    print("=" * 70)
    print("Features:")
    print("- Real-time 5-finger open/close mimic")
    print("- Real-time wrist rotation control")
    print("- High-precision hand detection with MediaPipe")
    print("- Perfect integration with Arduino robotic hand")
    print("=" * 70)
    
    # 创建控制系统
    controller = FullHandMimicController()
    
    try:
        # 启动系统
        controller.run()
    except KeyboardInterrupt:
        print("\n⏹️ User interrupted")
    finally:
        controller.arduino.close()

if __name__ == "__main__":
    main()
