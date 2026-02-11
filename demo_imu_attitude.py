#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IMU姿态估计演示
实时显示设备的俯仰角、翻滚角、偏航角
"""

import numpy as np
import cv2
import time
from imu_reader import IMUReader
from collections import deque

class AttitudeEstimator:
    """简单的姿态估计器（基于互补滤波）"""
    
    def __init__(self, alpha=0.98):
        """
        Args:
            alpha: 互补滤波系数（陀螺仪权重）
        """
        self.alpha = alpha
        
        # 姿态角（弧度）
        self.roll = 0.0   # 翻滚角
        self.pitch = 0.0  # 俯仰角
        self.yaw = 0.0    # 偏航角
        
        self.last_time = None
        
    def update(self, accel, gyro, timestamp):
        """
        更新姿态估计
        
        Args:
            accel: 加速度 [ax, ay, az] (m/s^2)
            gyro: 角速度 [gx, gy, gz] (rad/s)
            timestamp: 时间戳
        """
        if self.last_time is None:
            self.last_time = timestamp
            # 从加速度计初始化
            self.roll = np.arctan2(accel[1], accel[2])
            self.pitch = np.arctan2(-accel[0], np.sqrt(accel[1]**2 + accel[2]**2))
            return
        
        # 计算时间差
        dt = timestamp - self.last_time
        self.last_time = timestamp
        
        if dt <= 0 or dt > 1.0:  # 过滤异常值
            return
        
        # 陀螺仪积分（预测）
        gyro_roll = self.roll + gyro[0] * dt
        gyro_pitch = self.pitch + gyro[1] * dt
        gyro_yaw = self.yaw + gyro[2] * dt
        
        # 加速度计测量
        accel_roll = np.arctan2(accel[1], accel[2])
        accel_pitch = np.arctan2(-accel[0], np.sqrt(accel[1]**2 + accel[2]**2))
        
        # 互补滤波融合
        self.roll = self.alpha * gyro_roll + (1 - self.alpha) * accel_roll
        self.pitch = self.alpha * gyro_pitch + (1 - self.alpha) * accel_pitch
        self.yaw = gyro_yaw  # 偏航角只能从陀螺仪积分（或需要磁力计）
        
    def get_angles_deg(self):
        """返回角度（度数）"""
        return {
            'roll': np.rad2deg(self.roll),
            'pitch': np.rad2deg(self.pitch),
            'yaw': np.rad2deg(self.yaw)
        }


def draw_3d_cube(img, angles, center, size=100):
    """
    绘制3D立方体表示姿态
    
    Args:
        img: 图像
        angles: {'roll', 'pitch', 'yaw'} 角度（度）
        center: 中心点 (x, y)
        size: 立方体大小
    """
    # 转换为弧度
    roll = np.deg2rad(angles['roll'])
    pitch = np.deg2rad(angles['pitch'])
    yaw = np.deg2rad(angles['yaw'])
    
    # 旋转矩阵
    Rx = np.array([
        [1, 0, 0],
        [0, np.cos(roll), -np.sin(roll)],
        [0, np.sin(roll), np.cos(roll)]
    ])
    
    Ry = np.array([
        [np.cos(pitch), 0, np.sin(pitch)],
        [0, 1, 0],
        [-np.sin(pitch), 0, np.cos(pitch)]
    ])
    
    Rz = np.array([
        [np.cos(yaw), -np.sin(yaw), 0],
        [np.sin(yaw), np.cos(yaw), 0],
        [0, 0, 1]
    ])
    
    R = Rz @ Ry @ Rx
    
    # 立方体顶点（本地坐标）
    vertices = np.array([
        [-1, -1, -1],
        [1, -1, -1],
        [1, 1, -1],
        [-1, 1, -1],
        [-1, -1, 1],
        [1, -1, 1],
        [1, 1, 1],
        [-1, 1, 1]
    ]) * size / 2
    
    # 旋转顶点
    vertices_rotated = (R @ vertices.T).T
    
    # 投影到2D（简单正交投影）
    vertices_2d = vertices_rotated[:, :2] + np.array(center)
    vertices_2d = vertices_2d.astype(int)
    
    # 定义边
    edges = [
        (0, 1), (1, 2), (2, 3), (3, 0),  # 底面
        (4, 5), (5, 6), (6, 7), (7, 4),  # 顶面
        (0, 4), (1, 5), (2, 6), (3, 7)   # 侧面
    ]
    
    # 绘制边（后面的边用虚线，前面的用实线）
    for i, (start, end) in enumerate(edges):
        color = (0, 255, 0) if vertices_rotated[start][2] > 0 else (100, 100, 100)
        thickness = 2 if vertices_rotated[start][2] > 0 else 1
        cv2.line(img, tuple(vertices_2d[start]), tuple(vertices_2d[end]), color, thickness)
    
    # 绘制坐标轴
    axis_length = size * 1.5
    axes = np.array([
        [axis_length, 0, 0],  # X轴（红色）
        [0, axis_length, 0],  # Y轴（绿色）
        [0, 0, axis_length]   # Z轴（蓝色）
    ])
    
    axes_rotated = (R @ axes.T).T
    axes_2d = axes_rotated[:, :2] + np.array(center)
    axes_2d = axes_2d.astype(int)
    
    colors = [(0, 0, 255), (0, 255, 0), (255, 0, 0)]  # BGR: 红绿蓝
    labels = ['X', 'Y', 'Z']
    
    for i, (color, label) in enumerate(zip(colors, labels)):
        cv2.arrowedLine(img, center, tuple(axes_2d[i]), color, 2, tipLength=0.3)
        cv2.putText(img, label, tuple(axes_2d[i] + 10), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)


def draw_angle_gauge(img, angle, label, position, max_angle=90):
    """
    绘制角度仪表盘
    
    Args:
        img: 图像
        angle: 当前角度
        label: 标签
        position: 位置 (x, y)
        max_angle: 最大角度
    """
    x, y = position
    radius = 60
    
    # 绘制圆形背景
    cv2.circle(img, (x, y), radius, (50, 50, 50), -1)
    cv2.circle(img, (x, y), radius, (255, 255, 255), 2)
    
    # 绘制刻度
    for i in range(-max_angle, max_angle + 1, 30):
        angle_rad = np.deg2rad(i)
        x1 = int(x + radius * 0.8 * np.cos(angle_rad - np.pi/2))
        y1 = int(y + radius * 0.8 * np.sin(angle_rad - np.pi/2))
        x2 = int(x + radius * 0.9 * np.cos(angle_rad - np.pi/2))
        y2 = int(y + radius * 0.9 * np.sin(angle_rad - np.pi/2))
        cv2.line(img, (x1, y1), (x2, y2), (200, 200, 200), 1)
    
    # 绘制指针
    angle_clamped = np.clip(angle, -max_angle, max_angle)
    angle_rad = np.deg2rad(angle_clamped)
    x_end = int(x + radius * 0.7 * np.cos(angle_rad - np.pi/2))
    y_end = int(y + radius * 0.7 * np.sin(angle_rad - np.pi/2))
    cv2.line(img, (x, y), (x_end, y_end), (0, 255, 255), 3)
    cv2.circle(img, (x, y), 5, (0, 255, 255), -1)
    
    # 显示数值
    cv2.putText(img, label, (x - 40, y + radius + 25),
               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    cv2.putText(img, f"{angle:.1f}°", (x - 30, y + radius + 50),
               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)


def main():
    print("=" * 60)
    print("IMU姿态估计演示")
    print("=" * 60)
    print("功能: 实时显示设备的俯仰角、翻滚角、偏航角")
    print("可视化: 3D立方体 + 角度仪表盘")
    print("按 'q' 键退出")
    print("=" * 60)
    
    # 初始化IMU
    imu = IMUReader(port='/dev/ttyUSB0', baudrate=115200, mode='serial')
    
    try:
        imu.start()
        time.sleep(1)
        
        # 可选：静态校准
        print("\n是否进行静态校准？（保持设备静止，y/n）")
        if input().lower() == 'y':
            imu.calibrate_static(duration=3.0)
        
        # 初始化姿态估计器
        estimator = AttitudeEstimator(alpha=0.98)
        
        # 角度历史（用于绘制曲线）
        history_length = 200
        roll_history = deque(maxlen=history_length)
        pitch_history = deque(maxlen=history_length)
        yaw_history = deque(maxlen=history_length)
        
        print("\n开始姿态估计...\n")
        
        while True:
            # 读取IMU数据
            data = imu.read(timeout=0.1)
            if data is None:
                continue
            
            # 更新姿态
            accel = np.array([data.accel_x, data.accel_y, data.accel_z])
            gyro = np.array([data.gyro_x, data.gyro_y, data.gyro_z])
            estimator.update(accel, gyro, data.timestamp)
            
            # 获取角度
            angles = estimator.get_angles_deg()
            
            # 记录历史
            roll_history.append(angles['roll'])
            pitch_history.append(angles['pitch'])
            yaw_history.append(angles['yaw'])
            
            # 创建显示图像
            img = np.zeros((720, 1280, 3), dtype=np.uint8)
            
            # 标题
            cv2.putText(img, "IMU Attitude Estimation", (20, 40),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 2)
            
            # 左侧：3D立方体
            draw_3d_cube(img, angles, (250, 300), size=150)
            
            # 右侧：角度仪表盘
            draw_angle_gauge(img, angles['roll'], 'Roll', (640, 180))
            draw_angle_gauge(img, angles['pitch'], 'Pitch', (900, 180))
            draw_angle_gauge(img, angles['yaw'] % 360 - 180, 'Yaw', (1100, 180))
            
            # 底部：角度历史曲线
            if len(roll_history) > 1:
                # 绘制网格
                chart_x, chart_y = 100, 450
                chart_w, chart_h = 1100, 200
                cv2.rectangle(img, (chart_x, chart_y), 
                            (chart_x + chart_w, chart_y + chart_h), 
                            (50, 50, 50), -1)
                cv2.rectangle(img, (chart_x, chart_y), 
                            (chart_x + chart_w, chart_y + chart_h), 
                            (255, 255, 255), 1)
                
                # 绘制曲线
                scale = chart_h / 180.0  # 180度范围
                for i in range(len(roll_history) - 1):
                    x1 = chart_x + int(i * chart_w / history_length)
                    x2 = chart_x + int((i + 1) * chart_w / history_length)
                    
                    # Roll曲线（红色）
                    y1 = chart_y + chart_h // 2 - int(roll_history[i] * scale)
                    y2 = chart_y + chart_h // 2 - int(roll_history[i + 1] * scale)
                    cv2.line(img, (x1, y1), (x2, y2), (0, 0, 255), 2)
                    
                    # Pitch曲线（绿色）
                    y1 = chart_y + chart_h // 2 - int(pitch_history[i] * scale)
                    y2 = chart_y + chart_h // 2 - int(pitch_history[i + 1] * scale)
                    cv2.line(img, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    
                    # Yaw曲线（蓝色）
                    yaw1 = (yaw_history[i] % 360) - 180
                    yaw2 = (yaw_history[i + 1] % 360) - 180
                    y1 = chart_y + chart_h // 2 - int(yaw1 * scale)
                    y2 = chart_y + chart_h // 2 - int(yaw2 * scale)
                    cv2.line(img, (x1, y1), (x2, y2), (255, 0, 0), 2)
                
                # 中心线
                cv2.line(img, (chart_x, chart_y + chart_h // 2),
                        (chart_x + chart_w, chart_y + chart_h // 2),
                        (100, 100, 100), 1)
                
                # 图例
                cv2.putText(img, "Roll", (chart_x + 10, chart_y + 20),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
                cv2.putText(img, "Pitch", (chart_x + 80, chart_y + 20),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                cv2.putText(img, "Yaw", (chart_x + 160, chart_y + 20),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 2)
            
            # 显示原始数据
            info_y = 450
            cv2.putText(img, f"Accel: [{accel[0]:6.2f}, {accel[1]:6.2f}, {accel[2]:6.2f}] m/s^2",
                       (20, info_y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
            cv2.putText(img, f"Gyro:  [{gyro[0]:6.3f}, {gyro[1]:6.3f}, {gyro[2]:6.3f}] rad/s",
                       (20, info_y + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
            
            # 显示图像
            cv2.imshow('IMU Attitude Estimation', img)
            
            # 键盘控制
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
    
    except KeyboardInterrupt:
        print("\n中断...")
    
    finally:
        imu.stop()
        cv2.destroyAllWindows()
        print("演示结束")


if __name__ == "__main__":
    main()
