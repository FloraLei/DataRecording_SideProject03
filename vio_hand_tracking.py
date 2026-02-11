#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VIO + 手部姿态检测系统
结合视觉惯性里程计和手部姿态识别

功能：
1. 双目相机 + IMU数据采集
2. 手部关键点检测
3. 手指角度计算（夹爪姿态）
4. 双目测距（手部3D位置）
5. 实时可视化
"""

import cv2
import numpy as np
import time
import threading
import queue
from datetime import datetime
from pathlib import Path

# 导入本地模块
from stereo_camera import StereoCamera
from hand_detector import HandDetector
from imu_reader import IMUReader, IMUData
from config import Config


class VIOHandTrackingSystem:
    """VIO + 手部追踪系统"""
    
    def __init__(self):
        """初始化系统"""
        print("=" * 60)
        print("VIO + 手部姿态检测系统")
        print("=" * 60)
        
        # 初始化双目相机
        self.stereo_camera = StereoCamera(
            left_cam_id=Config.LEFT_CAMERA_ID,
            right_cam_id=Config.RIGHT_CAMERA_ID,
            baseline=Config.BASELINE,
            enable_sync=True,
            sync_mode="software"
        )
        
        # 初始化手部检测器（左右相机各一个）
        self.left_hand_detector = HandDetector(
            detection_confidence=Config.DETECTION_CONFIDENCE,
            tracking_confidence=Config.TRACKING_CONFIDENCE,
            max_num_hands=Config.MAX_NUM_HANDS
        )
        self.right_hand_detector = HandDetector(
            detection_confidence=Config.DETECTION_CONFIDENCE,
            tracking_confidence=Config.TRACKING_CONFIDENCE,
            max_num_hands=Config.MAX_NUM_HANDS
        )
        
        # 初始化IMU（可选）
        self.enable_imu = True
        self.imu_reader = None
        try:
            self.imu_reader = IMUReader(
                port=Config.IMU_PORT,
                baudrate=Config.IMU_BAUDRATE,
                mode='serial'
            )
        except Exception as e:
            print(f"⚠ IMU初始化失败: {e}")
            self.enable_imu = False
        
        # 数据队列
        self.sync_data_queue = queue.Queue(maxsize=100)
        self.running = False
        
        # 统计信息
        self.frame_count = 0
        self.start_time = time.time()
        
    def start(self):
        """启动系统"""
        # 打开相机
        if not self.stereo_camera.open():
            print("✗ 相机打开失败")
            return False
        
        # 启动IMU
        if self.enable_imu and self.imu_reader:
            self.imu_reader.start()
            print("✓ IMU已启动")
            time.sleep(2)  # 等待IMU稳定
        
        self.running = True
        print("✓ 系统启动成功")
        return True
    
    def detect_hand_3d_position(self, left_hands, right_hands):
        """
        计算手部3D位置（基于双目视差）
        
        Args:
            left_hands: 左相机检测到的手部列表
            right_hands: 右相机检测到的手部列表
            
        Returns:
            手部3D位置信息列表
        """
        hand_3d_positions = []
        
        if not left_hands or not right_hands:
            return hand_3d_positions
        
        # 尝试匹配左右相机中的手
        for left_hand in left_hands:
            left_wrist = left_hand['landmarks'][0]  # 手腕位置
            
            for right_hand in right_hands:
                right_wrist = right_hand['landmarks'][0]
                
                # 简单匹配：检查y坐标是否接近（手腕应该在相似高度）
                if abs(left_wrist['y'] - right_wrist['y']) < 50:
                    # 计算视差
                    disparity = abs(left_wrist['x'] - right_wrist['x'])
                    
                    if disparity > 1:  # 避免除零
                        # 距离公式: Z = (baseline * focal_length) / disparity
                        # baseline单位: cm, 转换为米
                        baseline_m = Config.BASELINE / 100.0
                        distance_m = (baseline_m * Config.FOCAL_LENGTH) / disparity
                        distance_cm = distance_m * 100
                        
                        # 计算3D坐标（相对于左相机）
                        # 这里使用简化的针孔相机模型
                        x_3d = (left_wrist['x'] - Config.CAMERA_WIDTH/2) * distance_m / Config.FOCAL_LENGTH
                        y_3d = (left_wrist['y'] - Config.CAMERA_HEIGHT/2) * distance_m / Config.FOCAL_LENGTH
                        z_3d = distance_m
                        
                        hand_3d_positions.append({
                            'handedness': left_hand['handedness'],
                            'distance_cm': distance_cm,
                            'position_3d': (x_3d, y_3d, z_3d),
                            'disparity': disparity,
                            'left_hand': left_hand,
                            'right_hand': right_hand
                        })
        
        return hand_3d_positions
    
    def draw_hand_info(self, frame, hands, hand_3d_positions=None, is_left=True):
        """
        在画面上绘制手部信息
        
        Args:
            frame: 输入图像
            hands: 检测到的手部列表
            hand_3d_positions: 3D位置信息（可选）
            is_left: 是否为左相机
        """
        if not hands:
            return frame
        
        for idx, hand in enumerate(hands):
            # 绘制关键点和连线
            landmarks = hand['raw_landmarks']
            self.left_hand_detector.mp_drawing.draw_landmarks(
                frame,
                landmarks,
                self.left_hand_detector.mp_hands.HAND_CONNECTIONS,
                self.left_hand_detector.mp_drawing_styles.get_default_hand_landmarks_style(),
                self.left_hand_detector.mp_drawing_styles.get_default_hand_connections_style()
            )
            
            # 显示手部信息
            wrist = hand['landmarks'][0]
            info_x = int(wrist['x'])
            info_y = int(wrist['y']) - 40
            
            # 手部类型（左/右手）
            handedness_text = f"{hand['handedness']} Hand"
            cv2.putText(frame, handedness_text, (info_x, info_y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            
            # 手指角度（夹爪姿态）
            angles = hand['angles']
            y_offset = info_y + 25
            
            # 显示关键手指角度
            key_fingers = ['Thumb', 'Index', 'Middle']
            for finger_name in key_fingers:
                if finger_name in angles:
                    angle_text = f"{finger_name}: {angles[finger_name]:.0f}°"
                    cv2.putText(frame, angle_text, (info_x, y_offset),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
                    y_offset += 20
            
            # 显示3D位置信息（仅在左相机画面）
            if is_left and hand_3d_positions:
                for pos_info in hand_3d_positions:
                    if pos_info['left_hand'] == hand:
                        distance_text = f"Distance: {pos_info['distance_cm']:.1f} cm"
                        cv2.putText(frame, distance_text, (info_x, y_offset),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
                        
                        # 3D坐标
                        x, y, z = pos_info['position_3d']
                        coord_text = f"3D: ({x:.2f}, {y:.2f}, {z:.2f})m"
                        cv2.putText(frame, coord_text, (info_x, y_offset + 25),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 200, 255), 1)
        
        return frame
    
    def process_frame(self):
        """处理单帧数据"""
        # 读取双目图像
        left_frame, right_frame = self.stereo_camera.read()
        if left_frame is None or right_frame is None:
            return None
        
        # 检测手部
        left_hands = self.left_hand_detector.detect(left_frame)
        right_hands = self.right_hand_detector.detect(right_frame)
        
        # 计算3D位置
        hand_3d_positions = self.detect_hand_3d_position(left_hands, right_hands)
        
        # 绘制手部信息
        left_vis = self.draw_hand_info(left_frame.copy(), left_hands, hand_3d_positions, is_left=True)
        right_vis = self.draw_hand_info(right_frame.copy(), right_hands, None, is_left=False)
        
        # 读取IMU数据
        imu_text = ""
        if self.enable_imu and self.imu_reader:
            imu_data = self.imu_reader.get_data(timeout=0.001)
            if imu_data:
                imu_text = f"IMU: Acc[{imu_data.accel_z:.2f}] Gyro[{imu_data.gyro_z:.3f}]"
        
        # 确保两个图像高度相同
        h_left, w_left = left_vis.shape[:2]
        h_right, w_right = right_vis.shape[:2]
        target_height = min(h_left, h_right)
        
        if h_left != target_height:
            left_vis = cv2.resize(left_vis, (int(w_left * target_height / h_left), target_height))
        if h_right != target_height:
            right_vis = cv2.resize(right_vis, (int(w_right * target_height / h_right), target_height))
        
        # 合并显示
        combined = np.hstack([left_vis, right_vis])
        
        # 添加全局信息
        self.frame_count += 1
        elapsed = time.time() - self.start_time
        fps = self.frame_count / elapsed if elapsed > 0 else 0
        
        # 信息栏
        info_lines = [
            f"Frame: {self.frame_count} | FPS: {fps:.1f}",
            f"Hands (L/R): {len(left_hands)}/{len(right_hands)}",
            f"3D Tracking: {len(hand_3d_positions)} hands",
            imu_text if imu_text else "IMU: N/A"
        ]
        
        y_pos = 30
        for line in info_lines:
            cv2.putText(combined, line, (10, y_pos),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.putText(combined, line, (10, y_pos),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 1)
            y_pos += 30
        
        return combined, hand_3d_positions
    
    def run(self):
        """运行主循环"""
        print("\n" + "=" * 60)
        print("VIO + 手部追踪运行中")
        print("=" * 60)
        print("按键说明:")
        print("  's' - 保存当前帧和数据")
        print("  'r' - 重置统计")
        print("  'q' - 退出")
        print("=" * 60)
        
        try:
            while self.running:
                result = self.process_frame()
                if result is None:
                    time.sleep(0.01)
                    continue
                
                combined, hand_3d_positions = result
                
                # 显示
                cv2.imshow("VIO + Hand Tracking", combined)
                
                # 按键处理
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key == ord('s'):
                    # 保存数据
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"hand_tracking_{timestamp}.jpg"
                    cv2.imwrite(filename, combined)
                    print(f"✓ 已保存: {filename}")
                    
                    # 保存3D数据
                    if hand_3d_positions:
                        data_file = f"hand_tracking_{timestamp}.txt"
                        with open(data_file, 'w') as f:
                            f.write(f"Frame: {self.frame_count}\n")
                            f.write(f"Timestamp: {timestamp}\n\n")
                            for idx, pos in enumerate(hand_3d_positions):
                                f.write(f"Hand {idx+1}:\n")
                                f.write(f"  Type: {pos['handedness']}\n")
                                f.write(f"  Distance: {pos['distance_cm']:.2f} cm\n")
                                x, y, z = pos['position_3d']
                                f.write(f"  Position: ({x:.3f}, {y:.3f}, {z:.3f}) m\n")
                                
                                # 手指角度
                                angles = pos['left_hand']['angles']
                                f.write(f"  Finger Angles:\n")
                                for finger, angle in angles.items():
                                    f.write(f"    {finger}: {angle:.1f}°\n")
                                f.write("\n")
                        print(f"✓ 数据已保存: {data_file}")
                
                elif key == ord('r'):
                    self.frame_count = 0
                    self.start_time = time.time()
                    print("✓ 统计已重置")
        
        except KeyboardInterrupt:
            print("\n用户中断")
        finally:
            self.stop()
    
    def stop(self):
        """停止系统"""
        print("\n正在停止系统...")
        self.running = False
        
        self.stereo_camera.release()
        if self.enable_imu and self.imu_reader:
            self.imu_reader.stop()
        
        cv2.destroyAllWindows()
        print("✓ 系统已停止")


def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("VIO + 手部姿态检测系统")
    print("=" * 60)
    print("\n功能:")
    print("  ✓ 双目手部检测")
    print("  ✓ 手指角度计算（夹爪姿态）")
    print("  ✓ 3D位置测量")
    print("  ✓ IMU数据采集")
    print("")
    
    # 创建系统
    system = VIOHandTrackingSystem()
    
    # 启动
    if system.start():
        system.run()
    else:
        print("✗ 系统启动失败")


if __name__ == "__main__":
    main()
