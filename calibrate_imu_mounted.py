#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IMU实际安装姿态标定工具
按照IMU实际安装位置进行标定（不移动IMU）
"""

import serial
import numpy as np
import time
import json
from datetime import datetime


def parse_wit_packet(ser):
    """解析WIT协议数据包"""
    accel_data = None
    gyro_data = None
    
    while True:
        byte = ser.read(1)
        if not byte or byte[0] != 0x55:
            continue
        
        type_byte = ser.read(1)
        if not type_byte:
            continue
        
        packet_type = type_byte[0]
        data_bytes = ser.read(9)
        if len(data_bytes) != 9:
            continue
        
        checksum = (0x55 + packet_type + sum(data_bytes[:8])) & 0xFF
        if checksum != data_bytes[8]:
            continue
        
        if packet_type == 0x51:  # 加速度
            ax_raw = int.from_bytes(data_bytes[0:2], 'little', signed=True)
            ay_raw = int.from_bytes(data_bytes[2:4], 'little', signed=True)
            az_raw = int.from_bytes(data_bytes[4:6], 'little', signed=True)
            
            ax = (ax_raw / 32768.0) * 16.0 * 9.8
            ay = (ay_raw / 32768.0) * 16.0 * 9.8
            az = (az_raw / 32768.0) * 16.0 * 9.8
            accel_data = [ax, ay, az]
            
        elif packet_type == 0x52:  # 角速度
            gx_raw = int.from_bytes(data_bytes[0:2], 'little', signed=True)
            gy_raw = int.from_bytes(data_bytes[2:4], 'little', signed=True)
            gz_raw = int.from_bytes(data_bytes[4:6], 'little', signed=True)
            
            gx = (gx_raw / 32768.0) * 2000.0 * (np.pi / 180.0)
            gy = (gy_raw / 32768.0) * 2000.0 * (np.pi / 180.0)
            gz = (gz_raw / 32768.0) * 2000.0 * (np.pi / 180.0)
            gyro_data = [gx, gy, gz]
        
        if accel_data is not None and gyro_data is not None:
            return accel_data, gyro_data


def calibrate_imu_mounted(port='/dev/ttyUSB0', baudrate=9600, duration=10.0):
    """
    按实际安装姿态标定IMU
    
    重要：IMU保持实际安装位置，系统静止状态下标定
    """
    print("="*60)
    print("IMU实际安装姿态标定")
    print("="*60)
    print("\n重要提示:")
    print("  1. ⚠️  不要移动IMU，保持实际安装位置")
    print("  2. 确保整个设备完全静止")
    print("  3. 远离震动源")
    print(f"  4. 采集将持续 {duration} 秒")
    print("\n说明:")
    print("  - 此方法按IMU实际安装角度标定")
    print("  - 标定后无需角度补偿（零偏已包含安装姿态）")
    print("\n按 Enter 开始标定...")
    input()
    
    # 连接串口
    print("\n正在连接IMU...")
    try:
        ser = serial.Serial(port, baudrate, timeout=1.0)
        time.sleep(2)
        print("✓ 串口已连接")
    except Exception as e:
        print(f"✗ 串口连接失败: {e}")
        return None
    
    # 采集数据
    print(f"\n开始采集数据 ({duration}秒)...")
    print("保持设备静止...")
    accel_samples = []
    gyro_samples = []
    
    start_time = time.time()
    last_print = 0
    
    while time.time() - start_time < duration:
        try:
            accel, gyro = parse_wit_packet(ser)
            accel_samples.append(accel)
            gyro_samples.append(gyro)
            
            elapsed = time.time() - start_time
            if int(elapsed) > last_print:
                last_print = int(elapsed)
                print(f"  进度: {elapsed:.1f}/{duration}s ({len(accel_samples)} 样本)")
        
        except Exception as e:
            continue
    
    ser.close()
    
    if len(accel_samples) < 100:
        print("✗ 样本数量不足")
        return None
    
    # 计算统计
    accel_samples = np.array(accel_samples)
    gyro_samples = np.array(gyro_samples)
    
    accel_bias = np.mean(accel_samples, axis=0)
    gyro_bias = np.mean(gyro_samples, axis=0)
    
    accel_std = np.std(accel_samples, axis=0)
    gyro_std = np.std(gyro_samples, axis=0)
    
    gravity = np.linalg.norm(accel_bias)
    
    # 打印结果
    print("\n" + "="*60)
    print("✓ 标定完成!")
    print("="*60)
    print(f"\n采集样本数: {len(accel_samples)}")
    print(f"重力大小: {gravity:.3f} m/s² (理论值: 9.81)")
    
    print("\n【静态零偏】(当前安装姿态的静态读数)")
    print(f"  Accel X: {accel_bias[0]:7.4f} m/s² (std: {accel_std[0]:.4f})")
    print(f"  Accel Y: {accel_bias[1]:7.4f} m/s² (std: {accel_std[1]:.4f})")
    print(f"  Accel Z: {accel_bias[2]:7.4f} m/s² (std: {accel_std[2]:.4f})")
    
    print(f"\n  Gyro X: {gyro_bias[0]:8.5f} rad/s (std: {gyro_std[0]:.5f})")
    print(f"  Gyro Y: {gyro_bias[1]:8.5f} rad/s (std: {gyro_std[1]:.5f})")
    print(f"  Gyro Z: {gyro_bias[2]:8.5f} rad/s (std: {gyro_std[2]:.5f})")
    
    # 保存结果
    result = {
        'timestamp': datetime.now().isoformat(),
        'calibration_type': 'mounted',
        'samples': len(accel_samples),
        'duration': duration,
        'accel_bias': accel_bias.tolist(),
        'gyro_bias': gyro_bias.tolist(),
        'accel_std': accel_std.tolist(),
        'gyro_std': gyro_std.tolist(),
        'gravity_magnitude': float(gravity)
    }
    
    filename = 'imu_calibration_mounted.json'
    with open(filename, 'w') as f:
        json.dump(result, f, indent=2)
    
    print(f"\n✓ 标定数据已保存: {filename}")
    
    # 提供配置建议
    print("\n" + "="*60)
    print("请更新配置:")
    print("="*60)
    
    print("\n【1. 在 imu_reader.py 中更新零偏】")
    print(f"  self.accel_bias = np.array([{accel_bias[0]:.6f}, {accel_bias[1]:.6f}, {accel_bias[2]:.6f}])")
    print(f"  self.gyro_bias = np.array([{gyro_bias[0]:.6f}, {gyro_bias[1]:.6f}, {gyro_bias[2]:.6f}])")
    
    print("\n【2. 在 config.py 中禁用角度补偿】")
    print("  IMU_PITCH_ANGLE = 0.0  # 已按安装姿态标定，无需补偿")
    print("  IMU_ROLL_ANGLE = 0.0")
    print("  IMU_YAW_ANGLE = 0.0")
    
    print("\n" + "="*60)
    print("说明:")
    print("  - 零偏已包含IMU安装角度的重力分量")
    print("  - 无需再进行角度旋转补偿")
    print("  - 标定后陀螺仪应接近0")
    print("="*60)
    
    return result


if __name__ == '__main__':
    calibrate_imu_mounted()
