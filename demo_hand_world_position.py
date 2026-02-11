#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
手部世界坐标估计演示
结合相机姿态和手部检测，计算手在世界坐标系中的位置
注意: 本演示不需要IMU硬件，相机姿态假设为静态
"""

import cv2
import numpy as np
import time
from collections import deque
from stereo_camera import StereoCamera
from hand_detector import HandDetector
from config import Config

class HandWorldPositionEstimator:
    """手部世界坐标估计器"""
    
    def __init__(self):
        self.config = Config()
        
        # 相机姿态（从VIO获取，这里简化为手动更新）
        self.camera_position = np.array([0.0, 0.0, 0.0])
        self.camera_rotation = np.eye(3)
        
        # 手部轨迹历史
        self.hand_trajectory = deque(maxlen=200)
        
    def update_camera_pose(self, position, rotation):
        """更新相机姿态（通常从VIO/SLAM系统获取）"""
        self.camera_position = position
        self.camera_rotation = rotation
    
    def camera_to_world(self, point_camera):
        """
        将相机坐标系的点转换到世界坐标系
        
        Args:
            point_camera: 相机坐标系中的点 [x, y, z]
            
        Returns:
            世界坐标系中的点 [x, y, z]
        """
        point_world = self.camera_rotation @ point_camera + self.camera_position
        return point_world
    
    def estimate_hand_world_position(self, hand_depth, hand_pixel):
        """
        估计手在世界坐标系中的位置
        
        Args:
            hand_depth: 手的深度（米）
            hand_pixel: 手在图像中的像素坐标 (u, v)
            
        Returns:
            手在世界坐标系中的位置 [x, y, z]
        """
        u, v = hand_pixel
        
        # 相机内参（从标定获取）
        fx = self.config.FOCAL_LENGTH
        fy = self.config.FOCAL_LENGTH
        cx = self.config.CAMERA_WIDTH / 2
        cy = self.config.CAMERA_HEIGHT / 2
        
        # 像素坐标转相机坐标
        x_camera = (u - cx) * hand_depth / fx
        y_camera = (v - cy) * hand_depth / fy
        z_camera = hand_depth
        
        point_camera = np.array([x_camera, y_camera, z_camera])
        
        # 相机坐标转世界坐标
        point_world = self.camera_to_world(point_camera)
        
        return point_world


def draw_3d_coordinate_system(img, position_2d, size=50):
    """绘制3D坐标系"""
    x, y = position_2d
    
    # 坐标轴
    axes = [
        (x + size, y, (0, 0, 255)),  # X轴 - 红色
        (x, y + size, (0, 255, 0)),  # Y轴 - 绿色
        (x, y - size, (255, 0, 0))   # Z轴 - 蓝色
    ]
    
    for end_x, end_y, color in axes:
        cv2.arrowedLine(img, (x, y), (end_x, end_y), color, 2, tipLength=0.3)
    
    # 标签
    cv2.putText(img, 'X', (x + size + 10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
    cv2.putText(img, 'Y', (x, y + size + 15), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
    cv2.putText(img, 'Z', (x, y - size - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 2)


def draw_top_down_view(trajectory, img_size=(400, 400)):
    """绘制俯视图"""
    img = np.zeros((img_size[1], img_size[0], 3), dtype=np.uint8)
    
    if len(trajectory) < 2:
        return img
    
    # 绘制网格
    grid_size = 50
    for i in range(0, img_size[0], grid_size):
        cv2.line(img, (i, 0), (i, img_size[1]), (50, 50, 50), 1)
    for i in range(0, img_size[1], grid_size):
        cv2.line(img, (0, i), (img_size[0], i), (50, 50, 50), 1)
    
    # 坐标系原点（图像中心）
    center = (img_size[0] // 2, img_size[1] // 2)
    cv2.circle(img, center, 5, (255, 255, 255), -1)
    draw_3d_coordinate_system(img, center, size=30)
    
    # 转换轨迹坐标到图像坐标
    # 假设1米 = 100像素
    scale = 100
    
    trajectory_array = np.array(trajectory)
    points_2d = []
    for point in trajectory_array:
        x_img = center[0] + int(point[0] * scale)
        y_img = center[1] - int(point[1] * scale)  # Y轴向上
        points_2d.append((x_img, y_img))
    
    # 绘制轨迹
    for i in range(len(points_2d) - 1):
        # 颜色渐变（从蓝到红）
        ratio = i / len(points_2d)
        color = (int(255 * ratio), 0, int(255 * (1 - ratio)))
        cv2.line(img, points_2d[i], points_2d[i + 1], color, 2)
    
    # 标记当前位置
    if points_2d:
        cv2.circle(img, points_2d[-1], 8, (0, 255, 255), -1)
    
    # 添加文字
    cv2.putText(img, "Top-Down View", (10, 20),
               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.putText(img, "1m = 100px", (10, 40),
               cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)
    
    return img


def main():
    print("=" * 60)
    print("手部世界坐标估计演示")
    print("=" * 60)
    print("功能: 计算手在世界坐标系中的3D位置和运动轨迹")
    print("说明: 相机姿态假设为静态（无需IMU硬件）")
    print("按 'q' 键退出, 'r' 键重置轨迹")
    print("=" * 60)
    
    config = Config()
    
    # 初始化模块
    stereo_camera = StereoCamera(
        left_cam_id=config.LEFT_CAMERA_ID,
        right_cam_id=config.RIGHT_CAMERA_ID,
        baseline=config.BASELINE
    )
    
    hand_detector = HandDetector()
    estimator = HandWorldPositionEstimator()
    
    if not stereo_camera.open():
        print("错误: 无法打开相机")
        return
    
    try:
        print("\n开始检测...\n")
        
        while True:
            # 读取图像
            left_frame, right_frame = stereo_camera.read()
            if left_frame is None or right_frame is None:
                continue
            
            # 检测手部
            left_results = hand_detector.detect(left_frame)
            
            if left_results and 'hand_center' in left_results:
                # 计算手的深度（使用双目视差）
                hand_pixel = left_results['hand_center']
                
                # 简化：假设深度为0.5米（实际应该通过立体匹配计算）
                hand_depth = 0.5
                
                # 估计手在世界坐标系中的位置
                # 注意：这里简化了相机姿态，实际应该从VIO系统获取
                hand_world_pos = estimator.estimate_hand_world_position(
                    hand_depth, hand_pixel
                )
                
                # 记录轨迹
                estimator.hand_trajectory.append(hand_world_pos)
                
                # 绘制结果
                hand_detector.draw_results(left_frame, left_results)
                
                # 显示世界坐标
                text = f"World Pos: [{hand_world_pos[0]:.2f}, {hand_world_pos[1]:.2f}, {hand_world_pos[2]:.2f}]m"
                cv2.putText(left_frame, text, (10, left_frame.shape[0] - 20),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
            
            # 创建俯视图
            top_view = draw_top_down_view(estimator.hand_trajectory)
            
            # 组合显示
            # 左图：左相机+手部检测
            # 右图：俯视图
            display_height = max(left_frame.shape[0], top_view.shape[0])
            
            # 调整尺寸
            left_display = cv2.resize(left_frame, 
                                     (int(left_frame.shape[1] * display_height / left_frame.shape[0]), 
                                      display_height))
            top_display = cv2.resize(top_view, (display_height, display_height))
            
            # 水平拼接
            combined = np.hstack([left_display, top_display])
            
            # 添加标题
            cv2.putText(combined, "Hand World Position Tracking", (20, 40),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
            
            # 显示
            cv2.imshow('Hand World Position Demo', combined)
            
            # 键盘控制
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('r'):
                # 重置轨迹
                estimator.hand_trajectory.clear()
                print("轨迹已重置")
    
    except KeyboardInterrupt:
        print("\n中断...")
    
    finally:
        stereo_camera.release()
        cv2.destroyAllWindows()
        print("演示结束")


if __name__ == "__main__":
    main()
