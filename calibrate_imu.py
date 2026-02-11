#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IMU标定工具
用于标定IMU的零偏、尺度因子和安装角度
"""

import numpy as np
import time
import json
import sys
from datetime import datetime

# 直接导入所需的类和常量
sys.path.insert(0, '/home/plusai/workspace/DataRecording')
from imu_reader import IMUReader

# 直接使用IMU配置
IMU_PORT = '/dev/ttyUSB0'
IMU_BAUDRATE = 9600


class IMUCalibrator:
    """IMU标定器"""
    
    def __init__(self):
        self.imu = None
        self.samples = []
    
    def connect_imu(self):
        """连接IMU"""
        print("正在连接IMU...")
        try:
            self.imu = IMUReader(
                port=IMU_PORT,
                baudrate=IMU_BAUDRATE,
                pitch_angle=0,  # 标定时不使用补偿
                roll_angle=0,
                yaw_angle=0
            )
            self.imu.start()
            time.sleep(2)  # 等待稳定
            print("✓ IMU已连接")
            return True
        except Exception as e:
            print(f"✗ IMU连接失败: {e}")
            return False
    
    def calibrate_static_bias(self, duration=10.0, sample_rate=100):
        """
        静态零偏标定
        
        将IMU平放在水平桌面上，测量静态输出作为零偏
        
        Args:
            duration: 采集时长（秒）
            sample_rate: 采样率（Hz）
        """
        print("\n" + "="*60)
        print("静态零偏标定")
        print("="*60)
        print("\n重要提示:")
        print("  1. 将IMU放在水平稳定的桌面上")
        print("  2. 确保IMU完全静止，不要触碰")
        print("  3. 远离震动源")
        print(f"  4. 采集将持续 {duration} 秒")
        print("\n按 Enter 开始标定...")
        input()
        
        print(f"\n开始采集数据 ({duration}秒)...")
        
        accel_samples = []
        gyro_samples = []
        
        start_time = time.time()
        sample_interval = 1.0 / sample_rate
        
        while time.time() - start_time < duration:
            data = self.imu.read(timeout=0.1)
            if data:
                accel_samples.append([data.accel_x, data.accel_y, data.accel_z])
                gyro_samples.append([data.gyro_x, data.gyro_y, data.gyro_z])
                
                # 显示进度
                elapsed = time.time() - start_time
                if int(elapsed) % 2 == 0 and elapsed - int(elapsed) < 0.1:
                    print(f"  进度: {elapsed:.1f}/{duration}s ({len(accel_samples)} 样本)")
            
            time.sleep(sample_interval)
        
        if len(accel_samples) < 100:
            print("✗ 样本数量不足，标定失败")
            return None
        
        accel_samples = np.array(accel_samples)
        gyro_samples = np.array(gyro_samples)
        
        # 计算均值（零偏）
        accel_bias = np.mean(accel_samples, axis=0)
        gyro_bias = np.mean(gyro_samples, axis=0)
        
        # 计算标准差（噪声）
        accel_std = np.std(accel_samples, axis=0)
        gyro_std = np.std(gyro_samples, axis=0)
        
        print("\n✓ 标定完成!")
        print(f"  采集样本: {len(accel_samples)}")
        print("\n加速度计零偏:")
        print(f"  X: {accel_bias[0]:7.4f} m/s² (std: {accel_std[0]:.4f})")
        print(f"  Y: {accel_bias[1]:7.4f} m/s² (std: {accel_std[1]:.4f})")
        print(f"  Z: {accel_bias[2]:7.4f} m/s² (std: {accel_std[2]:.4f})")
        
        print("\n陀螺仪零偏:")
        print(f"  X: {gyro_bias[0]:8.5f} rad/s (std: {gyro_std[0]:.5f})")
        print(f"  Y: {gyro_bias[1]:8.5f} rad/s (std: {gyro_std[1]:.5f})")
        print(f"  Z: {gyro_bias[2]:8.5f} rad/s (std: {gyro_std[2]:.5f})")
        
        # 估计安装角度（基于重力方向）
        gravity = np.linalg.norm(accel_bias)
        print(f"\n重力大小: {gravity:.3f} m/s² (理论值: 9.81)")
        
        # 计算pitch角（绕X轴的旋转）
        pitch_rad = np.arctan2(-accel_bias[1], accel_bias[2])
        pitch_deg = np.degrees(pitch_rad)
        
        # 计算roll角（绕Y轴的旋转）
        roll_rad = np.arctan2(accel_bias[0], np.sqrt(accel_bias[1]**2 + accel_bias[2]**2))
        roll_deg = np.degrees(roll_rad)
        
        print(f"\n估计的安装角度:")
        print(f"  Pitch: {pitch_deg:.1f}° (向下倾斜为负值)")
        print(f"  Roll:  {roll_deg:.1f}°")
        
        result = {
            'timestamp': datetime.now().isoformat(),
            'samples': len(accel_samples),
            'duration': duration,
            'accel_bias': accel_bias.tolist(),
            'gyro_bias': gyro_bias.tolist(),
            'accel_std': accel_std.tolist(),
            'gyro_std': gyro_std.tolist(),
            'gravity_magnitude': float(gravity),
            'estimated_pitch': float(pitch_deg),
            'estimated_roll': float(roll_deg)
        }
        
        return result
    
    def test_calibration(self, accel_bias, gyro_bias, duration=5.0):
        """
        测试标定效果
        
        Args:
            accel_bias: 加速度零偏
            gyro_bias: 陀螺仪零偏
            duration: 测试时长（秒）
        """
        print("\n" + "="*60)
        print("测试标定效果")
        print("="*60)
        print("\n将IMU平放在桌面上，观察校正后的输出...")
        print("按 Enter 开始测试...")
        input()
        
        print("\n校正后的IMU数据 (应该接近静止状态):")
        print("-"*60)
        
        start_time = time.time()
        while time.time() - start_time < duration:
            data = self.imu.read(timeout=0.1)
            if data:
                # 应用零偏校正
                accel_corrected = [
                    data.accel_x - accel_bias[0],
                    data.accel_y - accel_bias[1],
                    data.accel_z - accel_bias[2]
                ]
                gyro_corrected = [
                    data.gyro_x - gyro_bias[0],
                    data.gyro_y - gyro_bias[1],
                    data.gyro_z - gyro_bias[2]
                ]
                
                print(f"Accel: ({accel_corrected[0]:6.3f}, {accel_corrected[1]:6.3f}, {accel_corrected[2]:6.3f}) m/s² | "
                      f"Gyro: ({gyro_corrected[0]:7.4f}, {gyro_corrected[1]:7.4f}, {gyro_corrected[2]:7.4f}) rad/s")
                
                time.sleep(0.5)
        
        print("\n提示: 陀螺仪应该接近0，加速度Z应该接近±9.8 m/s²")
    
    def save_calibration(self, result, filename='imu_calibration.json'):
        """保存标定结果"""
        with open(filename, 'w') as f:
            json.dump(result, f, indent=2)
        
        print(f"\n✓ 标定结果已保存: {filename}")
        print("\n建议更新 imu_reader.py 中的校准参数:")
        print(f"  self.accel_bias = np.array([{result['accel_bias'][0]:.6f}, "
              f"{result['accel_bias'][1]:.6f}, {result['accel_bias'][2]:.6f}])")
        print(f"  self.gyro_bias = np.array([{result['gyro_bias'][0]:.6f}, "
              f"{result['gyro_bias'][1]:.6f}, {result['gyro_bias'][2]:.6f}])")
        
        print("\n建议更新 config.py 中的安装角度:")
        print(f"  IMU_PITCH_ANGLE = {result['estimated_pitch']:.1f}")
        print(f"  IMU_ROLL_ANGLE = {result['estimated_roll']:.1f}")
    
    def close(self):
        """关闭IMU连接"""
        if self.imu:
            self.imu.stop()


def main():
    print("="*60)
    print("IMU标定工具")
    print("="*60)
    
    calibrator = IMUCalibrator()
    
    if not calibrator.connect_imu():
        return
    
    try:
        # 静态零偏标定
        result = calibrator.calibrate_static_bias(duration=10.0)
        
        if result:
            # 保存结果
            calibrator.save_calibration(result)
            
            # 测试标定效果
            print("\n是否测试标定效果? (y/n): ", end='')
            if input().lower() == 'y':
                calibrator.test_calibration(
                    result['accel_bias'],
                    result['gyro_bias'],
                    duration=5.0
                )
    
    except KeyboardInterrupt:
        print("\n\n用户中断")
    
    finally:
        calibrator.close()
        print("\n标定完成")


if __name__ == '__main__':
    main()
