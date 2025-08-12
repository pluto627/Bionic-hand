#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
基于MediaPipe的实时动作模仿控制
- 摄像头 -> 手部关键点 -> 5指开/合 + 手腕角度
- 串口发送 Arduino 模仿命令：M:pinky,ring,middle,index,thumb,wristAngle
  例如：M:1,0,1,0,1,90
依赖：mediapipe, opencv-python, numpy, pyserial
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
except Exception as e:
    raise SystemExit("未找到 mediapipe，请先在兼容的 Python 版本环境中安装：pip install mediapipe")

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
            try:
                if self.ser:
                    self.ser.write((cmd + "\n").encode())
                    # print(f"-> {cmd}")
            except Exception as e:
                print(f"串口发送失败: {e}")

    def send_mimic(self, pinky, ring, middle, index, thumb, wrist_angle):
        cmd = f"M:{pinky},{ring},{middle},{index},{thumb},{wrist_angle}"
        self.q.put(cmd)

    def close(self):
        self.running = False
        time.sleep(0.2)
        if self.ser:
            self.ser.close()

class MimicController:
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
        self.send_interval = 0.07   # 控制发送频率（秒）

    @staticmethod
    def _is_finger_extended(landmarks, tip_idx, pip_idx, handedness):
        tip = landmarks[tip_idx]
        pip = landmarks[pip_idx]
        # 非拇指：y 越小越上方（图像坐标）
        if tip_idx != 4:
            return tip.y < pip.y
        # 拇指：根据左右手看 x
        if handedness == 'Right':
            return tip.x < pip.x
        else:
            return tip.x > pip.x

    @staticmethod
    def _estimate_wrist_angle_deg(landmarks, mirror=True):
        # 使用手腕(0)到中指 MCP(9) 的方向估算水平角度
        wrist = landmarks[0]
        middle_mcp = landmarks[9]
        dx = middle_mcp.x - wrist.x
        dy = middle_mcp.y - wrist.y
        angle = np.degrees(np.arctan2(dy, dx))  # 与 x 轴夹角，顺时针为正
        # 将角度映射到 0~180 舵机角度（简单线性映射）
        # 中心（0 度）映射到 90，左右各 +-60 度映射到 30~150
        angle = np.clip(angle, -60, 60)
        servo = 90 - (angle / 60.0) * 60.0  # 上下翻转使视觉更自然
        servo = int(np.clip(servo, 30, 150))
        if mirror:
            # 镜像模式时，左右反向
            servo = 180 - servo
        return servo

    def run(self):
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        print("🚀 动作模仿模式已启动 (按 q 退出)")
        while True:
            ok, frame = cap.read()
            if not ok:
                continue
            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            res = self.hands.process(rgb)

            if res.multi_hand_landmarks:
                lm = res.multi_hand_landmarks[0]
                handedness = res.multi_handedness[0].classification[0].label

                # 绘制
                self.drawer.draw_landmarks(
                    frame, lm, self.mp_hands.HAND_CONNECTIONS,
                    self.drawer_style.get_default_hand_landmarks_style(),
                    self.drawer_style.get_default_hand_connections_style()
                )

                lms = lm.landmark
                # 计算每根手指开/合（1=开，0=合）。Arduino 顺序：小、无、中、食、大
                index_open = int(self._is_finger_extended(lms, 8, 7, handedness))
                middle_open = int(self._is_finger_extended(lms, 12, 11, handedness))
                ring_open = int(self._is_finger_extended(lms, 16, 15, handedness))
                pinky_open = int(self._is_finger_extended(lms, 20, 19, handedness))
                thumb_open = int(self._is_finger_extended(lms, 4, 3, handedness))

                # 舵机顺序需要：pinky, ring, middle, index, thumb
                wrist_angle = self._estimate_wrist_angle_deg(lms, mirror=True)

                # 显示
                info = f"P:{pinky_open} R:{ring_open} M:{middle_open} I:{index_open} T:{thumb_open} W:{wrist_angle}"
                cv2.putText(frame, info, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,255,0), 2)

                # 限频发送
                now = time.time()
                if now - self.last_send_time > self.send_interval:
                    self.arduino.send_mimic(
                        pinky_open, ring_open, middle_open, index_open, thumb_open, wrist_angle
                    )
                    self.last_send_time = now

            cv2.imshow('Mimic Control (MediaPipe)', frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break

        cap.release()
        cv2.destroyAllWindows()
        self.hands.close()
        self.arduino.close()

if __name__ == '__main__':
    MimicController().run()
