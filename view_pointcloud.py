#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
3D点云查看器
使用matplotlib实时显示点云
"""

import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import sys
import os


def load_ply(filename):
    """加载PLY文件"""
    points = []
    colors = []
    
    with open(filename, 'r') as f:
        # 跳过头部
        line = f.readline()
        while line.strip() != 'end_header':
            line = f.readline()
        
        # 读取点云数据
        for line in f:
            parts = line.strip().split()
            if len(parts) >= 6:
                x, y, z = float(parts[0]), float(parts[1]), float(parts[2])
                r, g, b = int(parts[3]), int(parts[4]), int(parts[5])
                points.append([x, y, z])
                colors.append([r/255.0, g/255.0, b/255.0])
    
    return np.array(points), np.array(colors)


def visualize_pointcloud(filename, downsample=1):
    """可视化点云
    
    Args:
        filename: PLY文件路径
        downsample: 降采样率（1=全部显示，2=每隔1个点，10=每隔9个点）
    """
    print(f"加载点云: {filename}")
    points, colors = load_ply(filename)
    
    if len(points) == 0:
        print("错误: 点云为空")
        return
    
    print(f"点云大小: {len(points)} 点")
    
    # 降采样
    if downsample > 1:
        points = points[::downsample]
        colors = colors[::downsample]
        print(f"降采样后: {len(points)} 点")
    
    # 创建3D图形
    fig = plt.figure(figsize=(12, 9))
    ax = fig.add_subplot(111, projection='3d')
    
    # 绘制点云
    ax.scatter(points[:, 0], points[:, 1], points[:, 2], 
              c=colors, marker='.', s=1, alpha=0.6)
    
    # 设置标签
    ax.set_xlabel('X (m)')
    ax.set_ylabel('Y (m)')
    ax.set_zlabel('Z (m)')
    ax.set_title(f'3D Point Cloud - {os.path.basename(filename)}\n{len(points)} points')
    
    # 设置相等的坐标轴比例
    max_range = np.array([
        points[:, 0].max()-points[:, 0].min(),
        points[:, 1].max()-points[:, 1].min(),
        points[:, 2].max()-points[:, 2].min()
    ]).max() / 2.0
    
    mid_x = (points[:, 0].max()+points[:, 0].min()) * 0.5
    mid_y = (points[:, 1].max()+points[:, 1].min()) * 0.5
    mid_z = (points[:, 2].max()+points[:, 2].min()) * 0.5
    
    ax.set_xlim(mid_x - max_range, mid_x + max_range)
    ax.set_ylim(mid_y - max_range, mid_y + max_range)
    ax.set_zlim(mid_z - max_range, mid_z + max_range)
    
    # 添加网格
    ax.grid(True, alpha=0.3)
    
    print("\n操作提示:")
    print("  - 鼠标拖拽: 旋转视角")
    print("  - 滚轮: 缩放")
    print("  - 关闭窗口退出")
    
    plt.show()


def main():
    if len(sys.argv) < 2:
        print("用法: python3 view_pointcloud.py <pointcloud.ply> [downsample]")
        print("示例: python3 view_pointcloud.py pointcloud_20260117_123456.ply 5")
        print("\ndownsample参数说明:")
        print("  1  - 显示全部点（可能较慢）")
        print("  5  - 每5个点显示1个（推荐）")
        print("  10 - 每10个点显示1个（快速预览）")
        
        # 查找最新的点云文件
        ply_files = [f for f in os.listdir('.') if f.endswith('.ply')]
        if ply_files:
            print(f"\n找到 {len(ply_files)} 个点云文件:")
            for f in sorted(ply_files, reverse=True)[:5]:
                print(f"  {f}")
        sys.exit(1)
    
    filename = sys.argv[1]
    downsample = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    
    if not os.path.exists(filename):
        print(f"错误: 文件不存在: {filename}")
        sys.exit(1)
    
    visualize_pointcloud(filename, downsample)


if __name__ == "__main__":
    main()
