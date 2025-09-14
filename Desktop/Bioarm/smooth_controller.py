#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
平滑控制器模块
提供各种平滑算法以减少舵机抖动
"""

import time
import numpy as np
from collections import deque
from typing import Optional, Tuple


class KalmanFilter:
    """卡尔曼滤波器，用于平滑舵机控制信号"""
    
    def __init__(self, process_variance: float = 1e-3, measurement_variance: float = 1e-1):
        """
        初始化卡尔曼滤波器
        :param process_variance: 过程噪声方差
        :param measurement_variance: 测量噪声方差
        """
        self.process_variance = process_variance
        self.measurement_variance = measurement_variance
        
        # 状态估计
        self.posteri_estimate = 0.0
        self.posteri_error_estimate = 1.0
        
    def update(self, measurement: float) -> float:
        """
        更新滤波器并返回滤波后的值
        :param measurement: 测量值
        :return: 滤波后的值
        """
        # 预测步骤
        priori_estimate = self.posteri_estimate
        priori_error_estimate = self.posteri_error_estimate + self.process_variance
        
        # 更新步骤
        blending_factor = priori_error_estimate / (priori_error_estimate + self.measurement_variance)
        self.posteri_estimate = priori_estimate + blending_factor * (measurement - priori_estimate)
        self.posteri_error_estimate = (1 - blending_factor) * priori_error_estimate
        
        return self.posteri_estimate
        
    def reset(self, initial_value: float = 0.0):
        """重置滤波器"""
        self.posteri_estimate = initial_value
        self.posteri_error_estimate = 1.0


class MovingAverageFilter:
    """移动平均滤波器"""
    
    def __init__(self, window_size: int = 5):
        """
        初始化移动平均滤波器
        :param window_size: 窗口大小
        """
        self.window_size = window_size
        self.window = deque(maxlen=window_size)
        
    def update(self, value: float) -> float:
        """
        更新滤波器并返回平均值
        :param value: 新值
        :return: 平均值
        """
        self.window.append(value)
        return sum(self.window) / len(self.window)
        
    def reset(self):
        """重置滤波器"""
        self.window.clear()


class ExponentialFilter:
    """指数平滑滤波器"""
    
    def __init__(self, alpha: float = 0.3):
        """
        初始化指数平滑滤波器
        :param alpha: 平滑因子 (0-1)，越小越平滑
        """
        self.alpha = np.clip(alpha, 0.0, 1.0)
        self.value = None
        
    def update(self, measurement: float) -> float:
        """
        更新滤波器
        :param measurement: 测量值
        :return: 滤波后的值
        """
        if self.value is None:
            self.value = measurement
        else:
            self.value = self.alpha * measurement + (1 - self.alpha) * self.value
        return self.value
        
    def reset(self, initial_value: float = None):
        """重置滤波器"""
        self.value = initial_value


class AdaptiveFilter:
    """自适应滤波器，根据信号变化率调整平滑程度"""
    
    def __init__(self, min_alpha: float = 0.1, max_alpha: float = 0.8, 
                 threshold: float = 5.0):
        """
        初始化自适应滤波器
        :param min_alpha: 最小平滑因子（信号稳定时）
        :param max_alpha: 最大平滑因子（信号快速变化时）
        :param threshold: 变化率阈值
        """
        self.min_alpha = min_alpha
        self.max_alpha = max_alpha
        self.threshold = threshold
        
        self.value = None
        self.last_measurement = None
        
    def update(self, measurement: float) -> float:
        """
        更新滤波器
        :param measurement: 测量值
        :return: 滤波后的值
        """
        if self.value is None:
            self.value = measurement
            self.last_measurement = measurement
            return self.value
            
        # 计算变化率
        change_rate = abs(measurement - self.last_measurement)
        
        # 根据变化率调整平滑因子
        if change_rate < self.threshold:
            # 信号稳定，使用较小的alpha（更平滑）
            alpha = self.min_alpha
        else:
            # 信号快速变化，使用较大的alpha（更快响应）
            alpha = self.min_alpha + (self.max_alpha - self.min_alpha) * \
                   min(1.0, change_rate / (self.threshold * 3))
                   
        # 应用指数平滑
        self.value = alpha * measurement + (1 - alpha) * self.value
        self.last_measurement = measurement
        
        return self.value
        
    def reset(self):
        """重置滤波器"""
        self.value = None
        self.last_measurement = None


class SmoothServoController:
    """平滑舵机控制器"""
    
    def __init__(self, filter_type: str = 'adaptive'):
        """
        初始化平滑控制器
        :param filter_type: 滤波器类型 ('kalman', 'moving_average', 'exponential', 'adaptive')
        """
        self.filter_type = filter_type
        
        # 为水平和垂直方向创建滤波器
        self.pan_filter = self._create_filter(filter_type)
        self.tilt_filter = self._create_filter(filter_type)
        
        # 死区设置
        self.dead_zone = 3.0  # 度
        
        # 速度限制
        self.max_speed = 30.0  # 度/秒
        self.last_update_time = time.time()
        
        # 加速度限制
        self.max_acceleration = 50.0  # 度/秒²
        self.last_pan_speed = 0.0
        self.last_tilt_speed = 0.0
        
    def _create_filter(self, filter_type: str):
        """创建指定类型的滤波器"""
        if filter_type == 'kalman':
            return KalmanFilter(process_variance=1e-3, measurement_variance=1e-1)
        elif filter_type == 'moving_average':
            return MovingAverageFilter(window_size=5)
        elif filter_type == 'exponential':
            return ExponentialFilter(alpha=0.3)
        elif filter_type == 'adaptive':
            return AdaptiveFilter(min_alpha=0.15, max_alpha=0.7, threshold=5.0)
        else:
            raise ValueError(f"未知的滤波器类型: {filter_type}")
            
    def apply_dead_zone(self, value: float) -> float:
        """应用死区"""
        if abs(value) < self.dead_zone:
            return 0.0
        return value
        
    def limit_speed(self, current: float, target: float, dt: float) -> float:
        """限制速度"""
        if dt <= 0:
            return target
            
        required_speed = (target - current) / dt
        limited_speed = np.clip(required_speed, -self.max_speed, self.max_speed)
        
        return current + limited_speed * dt
        
    def limit_acceleration(self, current_speed: float, target_speed: float, dt: float) -> float:
        """限制加速度"""
        if dt <= 0:
            return target_speed
            
        required_acceleration = (target_speed - current_speed) / dt
        limited_acceleration = np.clip(required_acceleration, 
                                      -self.max_acceleration, 
                                      self.max_acceleration)
        
        return current_speed + limited_acceleration * dt
        
    def smooth_angles(self, pan_target: float, tilt_target: float, 
                     current_pan: float, current_tilt: float) -> Tuple[float, float]:
        """
        平滑角度变化
        :param pan_target: 目标水平角度
        :param tilt_target: 目标垂直角度
        :param current_pan: 当前水平角度
        :param current_tilt: 当前垂直角度
        :return: 平滑后的角度 (pan, tilt)
        """
        current_time = time.time()
        dt = current_time - self.last_update_time
        
        if dt <= 0:
            dt = 0.001
            
        # 应用滤波
        filtered_pan = self.pan_filter.update(pan_target)
        filtered_tilt = self.tilt_filter.update(tilt_target)
        
        # 应用死区
        pan_diff = self.apply_dead_zone(filtered_pan - current_pan)
        tilt_diff = self.apply_dead_zone(filtered_tilt - current_tilt)
        
        # 计算目标速度
        target_pan_speed = pan_diff / dt if dt > 0 else 0
        target_tilt_speed = tilt_diff / dt if dt > 0 else 0
        
        # 限制加速度
        limited_pan_speed = self.limit_acceleration(self.last_pan_speed, target_pan_speed, dt)
        limited_tilt_speed = self.limit_acceleration(self.last_tilt_speed, target_tilt_speed, dt)
        
        # 限制速度
        limited_pan_speed = np.clip(limited_pan_speed, -self.max_speed, self.max_speed)
        limited_tilt_speed = np.clip(limited_tilt_speed, -self.max_speed, self.max_speed)
        
        # 计算新角度
        new_pan = current_pan + limited_pan_speed * dt
        new_tilt = current_tilt + limited_tilt_speed * dt
        
        # 更新状态
        self.last_pan_speed = limited_pan_speed
        self.last_tilt_speed = limited_tilt_speed
        self.last_update_time = current_time
        
        return new_pan, new_tilt
        
    def reset(self):
        """重置控制器"""
        self.pan_filter.reset()
        self.tilt_filter.reset()
        self.last_pan_speed = 0.0
        self.last_tilt_speed = 0.0
        self.last_update_time = time.time()


class VelocityProfileController:
    """速度曲线控制器，实现梯形速度曲线"""
    
    def __init__(self, max_velocity: float = 60.0, acceleration: float = 120.0):
        """
        初始化速度曲线控制器
        :param max_velocity: 最大速度（度/秒）
        :param acceleration: 加速度（度/秒²）
        """
        self.max_velocity = max_velocity
        self.acceleration = acceleration
        
        self.start_position = 0.0
        self.target_position = 0.0
        self.current_position = 0.0
        self.current_velocity = 0.0
        self.start_time = 0.0
        self.is_moving = False
        
    def start_move(self, current: float, target: float):
        """开始移动"""
        self.start_position = current
        self.target_position = target
        self.current_position = current
        self.current_velocity = 0.0
        self.start_time = time.time()
        self.is_moving = True
        
    def update(self) -> Tuple[float, bool]:
        """
        更新位置
        :return: (当前位置, 是否完成)
        """
        if not self.is_moving:
            return self.current_position, True
            
        current_time = time.time()
        elapsed_time = current_time - self.start_time
        
        distance = self.target_position - self.start_position
        direction = np.sign(distance)
        total_distance = abs(distance)
        
        # 计算加速和减速距离
        accel_distance = (self.max_velocity ** 2) / (2 * self.acceleration)
        
        if total_distance <= 2 * accel_distance:
            # 三角形速度曲线（距离太短，无法达到最大速度）
            peak_velocity = np.sqrt(total_distance * self.acceleration)
            accel_time = peak_velocity / self.acceleration
            
            if elapsed_time <= accel_time:
                # 加速阶段
                self.current_velocity = self.acceleration * elapsed_time
                self.current_position = self.start_position + direction * 0.5 * self.acceleration * elapsed_time ** 2
            elif elapsed_time <= 2 * accel_time:
                # 减速阶段
                decel_time = elapsed_time - accel_time
                self.current_velocity = peak_velocity - self.acceleration * decel_time
                self.current_position = self.start_position + direction * (
                    accel_distance + peak_velocity * decel_time - 0.5 * self.acceleration * decel_time ** 2
                )
            else:
                # 完成
                self.current_position = self.target_position
                self.current_velocity = 0.0
                self.is_moving = False
        else:
            # 梯形速度曲线
            cruise_distance = total_distance - 2 * accel_distance
            accel_time = self.max_velocity / self.acceleration
            cruise_time = cruise_distance / self.max_velocity
            total_time = 2 * accel_time + cruise_time
            
            if elapsed_time <= accel_time:
                # 加速阶段
                self.current_velocity = self.acceleration * elapsed_time
                self.current_position = self.start_position + direction * 0.5 * self.acceleration * elapsed_time ** 2
            elif elapsed_time <= accel_time + cruise_time:
                # 匀速阶段
                cruise_elapsed = elapsed_time - accel_time
                self.current_velocity = self.max_velocity
                self.current_position = self.start_position + direction * (
                    accel_distance + self.max_velocity * cruise_elapsed
                )
            elif elapsed_time <= total_time:
                # 减速阶段
                decel_time = elapsed_time - accel_time - cruise_time
                self.current_velocity = self.max_velocity - self.acceleration * decel_time
                self.current_position = self.start_position + direction * (
                    accel_distance + cruise_distance + 
                    self.max_velocity * decel_time - 0.5 * self.acceleration * decel_time ** 2
                )
            else:
                # 完成
                self.current_position = self.target_position
                self.current_velocity = 0.0
                self.is_moving = False
                
        return self.current_position, not self.is_moving


if __name__ == "__main__":
    # 测试代码
    import matplotlib.pyplot as plt
    
    print("测试平滑控制器...")
    
    # 创建不同类型的滤波器
    filters = {
        'Kalman': KalmanFilter(),
        'Moving Average': MovingAverageFilter(window_size=5),
        'Exponential': ExponentialFilter(alpha=0.3),
        'Adaptive': AdaptiveFilter()
    }
    
    # 生成测试信号（带噪声的正弦波）
    t = np.linspace(0, 4 * np.pi, 200)
    clean_signal = 50 * np.sin(t) + 90
    noise = np.random.normal(0, 5, len(t))
    noisy_signal = clean_signal + noise
    
    # 应用滤波器
    results = {}
    for name, filter_obj in filters.items():
        filtered = []
        for value in noisy_signal:
            filtered.append(filter_obj.update(value))
        results[name] = filtered
        
    # 绘制结果
    plt.figure(figsize=(12, 8))
    
    plt.subplot(2, 1, 1)
    plt.plot(t, noisy_signal, 'gray', alpha=0.5, label='Noisy Signal')
    plt.plot(t, clean_signal, 'black', linewidth=2, label='Clean Signal')
    for name, filtered in results.items():
        plt.plot(t, filtered, label=name)
    plt.legend()
    plt.title('Filter Comparison')
    plt.xlabel('Time')
    plt.ylabel('Angle (degrees)')
    plt.grid(True)
    
    # 测试速度曲线控制器
    plt.subplot(2, 1, 2)
    controller = VelocityProfileController(max_velocity=60, acceleration=120)
    controller.start_move(0, 180)
    
    positions = []
    times = []
    dt = 0.01
    
    while True:
        pos, done = controller.update()
        positions.append(pos)
        times.append(len(positions) * dt)
        if done:
            break
        time.sleep(dt)
        
    plt.plot(times, positions)
    plt.title('Velocity Profile Controller')
    plt.xlabel('Time (s)')
    plt.ylabel('Position (degrees)')
    plt.grid(True)
    
    plt.tight_layout()
    plt.savefig('smooth_control_test.png')
    print("测试结果已保存到 smooth_control_test.png")









