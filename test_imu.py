#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IMU连接测试程序
快速验证IMU是否正常工作
"""

import time
import sys
from imu_reader import IMUReader


def test_imu_connection(port='/dev/ttyUSB0', baudrate=9600):
    """测试IMU连接"""
    print("=" * 60)
    print("IMU连接测试")
    print("=" * 60)
    print(f"串口: {port}")
    print(f"波特率: {baudrate}")
    print()
    
    # 创建IMU读取器
    try:
        imu = IMUReader(port=port, baudrate=baudrate, mode='serial')
        imu.start()
    except Exception as e:
        print(f"✗ 无法打开IMU: {e}")
        return False
    
    # 等待IMU稳定
    print("等待IMU数据...")
    time.sleep(2)
    
    # 读取测试数据
    print("\n正在读取IMU数据 (10秒)...")
    print("按 Ctrl+C 提前停止\n")
    
    sample_count = 0
    start_time = time.time()
    last_timestamp = 0
    
    try:
        while time.time() - start_time < 10:
            data = imu.read(timeout=1.0)
            
            if data is not None:
                sample_count += 1
                
                # 计算采样间隔
                if last_timestamp > 0:
                    dt = data.timestamp - last_timestamp
                    freq = 1.0 / dt if dt > 0 else 0
                else:
                    freq = 0
                
                last_timestamp = data.timestamp
                
                # 每秒打印一次
                if sample_count % max(1, int(freq)) == 0 or sample_count == 1:
                    print(f"样本 #{sample_count} | {freq:.1f} Hz")
                    print(f"  加速度: [{data.accel_x:7.3f}, {data.accel_y:7.3f}, {data.accel_z:7.3f}] m/s²")
                    print(f"  角速度: [{data.gyro_x:7.4f}, {data.gyro_y:7.4f}, {data.gyro_z:7.4f}] rad/s")
                    if data.temperature is not None:
                        print(f"  温度: {data.temperature:.1f} °C")
                    print()
            else:
                print("✗ 未收到数据")
        
        # 统计信息
        elapsed = time.time() - start_time
        avg_freq = sample_count / elapsed if elapsed > 0 else 0
        
        print("=" * 60)
        print("测试完成")
        print("=" * 60)
        print(f"采样数: {sample_count}")
        print(f"测试时长: {elapsed:.1f} 秒")
        print(f"平均频率: {avg_freq:.1f} Hz")
        
        if sample_count > 0:
            print("\n✓ IMU工作正常")
            return True
        else:
            print("\n✗ 未收到IMU数据")
            return False
            
    except KeyboardInterrupt:
        print("\n\n用户中断")
        return True
    
    finally:
        imu.stop()


def main():
    """主函数"""
    # 配置
    port = '/dev/ttyUSB0'
    baudrate = 9600  # WIT IMU默认波特率
    
    # 命令行参数
    if len(sys.argv) > 1:
        port = sys.argv[1]
    if len(sys.argv) > 2:
        baudrate = int(sys.argv[2])
    
    # 运行测试
    success = test_imu_connection(port, baudrate)
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
