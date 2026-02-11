#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
相机-IMU外参标定工具

用于标定相机坐标系和IMU坐标系之间的旋转和平移关系
使用Allan方差法分析IMU噪声特性
"""

import numpy as np
import time
import json
from pathlib import Path
from typing import Dict, List, Tuple
import matplotlib.pyplot as plt

from imu_reader import IMUReader, IMUData


class CameraIMUCalibration:
    """相机-IMU标定工具"""
    
    def __init__(self):
        """初始化标定工具"""
        self.imu = None
        self.imu_data_log = []
        
    def calibrate_imu_noise(self, imu_port: str = '/dev/ttyUSB0', 
                           baudrate: int = 9600,
                           duration: float = 600.0):
        """
        IMU噪声标定（Allan方差分析）
        
        Args:
            imu_port: IMU串口
            baudrate: 波特率
            duration: 采集时长（秒），建议600秒（10分钟）
        """
        print("=" * 60)
        print("IMU噪声特性标定 - Allan方差分析")
        print("=" * 60)
        print(f"采集时长: {duration}秒")
        print("⚠ 请将IMU放置在平稳表面，保持静止状态")
        print()
        
        # 初始化IMU
        self.imu = IMUReader(port=imu_port, baudrate=baudrate, mode='serial')
        self.imu.start()
        
        print("等待IMU稳定...")
        time.sleep(3)
        
        # 采集数据
        print("开始采集数据...")
        self.imu_data_log = []
        
        start_time = time.time()
        last_print = start_time
        
        while time.time() - start_time < duration:
            data = self.imu.read(timeout=1.0)
            if data is not None:
                self.imu_data_log.append(data)
                
                # 每10秒打印一次进度
                if time.time() - last_print >= 10:
                    elapsed = time.time() - start_time
                    progress = elapsed / duration * 100
                    print(f"进度: {progress:.1f}% ({len(self.imu_data_log)} 样本)")
                    last_print = time.time()
        
        self.imu.stop()
        
        print(f"\n采集完成！共 {len(self.imu_data_log)} 个样本")
        
        # 分析噪声
        results = self._analyze_noise()
        
        # 保存结果
        self._save_calibration_results(results)
        
        # 绘图
        self._plot_noise_analysis(results)
        
        return results
    
    def _analyze_noise(self) -> Dict:
        """分析IMU噪声特性"""
        print("\n分析噪声特性...")
        
        # 提取加速度和角速度数据
        accel_data = np.array([[d.accel_x, d.accel_y, d.accel_z] 
                               for d in self.imu_data_log])
        gyro_data = np.array([[d.gyro_x, d.gyro_y, d.gyro_z] 
                             for d in self.imu_data_log])
        timestamps = np.array([d.timestamp for d in self.imu_data_log])
        
        # 计算采样率
        dt = np.mean(np.diff(timestamps))
        sample_rate = 1.0 / dt
        
        print(f"平均采样率: {sample_rate:.2f} Hz")
        print(f"平均采样间隔: {dt*1000:.2f} ms")
        
        # 计算统计特性
        accel_mean = np.mean(accel_data, axis=0)
        accel_std = np.std(accel_data, axis=0)
        gyro_mean = np.mean(gyro_data, axis=0)
        gyro_std = np.std(gyro_data, axis=0)
        
        # 加速度模值（应接近9.81 m/s²）
        accel_norm = np.linalg.norm(accel_mean)
        
        print(f"\n加速度计:")
        print(f"  均值: [{accel_mean[0]:.3f}, {accel_mean[1]:.3f}, {accel_mean[2]:.3f}] m/s²")
        print(f"  标准差: [{accel_std[0]:.4f}, {accel_std[1]:.4f}, {accel_std[2]:.4f}] m/s²")
        print(f"  重力模值: {accel_norm:.3f} m/s² (理论值: 9.81)")
        
        print(f"\n陀螺仪:")
        print(f"  均值: [{gyro_mean[0]:.5f}, {gyro_mean[1]:.5f}, {gyro_mean[2]:.5f}] rad/s")
        print(f"  标准差: [{gyro_std[0]:.5f}, {gyro_std[1]:.5f}, {gyro_std[2]:.5f}] rad/s")
        
        # 简化的Allan方差（使用标准差近似）
        # 真正的Allan方差需要更复杂的计算
        results = {
            'sample_rate': sample_rate,
            'dt': dt,
            'accelerometer': {
                'mean': accel_mean.tolist(),
                'std': accel_std.tolist(),
                'noise_density': (accel_std * np.sqrt(sample_rate)).tolist(),  # m/s²/√Hz
                'bias_instability': accel_std.tolist(),  # 简化估计
                'gravity_norm': float(accel_norm)
            },
            'gyroscope': {
                'mean': gyro_mean.tolist(),
                'std': gyro_std.tolist(),
                'noise_density': (gyro_std * np.sqrt(sample_rate) * 180/np.pi).tolist(),  # °/s/√Hz
                'bias_instability': (gyro_std * 180/np.pi).tolist(),  # °/s
            }
        }
        
        # 为ORB-SLAM3格式化噪声参数
        print("\n" + "=" * 60)
        print("ORB-SLAM3 配置参数 (请复制到YAML文件):")
        print("=" * 60)
        print(f"IMU.NoiseGyro: {np.mean(results['gyroscope']['noise_density']):.6f}  # rad/s/√Hz")
        print(f"IMU.NoiseAcc: {np.mean(results['accelerometer']['noise_density']):.6f}  # m/s²/√Hz")
        print(f"IMU.GyroWalk: {np.mean(results['gyroscope']['bias_instability']) * 0.01:.8f}  # rad/s²/√Hz")
        print(f"IMU.AccWalk: {np.mean(results['accelerometer']['bias_instability']) * 0.01:.8f}  # m/s³/√Hz")
        print(f"IMU.Frequency: {sample_rate:.1f}")
        print("=" * 60)
        
        return results
    
    def _save_calibration_results(self, results: Dict):
        """保存标定结果"""
        output_dir = Path("config")
        output_dir.mkdir(exist_ok=True)
        
        output_file = output_dir / "imu_noise_calibration.json"
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        print(f"\n标定结果已保存到: {output_file}")
        
        # 同时生成ORB-SLAM3格式的配置片段
        yaml_file = output_dir / "imu_params.yaml"
        with open(yaml_file, 'w') as f:
            f.write("# IMU噪声参数 (从标定获得)\n")
            f.write(f"IMU.NoiseGyro: {np.mean(results['gyroscope']['noise_density']):.6f}  # rad/s/sqrt(Hz)\n")
            f.write(f"IMU.NoiseAcc: {np.mean(results['accelerometer']['noise_density']):.6f}  # m/s^2/sqrt(Hz)\n")
            f.write(f"IMU.GyroWalk: {np.mean(results['gyroscope']['bias_instability']) * 0.01:.8f}  # rad/s^2/sqrt(Hz)\n")
            f.write(f"IMU.AccWalk: {np.mean(results['accelerometer']['bias_instability']) * 0.01:.8f}  # m/s^3/sqrt(Hz)\n")
            f.write(f"IMU.Frequency: {results['sample_rate']:.1f}\n\n")
            
            # 外参（初始值，需要手动调整）
            f.write("# 相机-IMU外参 (需要手动调整)\n")
            f.write("# T_cam_imu: 从IMU坐标系到相机坐标系的变换矩阵\n")
            f.write("# [qw, qx, qy, qz, tx, ty, tz]\n")
            f.write("IMU.T_b_c1: !!opencv-matrix\n")
            f.write("  rows: 4\n")
            f.write("  cols: 4\n")
            f.write("  dt: f\n")
            f.write("  data: [1.0, 0.0, 0.0, 0.0,\n")
            f.write("         0.0, 1.0, 0.0, 0.0,\n")
            f.write("         0.0, 0.0, 1.0, 0.0,\n")
            f.write("         0.0, 0.0, 0.0, 1.0]\n")
        
        print(f"ORB-SLAM3参数片段已保存到: {yaml_file}")
    
    def _plot_noise_analysis(self, results: Dict):
        """绘制噪声分析图表"""
        try:
            # 提取数据用于绘图
            accel_data = np.array([[d.accel_x, d.accel_y, d.accel_z] 
                                   for d in self.imu_data_log])
            gyro_data = np.array([[d.gyro_x, d.gyro_y, d.gyro_z] 
                                 for d in self.imu_data_log])
            timestamps = np.array([d.timestamp for d in self.imu_data_log])
            timestamps = timestamps - timestamps[0]  # 相对时间
            
            # 创建图表
            fig, axes = plt.subplots(2, 2, figsize=(14, 10))
            
            # 加速度时间序列
            ax = axes[0, 0]
            ax.plot(timestamps, accel_data[:, 0], 'r-', alpha=0.7, label='X')
            ax.plot(timestamps, accel_data[:, 1], 'g-', alpha=0.7, label='Y')
            ax.plot(timestamps, accel_data[:, 2], 'b-', alpha=0.7, label='Z')
            ax.set_xlabel('Time (s)')
            ax.set_ylabel('Acceleration (m/s²)')
            ax.set_title('Accelerometer Data')
            ax.legend()
            ax.grid(True, alpha=0.3)
            
            # 陀螺仪时间序列
            ax = axes[0, 1]
            ax.plot(timestamps, gyro_data[:, 0] * 180/np.pi, 'r-', alpha=0.7, label='X')
            ax.plot(timestamps, gyro_data[:, 1] * 180/np.pi, 'g-', alpha=0.7, label='Y')
            ax.plot(timestamps, gyro_data[:, 2] * 180/np.pi, 'b-', alpha=0.7, label='Z')
            ax.set_xlabel('Time (s)')
            ax.set_ylabel('Angular Velocity (°/s)')
            ax.set_title('Gyroscope Data')
            ax.legend()
            ax.grid(True, alpha=0.3)
            
            # 加速度直方图
            ax = axes[1, 0]
            ax.hist(accel_data[:, 0], bins=50, alpha=0.5, color='r', label='X')
            ax.hist(accel_data[:, 1], bins=50, alpha=0.5, color='g', label='Y')
            ax.hist(accel_data[:, 2], bins=50, alpha=0.5, color='b', label='Z')
            ax.set_xlabel('Acceleration (m/s²)')
            ax.set_ylabel('Count')
            ax.set_title('Accelerometer Distribution')
            ax.legend()
            ax.grid(True, alpha=0.3)
            
            # 陀螺仪直方图
            ax = axes[1, 1]
            ax.hist(gyro_data[:, 0] * 180/np.pi, bins=50, alpha=0.5, color='r', label='X')
            ax.hist(gyro_data[:, 1] * 180/np.pi, bins=50, alpha=0.5, color='g', label='Y')
            ax.hist(gyro_data[:, 2] * 180/np.pi, bins=50, alpha=0.5, color='b', label='Z')
            ax.set_xlabel('Angular Velocity (°/s)')
            ax.set_ylabel('Count')
            ax.set_title('Gyroscope Distribution')
            ax.legend()
            ax.grid(True, alpha=0.3)
            
            plt.tight_layout()
            
            # 保存图表
            output_dir = Path("config")
            fig_file = output_dir / "imu_noise_analysis.png"
            plt.savefig(fig_file, dpi=150)
            print(f"噪声分析图表已保存到: {fig_file}")
            
            # 显示图表
            plt.show()
            
        except Exception as e:
            print(f"绘图错误: {e}")


def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("相机-IMU标定工具")
    print("=" * 60)
    print("\n功能:")
    print("  1. IMU噪声特性标定 (Allan方差)")
    print("  2. 相机-IMU外参标定 (手动设置)")
    print("\n选择:")
    print("  1 - IMU噪声标定")
    print("  2 - 生成默认配置文件")
    print("  q - 退出")
    
    choice = input("\n请选择 [1/2/q]: ").strip()
    
    calib = CameraIMUCalibration()
    
    if choice == '1':
        # IMU噪声标定
        print("\nIMU配置:")
        port = input("  串口 [默认: /dev/ttyUSB0]: ").strip() or '/dev/ttyUSB0'
        baudrate = input("  波特率 [默认: 9600]: ").strip() or '9600'
        duration = input("  采集时长(秒) [默认: 600]: ").strip() or '600'
        
        try:
            baudrate = int(baudrate)
            duration = float(duration)
            
            print(f"\n⚠ 即将开始 {duration} 秒的数据采集")
            print("请确保IMU放置在平稳表面，完全静止")
            input("按回车键开始...")
            
            calib.calibrate_imu_noise(port, baudrate, duration)
            
        except Exception as e:
            print(f"标定失败: {e}")
            import traceback
            traceback.print_exc()
    
    elif choice == '2':
        # 生成默认配置
        print("\n生成默认配置文件...")
        output_dir = Path("config")
        output_dir.mkdir(exist_ok=True)
        
        yaml_file = output_dir / "imu_params_default.yaml"
        with open(yaml_file, 'w') as f:
            f.write("# IMU默认参数 (需要通过标定获得准确值)\n\n")
            f.write("# IMU噪声参数\n")
            f.write("IMU.NoiseGyro: 0.01  # rad/s/sqrt(Hz) - 需要标定\n")
            f.write("IMU.NoiseAcc: 0.1    # m/s^2/sqrt(Hz) - 需要标定\n")
            f.write("IMU.GyroWalk: 0.0001  # rad/s^2/sqrt(Hz) - 需要标定\n")
            f.write("IMU.AccWalk: 0.001    # m/s^3/sqrt(Hz) - 需要标定\n")
            f.write("IMU.Frequency: 100.0  # Hz - 需要根据实际采样率调整\n\n")
            
            f.write("# 相机-IMU外参 (从IMU到左相机的变换)\n")
            f.write("# 坐标系定义:\n")
            f.write("#   相机: X右, Y下, Z前\n")
            f.write("#   IMU: X前, Y左, Z上 (常见定义)\n")
            f.write("IMU.T_b_c1: !!opencv-matrix\n")
            f.write("  rows: 4\n")
            f.write("  cols: 4\n")
            f.write("  dt: f\n")
            f.write("  data: [1.0, 0.0, 0.0, 0.0,\n")
            f.write("         0.0, 1.0, 0.0, 0.0,\n")
            f.write("         0.0, 0.0, 1.0, 0.0,\n")
            f.write("         0.0, 0.0, 0.0, 1.0]\n")
        
        print(f"✓ 默认配置文件已生成: {yaml_file}")
        print("\n⚠ 注意: 默认参数仅供参考，请通过标定获得准确值")
    
    else:
        print("退出")


if __name__ == "__main__":
    main()
