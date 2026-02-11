#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
轨迹可视化演示
从rosbag中提取IMU和相机数据，绘制3D轨迹
"""

import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import sqlite3
import pickle
from pathlib import Path

def read_rosbag_db3(bag_path):
    """
    从ROS 2 bag的db3文件中读取IMU数据
    
    Returns:
        timestamps, positions, orientations
    """
    db_file = Path(bag_path) / f"{Path(bag_path).name}_0.db3"
    
    if not db_file.exists():
        print(f"错误: 找不到数据库文件 {db_file}")
        return None, None, None
    
    conn = sqlite3.connect(str(db_file))
    cursor = conn.cursor()
    
    # 查询IMU话题的消息
    cursor.execute("""
        SELECT m.timestamp, m.data 
        FROM messages m
        JOIN topics t ON m.topic_id = t.id
        WHERE t.name = '/imu/data'
        ORDER BY m.timestamp
    """)
    
    timestamps = []
    accels = []
    gyros = []
    
    for row in cursor.fetchall():
        timestamp = row[0] / 1e9  # 转换为秒
        data = row[1]
        
        # 简单解析（这里需要根据实际消息格式调整）
        # 实际应该使用rosbag2_py或rclpy来正确解析
        timestamps.append(timestamp)
    
    conn.close()
    
    if len(timestamps) == 0:
        print("警告: 未找到IMU数据")
        return None, None, None
    
    print(f"读取了 {len(timestamps)} 条IMU消息")
    return np.array(timestamps), None, None


def simple_imu_integration(accels, gyros, timestamps):
    """
    简单的IMU积分估计轨迹（仅用于演示）
    
    注意：实际VIO使用复杂的优化算法，精度远高于此
    """
    n = len(timestamps)
    positions = np.zeros((n, 3))
    velocities = np.zeros((n, 3))
    
    for i in range(1, n):
        dt = timestamps[i] - timestamps[i-1]
        if dt > 0 and dt < 1.0:
            # 简单的双重积分（会快速漂移）
            velocities[i] = velocities[i-1] + accels[i-1] * dt
            positions[i] = positions[i-1] + velocities[i-1] * dt
    
    return positions


def plot_3d_trajectory(positions, title="3D Trajectory"):
    """绘制3D轨迹"""
    fig = plt.figure(figsize=(12, 8))
    ax = fig.add_subplot(111, projection='3d')
    
    # 绘制轨迹
    ax.plot(positions[:, 0], positions[:, 1], positions[:, 2], 
            'b-', linewidth=2, label='Trajectory')
    
    # 标记起点和终点
    ax.scatter(positions[0, 0], positions[0, 1], positions[0, 2],
              c='g', s=100, marker='o', label='Start')
    ax.scatter(positions[-1, 0], positions[-1, 1], positions[-1, 2],
              c='r', s=100, marker='x', label='End')
    
    # 设置标签
    ax.set_xlabel('X (m)')
    ax.set_ylabel('Y (m)')
    ax.set_zlabel('Z (m)')
    ax.set_title(title)
    ax.legend()
    
    # 设置相同的坐标轴范围
    max_range = np.array([
        positions[:, 0].max() - positions[:, 0].min(),
        positions[:, 1].max() - positions[:, 1].min(),
        positions[:, 2].max() - positions[:, 2].min()
    ]).max() / 2.0
    
    mid_x = (positions[:, 0].max() + positions[:, 0].min()) * 0.5
    mid_y = (positions[:, 1].max() + positions[:, 1].min()) * 0.5
    mid_z = (positions[:, 2].max() + positions[:, 2].min()) * 0.5
    
    ax.set_xlim(mid_x - max_range, mid_x + max_range)
    ax.set_ylim(mid_y - max_range, mid_y + max_range)
    ax.set_zlim(mid_z - max_range, mid_z + max_range)
    
    plt.tight_layout()
    return fig


def plot_trajectory_components(timestamps, positions):
    """绘制轨迹的X、Y、Z分量随时间变化"""
    fig, axes = plt.subplots(3, 1, figsize=(12, 8))
    
    labels = ['X', 'Y', 'Z']
    colors = ['r', 'g', 'b']
    
    for i in range(3):
        axes[i].plot(timestamps, positions[:, i], color=colors[i], linewidth=2)
        axes[i].set_ylabel(f'{labels[i]} (m)')
        axes[i].grid(True, alpha=0.3)
        axes[i].set_title(f'{labels[i]}-axis Position over Time')
    
    axes[2].set_xlabel('Time (s)')
    plt.tight_layout()
    return fig


def create_demo_trajectory():
    """
    创建演示轨迹（模拟VIO输出）
    用于展示可视化效果
    """
    print("=" * 60)
    print("3D轨迹可视化演示")
    print("=" * 60)
    print("演示内容: 模拟VIO系统输出的3D运动轨迹")
    print("=" * 60)
    
    # 模拟一个8字形轨迹
    t = np.linspace(0, 20, 500)
    
    # 8字形参数方程
    positions = np.zeros((len(t), 3))
    positions[:, 0] = 2 * np.sin(t)  # X: 左右摆动
    positions[:, 1] = 3 * np.sin(2 * t)  # Y: 前后移动（频率2倍）
    positions[:, 2] = 0.5 * np.sin(3 * t) + 1.0  # Z: 上下起伏
    
    # 添加少量噪声（模拟真实VIO的小误差）
    positions += np.random.normal(0, 0.02, positions.shape)
    
    print(f"\n轨迹统计:")
    print(f"  总路程: {np.sum(np.linalg.norm(np.diff(positions, axis=0), axis=1)):.2f} 米")
    print(f"  X范围: [{positions[:, 0].min():.2f}, {positions[:, 0].max():.2f}] 米")
    print(f"  Y范围: [{positions[:, 1].min():.2f}, {positions[:, 1].max():.2f}] 米")
    print(f"  Z范围: [{positions[:, 2].min():.2f}, {positions[:, 2].max():.2f}] 米")
    
    # 绘制3D轨迹
    print("\n绘制3D轨迹图...")
    fig1 = plot_3d_trajectory(positions, "VIO 3D Trajectory (Figure-8 Pattern)")
    
    # 绘制各轴分量
    print("绘制时间序列图...")
    fig2 = plot_trajectory_components(t, positions)
    
    # 保存图像
    fig1.savefig('trajectory_3d.png', dpi=150)
    fig2.savefig('trajectory_components.png', dpi=150)
    print("\n图像已保存:")
    print("  - trajectory_3d.png")
    print("  - trajectory_components.png")
    
    plt.show()


def visualize_real_trajectory(bag_path):
    """
    可视化真实rosbag中的轨迹
    需要先运行VIO算法生成位姿数据
    """
    print(f"读取rosbag: {bag_path}")
    
    # TODO: 实现从rosbag读取位姿话题
    # 例如从 /slam/pose 或 ORB-SLAM3输出的话题
    
    print("注意: 此功能需要先运行VIO/SLAM算法生成位姿数据")
    print("推荐流程:")
    print("  1. 录制rosbag（图像+IMU）")
    print("  2. 运行ORB-SLAM3或VINS-Fusion")
    print("  3. 保存轨迹到文件")
    print("  4. 使用本脚本可视化")


def main():
    import sys
    
    if len(sys.argv) > 1:
        bag_path = sys.argv[1]
        visualize_real_trajectory(bag_path)
    else:
        # 运行演示
        create_demo_trajectory()


if __name__ == "__main__":
    main()
