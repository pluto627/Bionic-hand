#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试不同型号舵机的控制参数
ZP25D 和 ZP15D 舵机测试
"""

import time
from servo_controller import HybridServoController

def test_servo_types():
    print("=== 舵机型号测试 ===")
    print("测试 ZP25D 和 ZP15D 舵机")
    
    # 初始化舵机控制器
    print("初始化舵机控制器...")
    servo_controller = HybridServoController(bus_port='/dev/ttyAMA0')
    
    try:
        # 测试每个舵机的基本功能
        print("\n开始测试各个舵机...")
        
        for servo_id in range(1, 7):
            print(f"\n--- 测试舵机 {servo_id} ---")
            
            # 读取当前位置
            current_pos = servo_controller.bus_controller.read_position(servo_id)
            if current_pos is not None:
                print(f"舵机 {servo_id} 当前位置: {current_pos:.1f}度")
            else:
                print(f"舵机 {servo_id} 无法读取位置")
            
            # 测试小角度移动
            print(f"测试舵机 {servo_id} 小角度移动...")
            
            # 先移动到90度
            print(f"移动舵机 {servo_id} 到90度...")
            result = servo_controller.move_servo(servo_id, 90, 1000)
            if result:
                print(f"舵机 {servo_id} 移动到90度成功")
            else:
                print(f"舵机 {servo_id} 移动到90度失败")
            
            time.sleep(2)
            
            # 测试移动到不同角度
            test_angles = [60, 120, 90]
            for angle in test_angles:
                print(f"移动舵机 {servo_id} 到{angle}度...")
                result = servo_controller.move_servo(servo_id, angle, 500)
                if result:
                    print(f"舵机 {servo_id} 移动到{angle}度成功")
                    time.sleep(1)
                else:
                    print(f"舵机 {servo_id} 移动到{angle}度失败")
            
            # 读取最终位置
            final_pos = servo_controller.bus_controller.read_position(servo_id)
            if final_pos is not None:
                print(f"舵机 {servo_id} 最终位置: {final_pos:.1f}度")
            
            print(f"舵机 {servo_id} 测试完成")
            time.sleep(1)
        
        print("\n=== 测试完成 ===")
        print("请观察哪些舵机有动作，哪些没有动作")
        print("这将帮助我们确定舵机型号和ID映射")
        
    except Exception as e:
        print(f"测试过程中出现错误: {e}")
    finally:
        # 关闭控制器
        servo_controller.close()
        print("控制器已关闭")

if __name__ == "__main__":
    test_servo_types()






