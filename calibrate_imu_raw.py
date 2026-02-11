#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IMU原始数据标定工具
直接读取串口原始数据，不应用任何校准和补偿
"""

import serial
import numpy as np
import time
import json
from datetime import datetime


def parse_wit_packet(ser):
    """解析WIT协议数据包（返回原始数据，无任何校准）"""
    accel_data = None
    gyro_data = None
    
    while True:
        # 查找包头 0x55
        byte = ser.read(1)
        if not byte or byte[0] != 0x55:
            continue
        
        # 读取包类型
        type_byte = ser.read(1)
        if not type_byte:
            continue
        
        packet_type = type_byte[0]
        
        # 读取数据和校验和
        data_bytes = ser.read(9)
        if len(data_bytes) != 9:
            continue
        
        # 验证校验和
        checksum = (0x55 + packet_type + sum(data_bytes[:8])) & 0xFF
        if checksum != data_bytes[8]:
            continue
        
        # 解析数据
        if packet_type == 0x51:  # 加速度
            ax_raw = int.from_bytes(data_bytes[0:2], 'little', signed=True)
            ay_raw = int.from_bytes(data_bytes[2:4], 'little', signed=True)
            az_raw = int.from_bytes(data_bytes[4:6], 'little', signed=True)
            
            # WIT协议: 加速度量程±16g，原始值/32768 * 16 * 9.8
            ax = (ax_raw / 32768.0) * 16.0 * 9.8
            ay = (ay_raw / 32768.0) * 16.0 * 9.8
            az = (az_raw / 32768.0) * 16.0 * 9.8
            accel_data = [ax, ay, az]
            
        elif packet_type == 0x52:  # 角速度
            gx_raw = int.from_bytes(data_bytes[0:2], 'little', signed=True)
            gy_raw = int.from_bytes(data_bytes[2:4], 'little', signed=True)
            gz_raw = int.from_bytes(data_bytes[4:6], 'little', signed=True)
            
            # WIT协议: 角速度量程±2000°/s，转换为rad/s
            gx = (gx_raw / 32768.0) * 2000.0 * (np.pi / 180.0)
            gy = (gy_raw / 32768.0) * 2000.0 * (np.pi / 180.0)
            gz = (gz_raw / 32768.0) * 2000.0 * (np.pi / 180.0)
            gyro_data = [gx, gy, gz]
        
        # 当收集到加速度和陀螺仪数据后返回
        if accel_data is not None and gyro_data is not None:
            return accel_data, gyro_data


def calibrate_imu_static(port='/dev/ttyUSB0', baudrate=9600, duration=10.0):
    """
    静态IMU标定
    
    Args:
        port: 串口路径
        baudrate: 波特率
        duration: 采集时长（秒）
    """
    print("="*60)
    print("IMU原始数据静态标定")
    print("="*60)
    print("\n重要提示:")
    print("  1. 将IMU平放在水平稳定的桌面上")
    print("  2. 确保IMU完全静止，不要触碰")
    print("  3. 远离震动源")
    print(f"  4. 采集将持续 {duration} 秒")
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
    print(f"\n开始采集原始数据 ({duration}秒)...")
    accel_samples = []
    gyro_samples = []
    
    start_time = time.time()
    last_print = 0
    
    while time.time() - start_time < duration:
        try:
            accel, gyro = parse_wit_packet(ser)
            accel_samples.append(accel)
            gyro_samples.append(gyro)
            
            # 显示进度
            elapsed = time.time() - start_time
            if int(elapsed) > last_print:
                last_print = int(elapsed)
                print(f"  进度: {elapsed:.1f}/{duration}s ({len(accel_samples)} 样本)")
                print(f"    当前加速度: ({accel[0]:6.2f}, {accel[1]:6.2f}, {accel[2]:6.2f}) m/s²")
                print(f"    当前陀螺仪: ({gyro[0]:7.4f}, {gyro[1]:7.4f}, {gyro[2]:7.4f}) rad/s")
        
        except Exception as e:
            print(f"  读取错误: {e}")
            continue
    
    ser.close()
    
    if len(accel_samples) < 100:
        print("✗ 样本数量不足")
        return None
    
    # 计算统计
    accel_samples = np.array(accel_samples)
    gyro_samples = np.array(gyro_samples)
    
    accel_mean = np.mean(accel_samples, axis=0)
    gyro_mean = np.mean(gyro_samples, axis=0)
    
    accel_std = np.std(accel_samples, axis=0)
    gyro_std = np.std(gyro_samples, axis=0)
    
    # 计算重力大小和安装角度
    gravity = np.linalg.norm(accel_mean)
    
    # 计算pitch角（IMU向下倾斜时，Y轴会有负的加速度分量）
    # pitch = atan2(-ay, sqrt(ax^2 + az^2))，但对于向下倾斜的情况
    # 更准确的是: pitch = atan2(-ay, az)，假设roll=0
    pitch_rad = np.arctan2(-accel_mean[1], accel_mean[2])
    pitch_deg = np.degrees(pitch_rad)
    
    # 计算roll角
    roll_rad = np.arctan2(accel_mean[0], np.sqrt(accel_mean[1]**2 + accel_mean[2]**2))
    roll_deg = np.degrees(roll_rad)
    
    # 打印结果
    print("\n" + "="*60)
    print("✓ 标定完成!")
    print("="*60)
    print(f"\n采集样本数: {len(accel_samples)}")
    print(f"重力大小: {gravity:.3f} m/s² (理论值: 9.81)")
    
    print("\n【加速度计零偏】(静态时的平均读数)")
    print(f"  X: {accel_mean[0]:7.4f} m/s² (std: {accel_std[0]:.4f})")
    print(f"  Y: {accel_mean[1]:7.4f} m/s² (std: {accel_std[1]:.4f})")
    print(f"  Z: {accel_mean[2]:7.4f} m/s² (std: {accel_std[2]:.4f})")
    
    print("\n【陀螺仪零偏】(静态时的平均读数)")
    print(f"  X: {gyro_mean[0]:8.5f} rad/s (std: {gyro_std[0]:.5f})")
    print(f"  Y: {gyro_mean[1]:8.5f} rad/s (std: {gyro_std[1]:.5f})")
    print(f"  Z: {gyro_mean[2]:8.5f} rad/s (std: {gyro_std[2]:.5f})")
    
    print("\n【估计的IMU安装角度】")
    print(f"  Pitch: {pitch_deg:.2f}° (向下倾斜为负值)")
    print(f"  Roll:  {roll_deg:.2f}°")
    
    # 保存结果
    result = {
        'timestamp': datetime.now().isoformat(),
        'samples': len(accel_samples),
        'duration': duration,
        'accel_bias': accel_mean.tolist(),
        'gyro_bias': gyro_mean.tolist(),
        'accel_std': accel_std.tolist(),
        'gyro_std': gyro_std.tolist(),
        'gravity_magnitude': float(gravity),
        'estimated_pitch': float(pitch_deg),
        'estimated_roll': float(roll_deg)
    }
    
    filename = 'imu_calibration.json'
    with open(filename, 'w') as f:
        json.dump(result, f, indent=2)
    
    print(f"\n✓ 标定数据已保存: {filename}")
    
    # 提供配置建议
    print("\n" + "="*60)
    print("请更新以下配置:")
    print("="*60)
    
    print("\n【1. 在 imu_reader.py 中添加零偏校正】")
    print(f"在 __init__ 方法中修改:")
    print(f"  self.accel_bias = np.array([{accel_mean[0]:.6f}, {accel_mean[1]:.6f}, {accel_mean[2]:.6f}])")
    print(f"  self.gyro_bias = np.array([{gyro_mean[0]:.6f}, {gyro_mean[1]:.6f}, {gyro_mean[2]:.6f}])")
    
    print("\n【2. 在 config.py 中更新安装角度】")
    print(f"  IMU_PITCH_ANGLE = {pitch_deg:.2f}")
    print(f"  IMU_ROLL_ANGLE = {roll_deg:.2f}")
    
    print("\n" + "="*60)
    print("说明:")
    print("  - 零偏会被自动减去")
    print("  - 安装角度用于旋转补偿")
    print("  - 标定后，静态时陀螺仪应接近0")
    print("  - 标定后，IMU平放时Z轴应接近±9.8 m/s²")
    print("="*60)
    
    return result


if __name__ == '__main__':
    calibrate_imu_static()
