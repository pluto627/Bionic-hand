#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
手腕左右旋转控制（基于MediaPipe）
- 实时估算你的手腕水平朝向，映射到舵机角度 30~150 度，仅控制手腕，不影响五指
- 连续发送 M:0,0,0,0,0,<wristAngle>
- 按 'o' 发送一次 '6R' 触发 Arduino 端快速左右旋转动作
- 按 'q' 退出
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
                except Exception as e:
                    print(f"串口发送失败: {e}")

    def send_mimic_wrist(self, angle):
        # 五指保持 0(收拢)，只设置手腕角度
        self.q.put(f"M:0,0,0,0,0,{int(angle)}")

    def send_rotate_6R(self):
        self.q.put("6R")

    def close(self):
        self.running = False
        time.sleep(0.2)
        if self.ser:
            self.ser.close()

class WristController:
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
        self.last_send = 0.0
        self.interval = 0.06  # 限频发送
        self.angle_ema = None  # 指数滑动平均，平滑角度
        self.alpha = 0.35      # EMA 系数，越大越灵敏

    @staticmethod
    def _estimate_wrist_angle_deg(landmarks, mirror=True):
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
            servo = 180 - servo
        return servo

    def run(self):
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        print("🚀 手腕左右旋转控制已启动 (q 退出 / o 触发快速左右旋转)")
        while True:
            ok, frame = cap.read()
            if not ok:
                continue
            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            res = self.hands.process(rgb)

            if res.multi_hand_landmarks:
                lm = res.multi_hand_landmarks[0]
                self.drawer.draw_landmarks(
                    frame, lm, self.mp_hands.HAND_CONNECTIONS,
                    self.drawer_style.get_default_hand_landmarks_style(),
                    self.drawer_style.get_default_hand_connections_style()
                )
                lms = lm.landmark
                angle = self._estimate_wrist_angle_deg(lms, mirror=True)
                # EMA 平滑
                if self.angle_ema is None:
                    self.angle_ema = angle
                else:
                    self.angle_ema = int(self.alpha * angle + (1 - self.alpha) * self.angle_ema)
                cv2.putText(frame, f"Wrist: {self.angle_ema} deg", (10, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0,255,0), 2)
                # 限频发送
                now = time.time()
                if now - self.last_send > self.interval:
                    self.arduino.send_mimic_wrist(self.angle_ema)
                    self.last_send = now
            else:
                cv2.putText(frame, "Show one hand to control wrist...", (10, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

            cv2.putText(frame, "Hotkeys: q=quit, o=auto-rotate(6R)", (10, 60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)
            cv2.imshow('Wrist Rotate Control', frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('o'):
                # 触发 Arduino 端快速左右旋转动作
                self.arduino.send_rotate_6R()

        cap.release()
        cv2.destroyAllWindows()
        self.hands.close()
        self.arduino.close()

if __name__ == '__main__':
    WristController().run()
