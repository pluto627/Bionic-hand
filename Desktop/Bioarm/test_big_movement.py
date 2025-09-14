#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试舵机大幅移动
"""

import time
from servo_controller import HybridServoController

def test_big_movement():
    print("=== 舵机大幅移动测试 ===")
    print("测试舵机是否能进行大幅角度变化")
    
    # 初始化舵机控制器
    print("初始化舵机控制器...")
    servo_controller = HybridServoController(bus_port='/dev/ttyAMA0')
    
    try:
        # 测试第3个舵机（您想要弯曲的舵机）
        servo_id = 3
        print(f"\n--- 测试舵机 {servo_id} 大幅移动 ---")
        
        # 测试不同的角度范围
        test_angles = [
            (0, "0度 - 最左位置"),
            (90, "90度 - 中间位置"), 
            (180, "180度 - 最右位置"),
            (270, "270度 - 最大角度"),
            (90, "90度 - 回到中间")
        ]
        
        for angle, description in test_angles:
            print(f"\n{description}")
            print(f"移动舵机 {servo_id} 到 {angle} 度...")
            
            result = servo_controller.move_servo(servo_id, angle, 2000)  # 2秒内完成
            if result:
                print(f"✅ 舵机 {servo_id} 移动到 {angle} 度成功")
            else:
                print(f"❌ 舵机 {servo_id} 移动到 {angle} 度失败")
            
            # 等待3秒让您观察
            print("等待3秒让您观察...")
            time.sleep(3)
        
        print(f"\n舵机 {servo_id} 测试完成")
        
        # 测试其他舵机
        print(f"\n--- 测试其他舵机 ---")
        for servo_id in [1, 2, 4, 5, 6]:
            print(f"\n测试舵机 {servo_id}...")
            print(f"移动舵机 {servo_id} 到 0 度...")
            servo_controller.move_servo(servo_id, 0, 2000)
            time.sleep(2)
            
            print(f"移动舵机 {servo_id} 到 180 度...")
            servo_controller.move_servo(servo_id, 180, 2000)
            time.sleep(2)
            
            print(f"移动舵机 {servo_id} 到 90 度...")
            servo_controller.move_servo(servo_id, 90, 2000)
            time.sleep(1)
        
        print("\n=== 所有测试完成 ===")
        print("请告诉我哪些舵机有动作，哪些没有动作")
        
    except Exception as e:
        print(f"测试过程中出现错误: {e}")
    finally:
        # 关闭控制器
        servo_controller.close()
        print("控制器已关闭")

if __name__ == "__main__":
    test_big_movement()






