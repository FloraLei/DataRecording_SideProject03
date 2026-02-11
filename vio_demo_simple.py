#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VIO演示 - 简化版（用于测试相机和IMU是否正常）
"""

import cv2
import numpy as np
import time
import sys

# 尝试导入IMU模块
try:
    from imu_reader import IMUReader
    IMU_AVAILABLE = True
except Exception as e:
    print(f"⚠ IMU模块不可用: {e}")
    IMU_AVAILABLE = False


def find_available_cameras():
    """查找可用的相机设备"""
    available = []
    print("扫描相机设备...")
    for i in range(8):
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            ret, frame = cap.read()
            if ret and frame is not None:
                available.append(i)
                print(f"  ✓ 找到相机: /dev/video{i} ({frame.shape[1]}x{frame.shape[0]})")
            cap.release()
    return available


def test_stereo_camera(left_id, right_id):
    """测试双目相机"""
    print(f"\n测试双目相机: 左={left_id}, 右={right_id}")
    
    # 打开相机
    left_cap = cv2.VideoCapture(left_id)
    right_cap = cv2.VideoCapture(right_id)
    
    if not left_cap.isOpened():
        print(f"✗ 无法打开左相机 (ID: {left_id})")
        return False
    
    if not right_cap.isOpened():
        print(f"✗ 无法打开右相机 (ID: {right_id})")
        left_cap.release()
        return False
    
    # 设置分辨率
    for cap in [left_cap, right_cap]:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    
    print("✓ 双目相机已打开")
    print("\n按键说明:")
    print("  'q' - 退出")
    print("  's' - 保存当前帧")
    print("")
    
    # ORB特征检测器
    orb = cv2.ORB_create(nfeatures=500)
    
    frame_count = 0
    start_time = time.time()
    
    try:
        while True:
            # 读取图像
            ret_left, left_frame = left_cap.read()
            ret_right, right_frame = right_cap.read()
            
            if not ret_left or not ret_right:
                print("✗ 无法读取图像")
                break
            
            if left_frame is None or right_frame is None:
                continue
            
            # 转灰度
            left_gray = cv2.cvtColor(left_frame, cv2.COLOR_BGR2GRAY)
            right_gray = cv2.cvtColor(right_frame, cv2.COLOR_BGR2GRAY)
            
            # 检测特征点
            kp_left, des_left = orb.detectAndCompute(left_gray, None)
            kp_right, des_right = orb.detectAndCompute(right_gray, None)
            
            # 确保两个图像尺寸相同（调整到相同高度）
            h_left, w_left = left_frame.shape[:2]
            h_right, w_right = right_frame.shape[:2]
            
            # 使用较小的高度
            target_height = min(h_left, h_right)
            
            if h_left != target_height:
                left_frame = cv2.resize(left_frame, (int(w_left * target_height / h_left), target_height))
                left_gray = cv2.cvtColor(left_frame, cv2.COLOR_BGR2GRAY)
                kp_left, des_left = orb.detectAndCompute(left_gray, None)
            
            if h_right != target_height:
                right_frame = cv2.resize(right_frame, (int(w_right * target_height / h_right), target_height))
                right_gray = cv2.cvtColor(right_frame, cv2.COLOR_BGR2GRAY)
                kp_right, des_right = orb.detectAndCompute(right_gray, None)
            
            # 绘制特征点
            left_vis = cv2.drawKeypoints(left_frame, kp_left, None, color=(0, 255, 0))
            right_vis = cv2.drawKeypoints(right_frame, kp_right, None, color=(0, 255, 0))
            
            # 特征匹配
            num_matches = 0
            if des_left is not None and des_right is not None and len(des_left) > 0 and len(des_right) > 0:
                bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
                matches = bf.match(des_left, des_right)
                num_matches = len(matches)
            
            # 计算FPS
            frame_count += 1
            if frame_count % 30 == 0:
                elapsed = time.time() - start_time
                fps = frame_count / elapsed
            else:
                fps = 0
            
            # 添加信息
            info_left = f"Left Camera | Features: {len(kp_left)}"
            info_right = f"Right Camera | Features: {len(kp_right)}"
            info_match = f"Matches: {num_matches} | FPS: {fps:.1f}" if fps > 0 else f"Matches: {num_matches}"
            
            cv2.putText(left_vis, info_left, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            cv2.putText(right_vis, info_right, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            
            # 合并显示（现在两个图像高度相同）
            combined = np.hstack([left_vis, right_vis])
            cv2.putText(combined, info_match, (10, combined.shape[0] - 20), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            
            cv2.imshow("VIO Demo - Stereo Camera", combined)
            
            # 按键处理
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('s'):
                filename = f"vio_demo_{frame_count:06d}.jpg"
                cv2.imwrite(filename, combined)
                print(f"已保存: {filename}")
    
    except KeyboardInterrupt:
        print("\n用户中断")
    
    finally:
        left_cap.release()
        right_cap.release()
        cv2.destroyAllWindows()
    
    return True


def test_imu():
    """测试IMU"""
    if not IMU_AVAILABLE:
        print("\n⚠ IMU模块不可用，跳过IMU测试")
        return False
    
    print("\n测试IMU连接...")
    
    try:
        imu = IMUReader(port='/dev/ttyUSB0', baudrate=9600, mode='serial')
        imu.start()
        
        print("等待IMU数据...")
        time.sleep(2)
        
        # 读取几个样本
        for i in range(5):
            data = imu.read(timeout=1.0)
            if data:
                print(f"✓ IMU数据 #{i+1}:")
                print(f"  加速度: [{data.accel_x:7.3f}, {data.accel_y:7.3f}, {data.accel_z:7.3f}] m/s²")
                print(f"  角速度: [{data.gyro_x:7.4f}, {data.gyro_y:7.4f}, {data.gyro_z:7.4f}] rad/s")
            else:
                print(f"✗ 未收到IMU数据")
        
        imu.stop()
        return True
        
    except Exception as e:
        print(f"✗ IMU测试失败: {e}")
        return False


def main():
    """主函数"""
    print("=" * 60)
    print("VIO系统演示 - 简化版")
    print("=" * 60)
    
    # 查找相机
    cameras = find_available_cameras()
    
    if len(cameras) < 2:
        print(f"\n✗ 只找到 {len(cameras)} 个相机，VIO需要至少2个")
        print("\n可选操作:")
        print("  1. 连接外接USB相机")
        print("  2. 使用单目模式（暂不支持）")
        sys.exit(1)
    
    print(f"\n✓ 找到 {len(cameras)} 个可用相机: {cameras}")
    
    # 选择相机
    if len(cameras) >= 2:
        left_id = cameras[0]
        right_id = cameras[1]
        print(f"\n将使用: 左相机={left_id}, 右相机={right_id}")
    
    # 测试IMU（可选）
    if IMU_AVAILABLE:
        test_imu_now = input("\n是否测试IMU? [y/N]: ").strip().lower()
        if test_imu_now == 'y':
            test_imu()
    
    # 运行双目相机测试
    input("\n按回车键开始双目相机测试...")
    test_stereo_camera(left_id, right_id)
    
    print("\n测试完成！")


if __name__ == "__main__":
    main()
