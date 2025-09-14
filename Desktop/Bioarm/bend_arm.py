#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
机械臂弯曲90度控制脚本
"""

import time
from servo_controller import HybridServoController

def bend_arm_90_degrees():
    print("=== 机械臂弯曲90度控制 ===")
    
    # 初始化舵机控制器
    print("初始化舵机控制器...")
    servo_controller = HybridServoController(bus_port='/dev/ttyAMA0')
    
    try:
        # 首先将所有舵机移动到初始位置
        print("设置所有舵机到初始位置...")
        initial_positions = {
            1: 150,  # 底座
            2: 150,  # 第2关节
            3: 90,   # 第3关节（要弯曲的关节）
            4: 150,  # 第4关节
            5: 150,  # 第5关节
            6: 150,  # 夹爪
        }
        
        for servo_num, angle in initial_positions.items():
            print(f"设置舵机{servo_num}到{angle}度...")
            servo_controller.move_servo(servo_num, angle, 1000)
            time.sleep(0.5)
        
        print("初始位置设置完成")
        time.sleep(2)
        
        # 现在弯曲第3个舵机到90度（相对于初始位置）
        print("\n开始弯曲第3个舵机...")
        
        # 方法1：直接设置到90度
        print("方法1：直接设置第3个舵机到90度...")
        servo_controller.move_servo(3, 90, 2000)  # 2秒内完成
        time.sleep(3)
        
        # 检查当前位置
        current_pos = servo_controller.bus_controller.read_position(3)
        if current_pos:
            print(f"第3个舵机当前位置: {current_pos:.1f}度")
        
        print("\n弯曲完成！")
        print("第3个舵机已弯曲到90度位置")
        
        # 保持5秒让您观察
        print("保持5秒让您观察...")
        time.sleep(5)
        
        # 询问是否要复位
        print("\n是否要复位到初始位置？(y/n)")
        # 由于是脚本运行，我们自动复位
        print("自动复位到初始位置...")
        servo_controller.move_servo(3, 150, 2000)
        time.sleep(3)
        print("复位完成")
        
    except Exception as e:
        print(f"控制过程中出现错误: {e}")
    finally:
        # 关闭控制器
        servo_controller.close()
        print("控制器已关闭")

if __name__ == "__main__":
    bend_arm_90_degrees()
