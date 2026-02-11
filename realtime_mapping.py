#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
实时建图可视化 - 简化版
显示相机轨迹和特征点云（无需ORB-SLAM3）

功能：
1. 实时3D轨迹可视化
2. 特征点云累积显示
3. 2D俯视图
4. 手部位置标注（可选）
"""

import cv2
import numpy as np
import time
import threading
from collections import deque
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from matplotlib.animation import FuncAnimation

from stereo_camera import StereoCamera
from hand_detector import HandDetector
from gripper_detector import GripperDetector
from imu_reader import IMUReader
from config import Config


class SimpleMapper:
    """简化的建图系统"""
    
    def __init__(self, map_size=800, use_imu=True, enable_3d_reconstruction=True):
        """
        Args:
            map_size: 地图显示窗口大小（像素）
            use_imu: 是否使用IMU数据融合
            enable_3d_reconstruction: 是否启用3D重建
        """
        self.map_size = map_size
        self.use_imu = use_imu
        self.enable_3d_reconstruction = enable_3d_reconstruction
        
        # 轨迹记录
        self.trajectory = deque(maxlen=2000)  # 相机轨迹（增加容量）
        self.feature_points = deque(maxlen=5000)  # 特征点云
        self.hand_positions = deque(maxlen=100)  # 手部位置，格式：(x, y, handedness, gripper_state, gripper_distance)
        
        # 3D点云数据（用于房间重建）
        self.point_cloud_3d = deque(maxlen=50000)  # 3D点云，格式：(x, y, z, r, g, b)
        
        # 3D可视化状态
        self.enable_3d_viewer = False  # 是否启用3D查看器
        self.viewer_3d_fig = None
        self.viewer_3d_ax = None
        self.viewer_update_interval = 1.0  # 更新间隔（秒）
        self.last_viewer_update = 0
        
        # 3D可视化状态
        self.enable_3d_viewer = False  # 是否启用3D查看器
        self.viewer_3d_fig = None
        self.viewer_3d_ax = None
        self.viewer_update_interval = 1.0  # 更新间隔（秒）
        self.last_viewer_update = 0
        
        # 当前位置（简化：基于特征匹配估计）
        self.current_x = 0.0
        self.current_y = 0.0
        self.current_z = 0.0
        
        # IMU积分状态
        self.imu_velocity_x = 0.0  # 速度（m/s）
        self.imu_velocity_y = 0.0
        self.last_imu_time = None
        
        # 静止检浌状态
        self.static_frame_count = 0  # 连续静止帧数
        self.is_static_locked = False  # 静止锁定状态
        self.static_lock_threshold = 5  # 5帧后锁定（约1秒）
        
        # 融合参数
        self.vision_weight = 0.98  # 视觉权重（主要依靠视觉）
        self.imu_weight = 0.02  # IMU权重（仅作辅助，避免漂移）
        
        # 显示参数
        self.scale = 20  # 像素/米
        self.view_range = 20.0  # 显示范围±20米
        self.center_x = map_size // 2
        self.center_y = map_size // 2
        
        # ORB特征检测器
        self.orb = cv2.ORB_create(nfeatures=200)
        
        # 上一帧信息
        self.prev_left_gray = None
        self.prev_keypoints = None
        self.prev_descriptors = None
        
    def world_to_map(self, x, y):
        """世界坐标转地图像素坐标"""
        map_x = int(self.center_x + x * self.scale)
        map_y = int(self.center_y - y * self.scale)  # y轴翻转
        return map_x, map_y
    
    def estimate_motion(self, left_frame, right_frame):
        """
        基于特征匹配估计相机运动（简化）
        
        Returns:
            (dx, dy, dz, is_static): 位移增量（米）和静止标志
        """
        # 转灰度
        left_gray = cv2.cvtColor(left_frame, cv2.COLOR_BGR2GRAY)
        
        # 检测特征点
        keypoints, descriptors = self.orb.detectAndCompute(left_gray, None)
        
        dx, dy, dz = 0.0, 0.0, 0.0
        is_static = True
        
        if self.prev_keypoints is not None and self.prev_descriptors is not None:
            if descriptors is not None and len(descriptors) > 0:
                # 匹配特征点
                bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
                matches = bf.match(self.prev_descriptors, descriptors)
                
                if len(matches) > 10:
                    # 计算特征点移动
                    prev_pts = np.array([self.prev_keypoints[m.queryIdx].pt for m in matches])
                    curr_pts = np.array([keypoints[m.trainIdx].pt for m in matches])
                    
                    # 计算位移向量
                    displacements = curr_pts - prev_pts
                    
                    # 过滤离群值（去除误匹配）
                    distances = np.linalg.norm(displacements, axis=1)
                    median_dist = np.median(distances)
                    valid_mask = distances < (median_dist * 3)  # 3倍中位数
                    
                    if np.sum(valid_mask) > 5:
                        valid_displacements = displacements[valid_mask]
                        avg_displacement = np.mean(valid_displacements, axis=0)
                        
                        # 静止检测：如果移动小于阈值，认为静止
                        pixel_threshold = 3.0  # 3像素阈值（降低以提高响应）
                        if np.linalg.norm(avg_displacement) < pixel_threshold:
                            # 静止，不累积位移
                            dx, dy, dz = 0.0, 0.0, 0.0
                            is_static = True
                        else:
                            # 移动中
                            is_static = False
                            # 像素转换为米（提高响应性）
                            pixel_to_meter = 0.002  # 2mm/pixel，提高响应
                            dx = avg_displacement[0] * pixel_to_meter
                            dy = avg_displacement[1] * pixel_to_meter
                            
                            # 分别对dx和dy应用死区
                            deadzone = 0.0005  # 0.5mm死区（降低）
                            if abs(dx) < deadzone:
                                dx = 0.0
                            if abs(dy) < deadzone:
                                dy = 0.0
                            
                            # 限制最大位移
                            max_displacement = 0.2  # 每帧最多0.2米
                            if abs(dx) > max_displacement:
                                dx = np.sign(dx) * max_displacement
                            if abs(dy) > max_displacement:
                                dy = np.sign(dy) * max_displacement
        
        # 更新上一帧
        self.prev_left_gray = left_gray
        self.prev_keypoints = keypoints
        self.prev_descriptors = descriptors
        
        return dx, dy, dz, is_static
    
    def imu_to_world_coords(self, imu_data):
        """
        将IMU坐标系转换到世界坐标系
        IMU: X-右, Y-前(行进方向), Z-上
        世界: X-右, Y-前, Z-上 (俯视图)
        
        Args:
            imu_data: IMUData对象
        Returns:
            (ax_world, ay_world): 世界坐标系下的加速度
        """
        if imu_data is None:
            return 0.0, 0.0
        
        # IMUData是dataclass，使用属性访问
        ax = imu_data.accel_x
        ay = imu_data.accel_y
        az = imu_data.accel_z
        
        # IMU的Y轴（前）对应世界坐标系的Y轴（前）
        # IMU的X轴（右）对应世界坐标系的X轴（右）
        # 去除重力加速度（假设Z轴向上时，静止状态az≈9.8）
        ax_world = ax
        ay_world = ay  # Y轴是行进方向
        
        return ax_world, ay_world
    
    def integrate_imu_motion(self, imu_data, dt):
        """
        积分IMU数据估计位移
        
        Args:
            imu_data: IMUData对象
            dt: 时间间隔（秒）
        Returns:
            (dx, dy): 位移增量（米）
        """
        if not self.use_imu or imu_data is None or dt <= 0 or dt > 0.5:
            return 0.0, 0.0
        
        # 转换到世界坐标系
        ax_world, ay_world = self.imu_to_world_coords(imu_data)
        
        # 速度积分（v = v0 + a*dt）
        self.imu_velocity_x += ax_world * dt
        self.imu_velocity_y += ay_world * dt
        
        # 添加阻尼以避免漂移
        damping = 0.95
        self.imu_velocity_x *= damping
        self.imu_velocity_y *= damping
        
        # 位移积分（s = v*dt）
        dx = self.imu_velocity_x * dt
        dy = self.imu_velocity_y * dt
        
        return dx, dy
    
    def update_position(self, dx_vision, dy_vision, dz_vision, is_static, imu_data=None):
        """
        融合视觉和IMU数据更新位置
        
        Args:
            dx_vision, dy_vision, dz_vision: 视觉估计的位移
            is_static: 是否静止
            imu_data: IMUData对象（可选）
        """
        # 静止锁定机制
        if is_static:
            self.static_frame_count += 1
            if self.static_frame_count >= self.static_lock_threshold:
                self.is_static_locked = True
        else:
            self.static_frame_count = 0
            self.is_static_locked = False
        
        # 如果锁定，完全不更新位置
        if self.is_static_locked:
            return
        # 计算IMU位移
        dx_imu, dy_imu = 0.0, 0.0
        if imu_data is not None and self.use_imu:
            current_time = time.time()
            if self.last_imu_time is not None:
                dt = current_time - self.last_imu_time
                dx_imu, dy_imu = self.integrate_imu_motion(imu_data, dt)
            self.last_imu_time = current_time
        
        # 融合视觉和IMU估计
        if self.use_imu and imu_data is not None:
            # 加权融合
            dx = self.vision_weight * dx_vision + self.imu_weight * dx_imu
            dy = self.vision_weight * dy_vision + self.imu_weight * dy_imu
        else:
            # 仅使用视觉
            dx = dx_vision
            dy = dy_vision
        
        self.current_x += dx
        self.current_y += dy
        self.current_z += dz_vision  # Z轴主要依赖视觉
        
        # 记录轨迹
        self.trajectory.append((self.current_x, self.current_y, self.current_z))
    
    def compute_stereo_depth(self, left_frame, right_frame):
        """计算双目深度图"""
        # 确保左右图像尺寸一致
        h_left, w_left = left_frame.shape[:2]
        h_right, w_right = right_frame.shape[:2]
        
        if h_left != h_right or w_left != w_right:
            # 调整右图尺寸与左图一致
            right_frame = cv2.resize(right_frame, (w_left, h_left))
        
        left_gray = cv2.cvtColor(left_frame, cv2.COLOR_BGR2GRAY)
        right_gray = cv2.cvtColor(right_frame, cv2.COLOR_BGR2GRAY)
        
        # 使用StereoBM计算视差
        stereo = cv2.StereoBM_create(numDisparities=64, blockSize=15)
        disparity = stereo.compute(left_gray, right_gray).astype(np.float32) / 16.0
        
        return disparity
    
    def add_3d_points(self, left_frame, right_frame, disparity, sample_rate=20):
        """从视差图添加3D点云"""
        if not self.enable_3d_reconstruction:
            return
        
        h, w = disparity.shape
        
        # 相机参数（需要标定，这里使用估计值）
        focal_length = 800  # 像素
        baseline = 0.1  # 米（10cm）
        cx, cy = w / 2, h / 2
        
        # 稀疏采样点（每sample_rate个像素采样一次）
        for y in range(0, h, sample_rate):
            for x in range(0, w, sample_rate):
                d = disparity[y, x]
                
                # 过滤无效视差
                if d > 0 and d < 60:
                    # 计算深度
                    Z = (focal_length * baseline) / d
                    
                    # 过滤太远或太近的点
                    if 0.3 < Z < 10.0:
                        # 计算3D坐标（相机坐标系）
                        X = (x - cx) * Z / focal_length
                        Y = (y - cy) * Z / focal_length
                        
                        # 转换到世界坐标系
                        world_x = self.current_x + X
                        world_y = self.current_y + Z  # Z是前方
                        world_z = Y  # 高度
                        
                        # 获取颜色
                        color = left_frame[y, x]
                        b, g, r = int(color[0]), int(color[1]), int(color[2])
                        
                        # 添加到点云
                        self.point_cloud_3d.append((world_x, world_y, world_z, r, g, b))
    
    def add_feature_points(self, left_frame, right_frame, disparity=None):
        """添加特征点到点云"""
        # 检测左图特征点
        left_gray = cv2.cvtColor(left_frame, cv2.COLOR_BGR2GRAY)
        keypoints, _ = self.orb.detectAndCompute(left_gray, None)
        
        # 每隔几帧添加特征点（避免过多）
        if len(self.trajectory) % 5 == 0:
            for kp in keypoints[::5]:  # 稀疏采样
                px, py = int(kp.pt[0]), int(kp.pt[1])
                
                # 如果有视差图，使用真实深度
                if disparity is not None and 0 <= py < disparity.shape[0] and 0 <= px < disparity.shape[1]:
                    d = disparity[py, px]
                    if d > 0:
                        focal_length = 800
                        baseline = 0.1
                        depth = (focal_length * baseline) / d
                        if 0.5 < depth < 8.0:
                            # 转换到世界坐标
                            x = self.current_x + (px - 320) * depth / focal_length
                            y = self.current_y + depth
                            self.feature_points.append((x, y))
                            continue
                
                # 否则使用估计深度
                depth = 2.0 + np.random.uniform(-0.5, 0.5)
                x = self.current_x + (px - 320) * 0.001 * depth
                y = self.current_y + (py - 240) * 0.001 * depth
                self.feature_points.append((x, y))
    
    def add_hand_position(self, hand_3d_pos, gripper_info_list=None):
        """
        添加手部位置和夹爪信息
        
        Args:
            hand_3d_pos: 手部3D位置列表
            gripper_info_list: 夹爪开合信息列表
        """
        if hand_3d_pos:
            for idx, pos_info in enumerate(hand_3d_pos):
                x, y, z = pos_info['position_3d']
                # 转换到世界坐标
                world_x = self.current_x + x
                world_y = self.current_y + y
                
                # 获取夹爪信息
                gripper_state = "UNKNOWN"
                gripper_distance = 0
                if gripper_info_list and idx < len(gripper_info_list):
                    gripper_state = gripper_info_list[idx]['state']
                    gripper_distance = gripper_info_list[idx]['distance']
                
                self.hand_positions.append((world_x, world_y, pos_info['handedness'], 
                                           gripper_state, gripper_distance))
    
    def draw_map(self):
        """绘制2D俯视图"""
        map_img = np.zeros((self.map_size, self.map_size, 3), dtype=np.uint8)
        
        # 绘制网格（每格1米）
        grid_spacing = int(self.scale)  # 按比例计算网格间距（1米）
        for i in range(0, self.map_size, grid_spacing):
            cv2.line(map_img, (i, 0), (i, self.map_size), (30, 30, 30), 1)
            cv2.line(map_img, (0, i), (self.map_size, i), (30, 30, 30), 1)
        
        # 绘制刻度标注
        for i in range(-int(self.view_range), int(self.view_range)+1, 2):
            # X轴刻度
            x_pos = int(self.center_x + i * self.scale)
            if 0 < x_pos < self.map_size:
                cv2.putText(map_img, f"{i}m", (x_pos-10, self.map_size-5),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.3, (80, 80, 80), 1)
            # Y轴刻度
            y_pos = int(self.center_y - i * self.scale)
            if 20 < y_pos < self.map_size:
                cv2.putText(map_img, f"{i}m", (5, y_pos),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.3, (80, 80, 80), 1)
        
        # 绘制原点和坐标轴
        cv2.circle(map_img, (self.center_x, self.center_y), 5, (100, 100, 100), -1)
        # X轴（红色，向右）
        cv2.arrowedLine(map_img, (self.center_x, self.center_y), 
                       (self.center_x + 50, self.center_y), (0, 0, 255), 2, tipLength=0.3)
        cv2.putText(map_img, "X", (self.center_x + 55, self.center_y + 5),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
        # Y轴（绿色，向前）
        cv2.arrowedLine(map_img, (self.center_x, self.center_y), 
                       (self.center_x, self.center_y - 50), (0, 255, 0), 2, tipLength=0.3)
        cv2.putText(map_img, "Y(前)", (self.center_x + 5, self.center_y - 55),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        
        # 绘制特征点云（白色小点）
        for x, y in self.feature_points:
            map_x, map_y = self.world_to_map(x, y)
            if 0 <= map_x < self.map_size and 0 <= map_y < self.map_size:
                cv2.circle(map_img, (map_x, map_y), 1, (200, 200, 200), -1)
        
        # 绘制轨迹（蓝色线）
        if len(self.trajectory) > 1:
            points = []
            for x, y, z in self.trajectory:
                map_x, map_y = self.world_to_map(x, y)
                if 0 <= map_x < self.map_size and 0 <= map_y < self.map_size:
                    points.append((map_x, map_y))
            
            if len(points) > 1:
                points = np.array(points, dtype=np.int32)
                cv2.polylines(map_img, [points], False, (255, 200, 0), 2)
        
        # 绘制当前位置（绿色三角形）
        if len(self.trajectory) > 0:
            curr_map_x, curr_map_y = self.world_to_map(self.current_x, self.current_y)
            if 0 <= curr_map_x < self.map_size and 0 <= curr_map_y < self.map_size:
                # 三角形表示相机方向
                triangle = np.array([
                    [curr_map_x, curr_map_y - 10],
                    [curr_map_x - 6, curr_map_y + 5],
                    [curr_map_x + 6, curr_map_y + 5]
                ], dtype=np.int32)
                cv2.fillPoly(map_img, [triangle], (0, 255, 0))
        
        # 绘制手部位置（红色/蓝色标记，根据夹爪状态显示不同样式）
        for pos_data in self.hand_positions:
            if len(pos_data) >= 3:
                x, y, handedness = pos_data[0], pos_data[1], pos_data[2]
                gripper_state = pos_data[3] if len(pos_data) > 3 else "UNKNOWN"
                
                map_x, map_y = self.world_to_map(x, y)
                if 0 <= map_x < self.map_size and 0 <= map_y < self.map_size:
                    # 根据左右手选择基础颜色
                    base_color = (0, 0, 255) if handedness == "Right" else (255, 0, 0)
                    
                    # 根据夹爪状态调整颜色/样式
                    if gripper_state == "CLOSED":
                        # 实心圆表示闭合
                        cv2.circle(map_img, (map_x, map_y), 6, base_color, -1)
                    elif gripper_state == "OPEN":
                        # 空心圆表示张开
                        cv2.circle(map_img, (map_x, map_y), 8, base_color, 2)
                    else:
                        # 半透明圆表示中间状态
                        cv2.circle(map_img, (map_x, map_y), 4, base_color, -1)
                        cv2.circle(map_img, (map_x, map_y), 6, base_color, 1)
        
        # 添加信息文本
        imu_status = "IMU: ON" if self.use_imu else "IMU: OFF"
        
        # 计算运动状态
        if self.is_static_locked:
            motion_status = "LOCKED"
            motion_color = (0, 165, 255)  # 橙色
        elif self.static_frame_count > 0:
            motion_status = f"STATIC ({self.static_frame_count}/{self.static_lock_threshold})"
            motion_color = (200, 200, 200)  # 浅灰色
        else:
            motion_status = "MOVING"
            motion_color = (0, 255, 0)
        
        # 计算总移动距离
        total_distance = 0.0
        if len(self.trajectory) > 1:
            for i in range(1, len(self.trajectory)):
                dx = self.trajectory[i][0] - self.trajectory[i-1][0]
                dy = self.trajectory[i][1] - self.trajectory[i-1][1]
                total_distance += np.sqrt(dx*dx + dy*dy)
        
        info_texts = [
            f"Pos: ({self.current_x:.3f}, {self.current_y:.3f}, {self.current_z:.3f})m",
            f"Status: {motion_status}",
            f"Distance: {total_distance:.3f}m",
            f"Trajectory: {len(self.trajectory)} pts",
            f"Map: {len(self.feature_points)} pts",
            imu_status
        ]
        
        y_offset = 20
        for text in info_texts:
            cv2.putText(map_img, text, (10, y_offset),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
            y_offset += 18
        
        # 添加比例尺
        scale_length = int(2 * self.scale)  # 2米
        cv2.line(map_img, (10, self.map_size - 20), 
                (10 + scale_length, self.map_size - 20), (255, 255, 255), 2)
        cv2.putText(map_img, "2m", (15, self.map_size - 25),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
        cv2.putText(map_img, f"Range: ±{self.view_range:.0f}m", (10, self.map_size - 45),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.35, (100, 100, 100), 1)
        cv2.putText(map_img, f"3D Points: {len(self.point_cloud_3d)}", (10, self.map_size - 65),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.35, (100, 255, 100), 1)
        
        return map_img
    
    def init_3d_viewer(self):
        """初始化实时3D查看器"""
        if not self.enable_3d_viewer:
            return
        
        plt.ion()  # 交互模式
        self.viewer_3d_fig = plt.figure(figsize=(10, 8))
        self.viewer_3d_ax = self.viewer_3d_fig.add_subplot(111, projection='3d')
        self.viewer_3d_ax.set_xlabel('X (m)')
        self.viewer_3d_ax.set_ylabel('Y (m)')
        self.viewer_3d_ax.set_zlabel('Z (m)')
        self.viewer_3d_ax.set_title('Real-time 3D Reconstruction')
        plt.show(block=False)
    
    def update_3d_viewer(self, force=False):
        """更新3D查看器显示"""
        if not self.enable_3d_viewer or self.viewer_3d_ax is None:
            return
        
        current_time = time.time()
        if not force and (current_time - self.last_viewer_update) < self.viewer_update_interval:
            return
        
        self.last_viewer_update = current_time
        
        if len(self.point_cloud_3d) == 0:
            return
        
        # 获取点云数据（降采样以提高性能）
        downsample = max(1, len(self.point_cloud_3d) // 5000)  # 最多显示5000点
        points = list(self.point_cloud_3d)[::downsample]
        
        if len(points) == 0:
            return
        
        # 分离坐标和颜色
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        zs = [p[2] for p in points]
        colors = [[p[3]/255.0, p[4]/255.0, p[5]/255.0] for p in points]
        
        # 清空并重绘
        self.viewer_3d_ax.clear()
        self.viewer_3d_ax.scatter(xs, ys, zs, c=colors, marker='.', s=1, alpha=0.8)
        
        # 设置标签
        self.viewer_3d_ax.set_xlabel('X (m)')
        self.viewer_3d_ax.set_ylabel('Y (m)')
        self.viewer_3d_ax.set_zlabel('Z (m)')
        self.viewer_3d_ax.set_title(f'3D Reconstruction - {len(self.point_cloud_3d)} points (showing {len(points)})')
        
        # 设置相等的坐标轴比例
        if len(xs) > 0:
            try:
                max_range = max(
                    max(xs) - min(xs),
                    max(ys) - min(ys),
                    max(zs) - min(zs)
                ) / 2.0
                
                mid_x = (max(xs) + min(xs)) * 0.5
                mid_y = (max(ys) + min(ys)) * 0.5
                mid_z = (max(zs) + min(zs)) * 0.5
                
                self.viewer_3d_ax.set_xlim(mid_x - max_range, mid_x + max_range)
                self.viewer_3d_ax.set_ylim(mid_y - max_range, mid_y + max_range)
                self.viewer_3d_ax.set_zlim(mid_z - max_range, mid_z + max_range)
            except:
                pass
        
        # 添加网格
        self.viewer_3d_ax.grid(True, alpha=0.3)
        
        # 刷新显示
        self.viewer_3d_fig.canvas.draw_idle()
        self.viewer_3d_fig.canvas.flush_events()

    
    def init_3d_viewer(self):
        """初始化实时3D查看器"""
        if not self.enable_3d_viewer:
            return
        
        plt.ion()  # 交互模式
        self.viewer_3d_fig = plt.figure(figsize=(10, 8))
        self.viewer_3d_ax = self.viewer_3d_fig.add_subplot(111, projection='3d')
        self.viewer_3d_ax.set_xlabel('X (m)')
        self.viewer_3d_ax.set_ylabel('Y (m)')
        self.viewer_3d_ax.set_zlabel('Z (m)')
        self.viewer_3d_ax.set_title('Real-time 3D Reconstruction')
        plt.show(block=False)
    
    def update_3d_viewer(self, force=False):
        """更新3D查看器显示"""
        if not self.enable_3d_viewer or self.viewer_3d_ax is None:
            return
        
        current_time = time.time()
        if not force and (current_time - self.last_viewer_update) < self.viewer_update_interval:
            return
        
        self.last_viewer_update = current_time
        
        if len(self.point_cloud_3d) == 0:
            return
        
        # 获取点云数据（降采样以提高性能）
        downsample = max(1, len(self.point_cloud_3d) // 5000)  # 最多显示5000点
        points = list(self.point_cloud_3d)[::downsample]
        
        if len(points) == 0:
            return
        
        # 分离坐标和颜色
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        zs = [p[2] for p in points]
        colors = [[p[3]/255.0, p[4]/255.0, p[5]/255.0] for p in points]
        
        # 清空并重绘
        self.viewer_3d_ax.clear()
        self.viewer_3d_ax.scatter(xs, ys, zs, c=colors, marker='.', s=1, alpha=0.8)
        
        # 设置标签
        self.viewer_3d_ax.set_xlabel('X (m)')
        self.viewer_3d_ax.set_ylabel('Y (m)')
        self.viewer_3d_ax.set_zlabel('Z (m)')
        self.viewer_3d_ax.set_title(f'3D Reconstruction - {len(self.point_cloud_3d)} points (showing {len(points)})')
        
        # 设置相等的坐标轴比例
        if len(xs) > 0:
            try:
                max_range = max(
                    max(xs) - min(xs),
                    max(ys) - min(ys),
                    max(zs) - min(zs)
                ) / 2.0
                
                mid_x = (max(xs) + min(xs)) * 0.5
                mid_y = (max(ys) + min(ys)) * 0.5
                mid_z = (max(zs) + min(zs)) * 0.5
                
                self.viewer_3d_ax.set_xlim(mid_x - max_range, mid_x + max_range)
                self.viewer_3d_ax.set_ylim(mid_y - max_range, mid_y + max_range)
                self.viewer_3d_ax.set_zlim(mid_z - max_range, mid_z + max_range)
            except:
                pass
        
        # 添加网格
        self.viewer_3d_ax.grid(True, alpha=0.3)
        
        # 刷新显示
        self.viewer_3d_fig.canvas.draw_idle()
        self.viewer_3d_fig.canvas.flush_events()


class RealtimeMappingSystem:
    """实时建图系统"""
    
    def __init__(self):
        print("=" * 60)
        print("实时建图可视化系统")
        print("=" * 60)
        
        # 初始化双目相机
        self.stereo_camera = StereoCamera(
            left_cam_id=Config.LEFT_CAMERA_ID,
            right_cam_id=Config.RIGHT_CAMERA_ID,
            baseline=Config.BASELINE,
            enable_sync=True,
            sync_mode="software"
        )
        
        # 初始化手部检测器（可选）
        self.enable_hand_tracking = True
        self.left_hand_detector = HandDetector(
            detection_confidence=0.5,
            tracking_confidence=0.5,
            max_num_hands=2
        )
        self.right_hand_detector = HandDetector(
            detection_confidence=0.5,
            tracking_confidence=0.5,
            max_num_hands=2
        )
        
        # 初始化夹爪检测器
        self.enable_gripper_tracking = True
        self.gripper_detector = GripperDetector(
            color_lower=(5, 100, 100),   # 橙色HSV下限
            color_upper=(20, 255, 255),  # 橙色HSV上限
            min_area=500,
            max_area=50000
        )
        print("✓ 夹爪检测器已初始化（橙色检测）")
        
        # 初始化IMU（用于运动估计）
        self.enable_imu = True
        self.imu_reader = None
        try:
            self.imu_reader = IMUReader(
                port=Config.IMU_PORT,
                baudrate=Config.IMU_BAUDRATE,
                pitch_angle=Config.IMU_PITCH_ANGLE,
                roll_angle=Config.IMU_ROLL_ANGLE,
                yaw_angle=Config.IMU_YAW_ANGLE
            )
            self.imu_reader.start()  # 使用start()方法
            print(f"✓ IMU已连接: {Config.IMU_PORT}")
            print(f"  IMU坐标系: Y轴指向行进方向")
            if Config.IMU_PITCH_ANGLE != 0:
                print(f"  安装角度: Pitch={Config.IMU_PITCH_ANGLE:.1f}°（向下倾斜）")
        except Exception as e:
            print(f"⚠ IMU初始化失败: {e}")
            print("  将仅使用视觉估计")
            self.enable_imu = False
            self.imu_reader = None
        
        # 初始化建图器（扩大地图，启用3D重建）
        self.mapper = SimpleMapper(map_size=800, use_imu=self.enable_imu, enable_3d_reconstruction=True)
        
        # 启动3D实时查看器（可选）
        self.enable_3d_viewer = True  # 默认启用
        if self.enable_3d_viewer:
            self.mapper.enable_3d_viewer = True
            self.mapper.init_3d_viewer()
            print("✓ 3D实时查看器已启用")
        
        self.running = False
        self.frame_count = 0
        self.start_time = time.time()
    
    def start(self):
        if not self.stereo_camera.open():
            print("✗ 相机打开失败")
            return False
        
        self.running = True
        print("✓ 系统启动成功")
        print(f"✓ 手部检测: {'启用' if self.enable_hand_tracking else '禁用'}")
        return True
    
    def detect_hand_3d_position(self, left_hands, right_hands):
        """计算手部3D位置"""
        hand_3d_positions = []
        
        if not left_hands or not right_hands:
            return hand_3d_positions
        
        for left_hand in left_hands:
            left_wrist = left_hand['landmarks'][0]
            
            for right_hand in right_hands:
                right_wrist = right_hand['landmarks'][0]
                
                if abs(left_wrist['y'] - right_wrist['y']) < 50:
                    disparity = abs(left_wrist['x'] - right_wrist['x'])
                    
                    if disparity > 1:
                        baseline_m = Config.BASELINE / 100.0
                        distance_m = (baseline_m * Config.FOCAL_LENGTH) / disparity
                        
                        x_3d = (left_wrist['x'] - Config.CAMERA_WIDTH/2) * distance_m / Config.FOCAL_LENGTH
                        y_3d = (left_wrist['y'] - Config.CAMERA_HEIGHT/2) * distance_m / Config.FOCAL_LENGTH
                        z_3d = distance_m
                        
                        hand_3d_positions.append({
                            'handedness': left_hand['handedness'],
                            'position_3d': (x_3d, y_3d, z_3d),
                            'left_hand': left_hand,
                            'right_hand': right_hand
                        })
        
        return hand_3d_positions
    
    def run(self):
        print("\n" + "=" * 60)
        print("实时建图运行中")
        print("=" * 60)
        print("按键:")
        print("  's' - 保存地图和点云")
        print("  'r' - 重置地图")
        print("  'h' - 切换手部检测")
        print("  'g' - 切换夹爪检测")
        print("  'v' - 切换3D实时查看器")
        print("  'q' - 退出")
        print("")
        print("提示:")
        print("  - 静止不动时，约1秒后位置将锁定（LOCKED）")
        print("  - 移动相机观察蓝色轨迹变化")
        print("  - 地图显示范围±15米，网格每格1米")
        print("  - 夹爪检测：将橙色夹爪放到左相机前")
        print("  - 3D房间重建已启用，实时查看器每秒更新")
        print("  - 按's'保存点云文件，按'v'切换实时查看")
        print("=" * 60)
        
        try:
            while self.running:
                # 读取图像
                left_frame, right_frame = self.stereo_camera.read()
                if left_frame is None or right_frame is None:
                    time.sleep(0.01)
                    continue
                
                # 读取IMU数据
                imu_data = None
                if self.enable_imu and self.imu_reader:
                    imu_data = self.imu_reader.get_data()
                    
                    # 打印IMU数据到终端（每30帧打印一次，避免刷屏）
                    if imu_data is not None and self.frame_count % 30 == 0:
                        print(f"[IMU] Accel: ({imu_data.accel_x:6.2f}, {imu_data.accel_y:6.2f}, {imu_data.accel_z:6.2f}) m/s² | "
                              f"Gyro: ({imu_data.gyro_x:6.3f}, {imu_data.gyro_y:6.3f}, {imu_data.gyro_z:6.3f}) rad/s | "
                              f"Pos: ({self.mapper.current_x:.3f}, {self.mapper.current_y:.3f}, {self.mapper.current_z:.3f}) m")
                
                # 估计运动（视觉）
                dx_vision, dy_vision, dz_vision, is_static = self.mapper.estimate_motion(left_frame, right_frame)
                
                # 调试：打印运动估计（每30帧）
                if self.frame_count % 30 == 0:
                    print(f"[Motion] Vision: dx={dx_vision:.4f}m dy={dy_vision:.4f}m | Static={is_static} | "
                          f"Pos: ({self.mapper.current_x:.3f}, {self.mapper.current_y:.3f}, {self.mapper.current_z:.3f})m")
                
                # 融合IMU数据更新位置
                self.mapper.update_position(dx_vision, dy_vision, dz_vision, is_static, imu_data)
                
                # 计算深度图和添加3D点云（每隔几帧处理一次）
                disparity = None
                if self.frame_count % 10 == 0:  # 每10帧计算一次深度
                    disparity = self.mapper.compute_stereo_depth(left_frame, right_frame)
                    self.mapper.add_3d_points(left_frame, right_frame, disparity, sample_rate=30)
                    # 更新3D查看器
                    self.mapper.update_3d_viewer()
                
                # 添加特征点
                self.mapper.add_feature_points(left_frame, right_frame, disparity)
                
                # 夹爪检测（橙色轮廓检测）
                gripper_result = None
                gripper_3d_pos = None
                gripper_opening_3d = 0
                
                if self.enable_gripper_tracking:
                    # 检测左相机中的夹爪
                    gripper_result = self.gripper_detector.detect(left_frame, debug=False)
                    
                    # 计算3D位置（如果有深度图）
                    if gripper_result['detected'] and disparity is not None:
                        h, w = left_frame.shape[:2]
                        camera_params = (800, 0.1, w/2, h/2)  # (focal_length, baseline, cx, cy)
                        gripper_3d_pos, gripper_opening_3d = self.gripper_detector.calculate_3d_position(
                            gripper_result, disparity, camera_params
                        )
                    
                    # 在图像上绘制检测结果
                    left_frame = self.gripper_detector.draw_results(left_frame, gripper_result)
                    
                    # 在左图上显示夹爪信息
                    if gripper_result['detected']:
                        y_offset = 80
                        
                        # 显示开合距离
                        distance_text = f"Gripper: {gripper_result['opening_distance']:.0f}px ({gripper_result['state']})"
                        color = (0, 0, 255) if gripper_result['state'] == "CLOSED" else \
                                (0, 255, 0) if gripper_result['state'] == "OPEN" else (0, 255, 255)
                        cv2.putText(left_frame, distance_text, (10, y_offset),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
                        
                        # 显示3D位置（如果有）
                        if gripper_3d_pos is not None:
                            x, y, z = gripper_3d_pos
                            pos_text = f"  Pos: ({x:.2f}, {y:.2f}, {z:.2f})m"
                            cv2.putText(left_frame, pos_text, (10, y_offset + 25),
                                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                            
                            # 显示3D开合距离
                            if gripper_opening_3d > 0:
                                opening_text = f"  Opening: {gripper_opening_3d*1000:.1f}mm"
                                cv2.putText(left_frame, opening_text, (10, y_offset + 50),
                                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                
                # 手部检测（可选）
                hand_3d_positions = []
                hand_count = 0
                gripper_info_list = []  # 存储夹爪信息用于终端打印
                
                if self.enable_hand_tracking:
                    left_hands = self.left_hand_detector.detect(left_frame)
                    right_hands = self.right_hand_detector.detect(right_frame)
                    hand_3d_positions = self.detect_hand_3d_position(left_hands, right_hands)
                    
                    # 调试：打印检测到的手部数量（每30帧）
                    if self.frame_count % 30 == 0:
                        print(f"[Debug] Detected hands - Left: {len(left_hands)}, Right: {len(right_hands)}")
                    
                    # 计算并绘制夹爪开合尺寸（左相机）
                    if left_hands:
                        for hand_idx, hand in enumerate(left_hands):
                            # 计算夹爪开合尺寸
                            gripper = self.left_hand_detector.calculate_gripper_opening(hand['landmarks'])
                            
                            # 在拇指和食指之间绘制连线
                            thumb_pt = (int(gripper['thumb_tip'][0]), int(gripper['thumb_tip'][1]))
                            index_pt = (int(gripper['index_tip'][0]), int(gripper['index_tip'][1]))
                            
                            # 根据开合状态选择颜色
                            if gripper['is_pinching']:
                                line_color = (0, 0, 255)  # 红色 - 捏合
                                state_text = "CLOSED"
                            elif gripper['is_open']:
                                line_color = (0, 255, 0)  # 绿色 - 张开
                                state_text = "OPEN"
                            else:
                                line_color = (0, 255, 255)  # 黄色 - 中间状态
                                state_text = "PARTIAL"
                            
                            # 绘制连线
                            cv2.line(left_frame, thumb_pt, index_pt, line_color, 3)
                            
                            # 在连线中点显示距离
                            mid_pt = ((thumb_pt[0] + index_pt[0]) // 2, (thumb_pt[1] + index_pt[1]) // 2)
                            distance_text = f"{gripper['distance_2d_pixels']:.0f}px"
                            cv2.putText(left_frame, distance_text, mid_pt,
                                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, line_color, 2)
                            
                            # 存储用于终端打印
                            gripper_info_list.append({
                                'handedness': hand['handedness'],
                                'distance': gripper['distance_2d_pixels'],
                                'state': state_text
                            })
                        
                        left_frame = self.left_hand_detector.draw_results(left_frame, left_hands)
                        hand_count = len(left_hands)
                    
                    if right_hands:
                        right_frame = self.right_hand_detector.draw_results(right_frame, right_hands)
                    
                    # 在左图上显示手部距离信息和夹爪状态
                    if hand_3d_positions:
                        y_offset = 80
                        for i, pos_info in enumerate(hand_3d_positions):
                            x, y, z = pos_info['position_3d']
                            handedness = pos_info['handedness']
                            
                            # 计算到摄像头的距离（欧几里得距离）
                            distance = np.sqrt(x**2 + y**2 + z**2)
                            
                            # 显示3D位置信息
                            pos_text = f"{handedness}: Pos({x:.2f}, {y:.2f}, {z:.2f})m"
                            color = (0, 255, 255)  # 黄色
                            cv2.putText(left_frame, pos_text, (10, y_offset + i * 70),
                                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                            
                            # 显示距离信息
                            distance_text = f"  Dist: {distance:.2f}m"
                            cv2.putText(left_frame, distance_text, (10, y_offset + i * 70 + 20),
                                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                            
                            # 显示夹爪开合信息
                            if i < len(gripper_info_list):
                                gripper_info = gripper_info_list[i]
                                gripper_text = f"  Gripper: {gripper_info['distance']:.0f}px ({gripper_info['state']})"
                                
                                # 根据状态选择颜色
                                if gripper_info['state'] == "CLOSED":
                                    gripper_color = (0, 0, 255)  # 红色
                                elif gripper_info['state'] == "OPEN":
                                    gripper_color = (0, 255, 0)  # 绿色
                                else:
                                    gripper_color = (0, 255, 255)  # 黄色
                                
                                cv2.putText(left_frame, gripper_text, (10, y_offset + i * 70 + 40),
                                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, gripper_color, 2)
                            
                            # 添加距离警告（太近或太远）
                            if distance < 0.3:
                                warning = "TOO CLOSE!"
                                cv2.putText(left_frame, warning, (10, y_offset + i * 70 + 60),
                                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
                            elif distance > 3.0:
                                warning = "TOO FAR"
                                cv2.putText(left_frame, warning, (10, y_offset + i * 70 + 60),
                                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 165, 255), 2)
                    
                    # 添加手部位置到地图（包含夹爪信息）
                    self.mapper.add_hand_position(hand_3d_positions, gripper_info_list)
                
                # 打印夹爪信息到终端（每30帧）
                if self.frame_count % 30 == 0:
                    # 打印机器人夹爪状态
                    if self.enable_gripper_tracking and gripper_result and gripper_result['detected']:
                        gripper_status = f"Distance: {gripper_result['opening_distance']:.0f}px ({gripper_result['state']})"
                        if gripper_3d_pos:
                            x, y, z = gripper_3d_pos
                            gripper_status += f" | Pos: ({x:.2f}, {y:.2f}, {z:.2f})m"
                        if gripper_opening_3d > 0:
                            gripper_status += f" | Opening: {gripper_opening_3d*1000:.1f}mm"
                        print(f"[Gripper] {gripper_status}")
                    elif self.enable_gripper_tracking:
                        print(f"[Gripper] No orange gripper detected - Please show gripper to LEFT camera")
                    
                    # 打印手部夹爪状态（如果启用手部检测）
                    if gripper_info_list:
                        hand_gripper_status = " | ".join([f"{g['handedness']}: {g['distance']:.0f}px ({g['state']})" 
                                                     for g in gripper_info_list])
                        print(f"[Hand Gripper] {hand_gripper_status}")
                    elif self.enable_hand_tracking:
                        print(f"[Hand] No hands detected")
                
                # 绘制地图
                map_img = self.mapper.draw_map()
                
                # 调整图像大小以便并排显示
                h, w = left_frame.shape[:2]
                display_h = 300
                display_w = int(w * display_h / h)
                
                left_small = cv2.resize(left_frame, (display_w, display_h))
                right_small = cv2.resize(right_frame, (display_w, display_h))
                
                # 上部：左右相机
                camera_view = np.hstack([left_small, right_small])
                
                # 调整地图大小以匹配相机视图宽度
                map_display_w = camera_view.shape[1]
                map_display_h = int(self.mapper.map_size * map_display_w / self.mapper.map_size)
                map_resized = cv2.resize(map_img, (map_display_w, map_display_h))
                
                # 垂直拼接
                combined = np.vstack([camera_view, map_resized])
                
                # 添加标题和状态
                self.frame_count += 1
                fps = self.frame_count / (time.time() - self.start_time)
                
                cv2.putText(combined, "Camera View (Hand Detection)", (10, 20),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                cv2.putText(combined, "Real-time Map (Top View)", (10, display_h + 20),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                cv2.putText(combined, f"FPS: {fps:.1f}", (map_display_w - 100, 20),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                
                # 显示手部检测状态
                hand_status = f"Hands: {hand_count}" if hand_count > 0 else "Hands: None"
                status_color = (0, 255, 0) if hand_count > 0 else (100, 100, 100)
                cv2.putText(combined, hand_status, (map_display_w - 150, 50),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, status_color, 2)
                
                # 显示或保存到文件（如果显示失败）
                try:
                    cv2.imshow("Real-time Mapping", combined)
                    key = cv2.waitKey(1) & 0xFF
                except:
                    # 如果无法显示窗口（无X11），每100帧保存一次
                    if self.frame_count % 100 == 0:
                        timestamp = time.strftime("%Y%m%d_%H%M%S")
                        cv2.imwrite(f"frame_{self.frame_count}_{timestamp}.jpg", combined)
                        print(f"[Display] 画面已保存到: frame_{self.frame_count}_{timestamp}.jpg")
                    key = -1
                if key == ord('q'):
                    break
                elif key == ord('s'):
                    timestamp = time.strftime("%Y%m%d_%H%M%S")
                    cv2.imwrite(f"map_{timestamp}.jpg", combined)
                    print(f"✓ 地图已保存: map_{timestamp}.jpg")
                    
                    # 保存3D点云
                    if len(self.mapper.point_cloud_3d) > 0:
                        self.save_point_cloud(timestamp)
                        print(f"✓ 3D点云已保存: pointcloud_{timestamp}.ply ({len(self.mapper.point_cloud_3d)} 点)")
                elif key == ord('r'):
                    self.mapper = SimpleMapper(map_size=600)
                    self.frame_count = 0
                    self.start_time = time.time()
                    print("✓ 地图已重置")
                elif key == ord('h'):
                    self.enable_hand_tracking = not self.enable_hand_tracking
                    status = "开启" if self.enable_hand_tracking else "关闭"
                    print(f"✓ 手部检测已{status}")
                elif key == ord('g'):
                    self.enable_gripper_tracking = not self.enable_gripper_tracking
                    status = "开启" if self.enable_gripper_tracking else "关闭"
                    print(f"✓ 夹爪检测已{status}")
                elif key == ord('v'):
                    # 切换3D查看器
                    self.enable_3d_viewer = not self.enable_3d_viewer
                    self.mapper.enable_3d_viewer = self.enable_3d_viewer
                    if self.enable_3d_viewer:
                        self.mapper.init_3d_viewer()
                        print("✓ 3D查看器已启用")
                    else:
                        if self.mapper.viewer_3d_fig is not None:
                            plt.close(self.mapper.viewer_3d_fig)
                            self.mapper.viewer_3d_fig = None
                            self.mapper.viewer_3d_ax = None
                        print("✓ 3D查看器已关闭")
        
        except KeyboardInterrupt:
            print("\n用户中断")
        finally:
            self.stop()
    
    def save_point_cloud(self, timestamp):
        """保存3D点云为PLY格式"""
        filename = f"pointcloud_{timestamp}.ply"
        
        with open(filename, 'w') as f:
            # PLY文件头
            f.write("ply\n")
            f.write("format ascii 1.0\n")
            f.write(f"element vertex {len(self.mapper.point_cloud_3d)}\n")
            f.write("property float x\n")
            f.write("property float y\n")
            f.write("property float z\n")
            f.write("property uchar red\n")
            f.write("property uchar green\n")
            f.write("property uchar blue\n")
            f.write("end_header\n")
            
            # 写入点云数据
            for x, y, z, r, g, b in self.mapper.point_cloud_3d:
                f.write(f"{x} {y} {z} {r} {g} {b}\n")
    
    def stop(self):
        print("\n正在停止...")
        self.running = False
        
        # 等待主循环结束
        time.sleep(0.5)
        
        # 关闭相机
        try:
            self.stereo_camera.release()
        except:
            pass
        
        # 关闭IMU
        try:
            if self.imu_reader:
                self.imu_reader.stop()
        except:
            pass
        
        # 关闭3D查看器
        try:
            if self.mapper and self.mapper.viewer_3d_fig is not None:
                plt.close(self.mapper.viewer_3d_fig)
        except:
            pass
        
        # 关闭窗口
        try:
            cv2.destroyAllWindows()
            # 强制刷新窗口
            for _ in range(5):
                cv2.waitKey(1)
        except:
            pass
        
        print("✓ 已停止")


def main():
    print("\n" + "=" * 60)
    print("实时建图可视化")
    print("=" * 60)
    print("\n特性:")
    print("  ✓ 实时2D俯视图")
    print("  ✓ 相机运动轨迹（蓝色线）")
    print("  ✓ 特征点云（白色点）")
    print("  ✓ 手部位置标注（红/蓝色）")
    print("  ✓ IMU融合（Y轴=行进方向）")
    print("  ✓ 无需ORB-SLAM3")
    print("")
    print("坐标系说明:")
    print("  IMU: Y轴指向行进方向（前）")
    print("  地图: Y轴向上为前进方向")
    print("")
    
    system = RealtimeMappingSystem()
    
    if system.start():
        system.run()


if __name__ == "__main__":
    main()
