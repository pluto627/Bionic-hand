#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
安全管理模块
提供舵机安全限位、碰撞检测和异常处理功能
"""

import time
import threading
import logging
from typing import Dict, Tuple, Optional, Callable
from dataclasses import dataclass
import numpy as np


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class ServoLimits:
    """舵机限位配置"""
    servo_id: int
    min_angle: float
    max_angle: float
    max_speed: float  # 度/秒
    max_torque: float  # 百分比
    safe_position: float  # 安全位置


class SafetyManager:
    """安全管理器"""
    
    # 默认舵机限位配置
    DEFAULT_SERVO_LIMITS = {
        1: ServoLimits(1, 0, 300, 60, 80, 150),     # 底座
        2: ServoLimits(2, 30, 270, 60, 80, 150),    # 第2关节
        3: ServoLimits(3, 30, 150, 60, 80, 90),     # 第3关节（人脸追踪）
        4: ServoLimits(4, 30, 270, 60, 80, 150),    # 第4关节
        5: ServoLimits(5, 30, 270, 60, 80, 150),    # 第5关节
        6: ServoLimits(6, 30, 270, 60, 80, 150),    # 夹爪
    }
    
    def __init__(self, servo_limits: Dict[int, ServoLimits] = None):
        """
        初始化安全管理器
        :param servo_limits: 舵机限位配置
        """
        self.servo_limits = servo_limits or self.DEFAULT_SERVO_LIMITS
        
        # 当前舵机状态
        self.servo_positions = {}
        self.servo_speeds = {}
        self.last_positions = {}
        self.last_update_time = {}
        
        # 安全状态
        self.emergency_stop = False
        self.safety_violations = []
        self.error_count = {}
        self.max_errors = 5  # 最大错误次数
        
        # 监控线程
        self.monitoring = False
        self.monitor_thread = None
        
        # 回调函数
        self.emergency_callback = None
        self.violation_callback = None
        
    def set_emergency_callback(self, callback: Callable):
        """设置紧急停止回调函数"""
        self.emergency_callback = callback
        
    def set_violation_callback(self, callback: Callable):
        """设置违规回调函数"""
        self.violation_callback = callback
        
    def check_angle_limits(self, servo_id: int, angle: float) -> Tuple[bool, float]:
        """
        检查角度是否在安全范围内
        :param servo_id: 舵机ID
        :param angle: 目标角度
        :return: (是否安全, 限制后的角度)
        """
        if servo_id not in self.servo_limits:
            logger.warning(f"舵机 {servo_id} 没有配置限位")
            return True, angle
            
        limits = self.servo_limits[servo_id]
        
        # 检查并限制角度
        if angle < limits.min_angle:
            logger.warning(f"舵机 {servo_id} 角度 {angle} 低于最小值 {limits.min_angle}")
            return False, limits.min_angle
        elif angle > limits.max_angle:
            logger.warning(f"舵机 {servo_id} 角度 {angle} 超过最大值 {limits.max_angle}")
            return False, limits.max_angle
            
        return True, angle
        
    def check_speed_limit(self, servo_id: int, current_angle: float, 
                         target_angle: float, time_ms: int) -> Tuple[bool, int]:
        """
        检查速度是否在安全范围内
        :param servo_id: 舵机ID
        :param current_angle: 当前角度
        :param target_angle: 目标角度
        :param time_ms: 移动时间（毫秒）
        :return: (是否安全, 调整后的时间)
        """
        if servo_id not in self.servo_limits:
            return True, time_ms
            
        limits = self.servo_limits[servo_id]
        angle_diff = abs(target_angle - current_angle)
        
        # 计算所需速度
        if time_ms > 0:
            required_speed = angle_diff / (time_ms / 1000.0)
        else:
            required_speed = float('inf')
            
        # 检查速度限制
        if required_speed > limits.max_speed:
            # 计算安全的移动时间
            safe_time_ms = int((angle_diff / limits.max_speed) * 1000)
            logger.warning(f"舵机 {servo_id} 速度 {required_speed:.1f}°/s 超过限制 {limits.max_speed}°/s")
            logger.info(f"调整移动时间从 {time_ms}ms 到 {safe_time_ms}ms")
            return False, safe_time_ms
            
        return True, time_ms
        
    def validate_movement(self, servo_id: int, target_angle: float, 
                         speed: int = 500) -> Tuple[float, int]:
        """
        验证并调整舵机移动参数
        :param servo_id: 舵机ID
        :param target_angle: 目标角度
        :param speed: 移动速度（时间ms）
        :return: (安全角度, 安全速度)
        """
        if self.emergency_stop:
            logger.error("紧急停止状态，禁止移动")
            raise Exception("Emergency stop activated")
            
        # 检查角度限制
        safe, safe_angle = self.check_angle_limits(servo_id, target_angle)
        if not safe:
            self._record_violation(servo_id, f"角度超限: {target_angle}")
            
        # 获取当前位置
        current_angle = self.servo_positions.get(servo_id, 90)
        
        # 检查速度限制
        safe, safe_speed = self.check_speed_limit(servo_id, current_angle, safe_angle, speed)
        if not safe:
            self._record_violation(servo_id, f"速度超限")
            
        return safe_angle, safe_speed
        
    def update_position(self, servo_id: int, position: float):
        """更新舵机位置"""
        current_time = time.time()
        
        # 计算速度
        if servo_id in self.last_positions and servo_id in self.last_update_time:
            dt = current_time - self.last_update_time[servo_id]
            if dt > 0:
                speed = abs(position - self.last_positions[servo_id]) / dt
                self.servo_speeds[servo_id] = speed
                
        # 更新状态
        self.servo_positions[servo_id] = position
        self.last_positions[servo_id] = position
        self.last_update_time[servo_id] = current_time
        
    def check_collision_risk(self) -> bool:
        """
        检查碰撞风险
        :return: 是否存在碰撞风险
        """
        # 这里可以实现更复杂的碰撞检测逻辑
        # 例如检查多个关节的组合角度是否会导致自碰撞
        
        # 示例：检查第2和第3关节的组合
        if 2 in self.servo_positions and 3 in self.servo_positions:
            joint2_angle = self.servo_positions[2]
            joint3_angle = self.servo_positions[3]
            
            # 简单的碰撞规则示例
            if joint2_angle < 45 and joint3_angle > 135:
                logger.warning("检测到潜在碰撞风险：关节2和3角度组合不安全")
                return True
                
        return False
        
    def _record_violation(self, servo_id: int, violation: str):
        """记录违规"""
        timestamp = time.time()
        self.safety_violations.append({
            'time': timestamp,
            'servo_id': servo_id,
            'violation': violation
        })
        
        # 更新错误计数
        if servo_id not in self.error_count:
            self.error_count[servo_id] = 0
        self.error_count[servo_id] += 1
        
        # 检查是否需要触发紧急停止
        if self.error_count[servo_id] >= self.max_errors:
            logger.error(f"舵机 {servo_id} 错误次数超限，触发紧急停止")
            self.trigger_emergency_stop()
            
        # 调用违规回调
        if self.violation_callback:
            self.violation_callback(servo_id, violation)
            
    def trigger_emergency_stop(self):
        """触发紧急停止"""
        logger.critical("触发紧急停止！")
        self.emergency_stop = True
        
        # 调用紧急停止回调
        if self.emergency_callback:
            self.emergency_callback()
            
    def reset_emergency_stop(self):
        """重置紧急停止"""
        logger.info("重置紧急停止状态")
        self.emergency_stop = False
        self.error_count.clear()
        
    def move_to_safe_position(self, servo_controller):
        """
        将所有舵机移动到安全位置
        :param servo_controller: 舵机控制器实例
        """
        logger.info("移动所有舵机到安全位置...")
        
        for servo_id, limits in self.servo_limits.items():
            try:
                servo_controller.move_servo(servo_id, limits.safe_position, 2000)
                time.sleep(0.1)
            except Exception as e:
                logger.error(f"移动舵机 {servo_id} 到安全位置失败: {e}")
                
    def start_monitoring(self, interval: float = 0.1):
        """
        启动安全监控
        :param interval: 监控间隔（秒）
        """
        if self.monitoring:
            logger.warning("安全监控已经在运行")
            return
            
        self.monitoring = True
        self.monitor_thread = threading.Thread(
            target=self._monitoring_loop,
            args=(interval,),
            daemon=True
        )
        self.monitor_thread.start()
        logger.info("安全监控已启动")
        
    def _monitoring_loop(self, interval: float):
        """监控循环"""
        while self.monitoring:
            try:
                # 检查碰撞风险
                if self.check_collision_risk():
                    self._record_violation(0, "碰撞风险")
                    
                # 检查速度异常
                for servo_id, speed in self.servo_speeds.items():
                    if servo_id in self.servo_limits:
                        max_speed = self.servo_limits[servo_id].max_speed
                        if speed > max_speed * 1.5:  # 150%超速
                            logger.warning(f"舵机 {servo_id} 速度异常: {speed:.1f}°/s")
                            self._record_violation(servo_id, f"速度异常: {speed:.1f}°/s")
                            
                time.sleep(interval)
                
            except Exception as e:
                logger.error(f"监控循环错误: {e}")
                
    def stop_monitoring(self):
        """停止安全监控"""
        self.monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=1)
        logger.info("安全监控已停止")
        
    def get_status(self) -> Dict:
        """获取安全状态"""
        return {
            'emergency_stop': self.emergency_stop,
            'violations_count': len(self.safety_violations),
            'error_counts': self.error_count.copy(),
            'servo_positions': self.servo_positions.copy(),
            'servo_speeds': self.servo_speeds.copy()
        }
        
    def clear_violations(self):
        """清除违规记录"""
        self.safety_violations.clear()
        self.error_count.clear()
        logger.info("违规记录已清除")


class ExceptionHandler:
    """异常处理器"""
    
    def __init__(self):
        self.handlers = {}
        self.default_handler = self._default_exception_handler
        
    def register_handler(self, exception_type: type, handler: Callable):
        """注册异常处理器"""
        self.handlers[exception_type] = handler
        
    def handle_exception(self, exception: Exception, context: Dict = None):
        """处理异常"""
        exception_type = type(exception)
        
        # 查找对应的处理器
        handler = self.handlers.get(exception_type, self.default_handler)
        
        try:
            handler(exception, context)
        except Exception as e:
            logger.error(f"异常处理器执行失败: {e}")
            self.default_handler(exception, context)
            
    def _default_exception_handler(self, exception: Exception, context: Dict = None):
        """默认异常处理器"""
        logger.error(f"未处理的异常: {exception}")
        if context:
            logger.error(f"上下文: {context}")
            

class SafeServoController:
    """带安全保护的舵机控制器包装类"""
    
    def __init__(self, servo_controller, safety_manager: SafetyManager):
        """
        初始化安全舵机控制器
        :param servo_controller: 原始舵机控制器
        :param safety_manager: 安全管理器
        """
        self.servo_controller = servo_controller
        self.safety_manager = safety_manager
        
    def move_servo(self, servo_id: int, angle: float, speed: int = 500) -> bool:
        """
        安全移动舵机
        :param servo_id: 舵机ID
        :param angle: 目标角度
        :param speed: 移动速度
        :return: 是否成功
        """
        try:
            # 验证移动参数
            safe_angle, safe_speed = self.safety_manager.validate_movement(
                servo_id, angle, speed
            )
            
            # 执行移动
            result = self.servo_controller.move_servo(servo_id, safe_angle, safe_speed)
            
            # 更新位置
            if result:
                self.safety_manager.update_position(servo_id, safe_angle)
                
            return result
            
        except Exception as e:
            logger.error(f"移动舵机 {servo_id} 失败: {e}")
            return False
            
    def emergency_stop(self):
        """紧急停止所有舵机"""
        logger.critical("执行紧急停止")
        self.safety_manager.trigger_emergency_stop()
        
        # 停止所有舵机（保持当前位置）
        for servo_id in range(1, 7):
            try:
                current_pos = self.safety_manager.servo_positions.get(servo_id, 90)
                self.servo_controller.move_servo(servo_id, current_pos, 0)
            except Exception as e:
                logger.error(f"停止舵机 {servo_id} 失败: {e}")
                
    def move_to_safe_position(self):
        """移动到安全位置"""
        self.safety_manager.move_to_safe_position(self.servo_controller)
        
    def reset(self):
        """重置安全状态"""
        self.safety_manager.reset_emergency_stop()
        
    def close(self):
        """关闭控制器"""
        self.servo_controller.close()
        self.safety_manager.stop_monitoring()
        

if __name__ == "__main__":
    # 测试代码
    print("测试安全管理器...")
    
    # 创建安全管理器
    safety_mgr = SafetyManager()
    
    # 测试角度限制
    print("\n测试角度限制:")
    safe, angle = safety_mgr.check_angle_limits(3, 200)
    print(f"舵机3, 200度: 安全={safe}, 调整后={angle}")
    
    safe, angle = safety_mgr.check_angle_limits(3, 90)
    print(f"舵机3, 90度: 安全={safe}, 调整后={angle}")
    
    # 测试速度限制
    print("\n测试速度限制:")
    safe, time_ms = safety_mgr.check_speed_limit(3, 90, 150, 500)
    print(f"60度/500ms: 安全={safe}, 调整后={time_ms}ms")
    
    safe, time_ms = safety_mgr.check_speed_limit(3, 90, 150, 100)
    print(f"60度/100ms: 安全={safe}, 调整后={time_ms}ms")
    
    # 测试监控
    print("\n启动安全监控...")
    safety_mgr.start_monitoring()
    
    # 模拟舵机移动
    for i in range(5):
        safety_mgr.update_position(3, 90 + i * 10)
        time.sleep(0.1)
        
    print("安全状态:", safety_mgr.get_status())
    
    safety_mgr.stop_monitoring()
    print("测试完成")
