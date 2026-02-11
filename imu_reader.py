#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
IMU数据读取模块
支持多种IMU传感器（如MPU6050, BMI088等）通过串口、I2C或ROS话题读取
"""

import serial
import threading
import time
import queue
import numpy as np
import math
from dataclasses import dataclass
from typing import Optional, Tuple

@dataclass
class IMUData:
    """IMU数据结构"""
    timestamp: float
    accel_x: float  # m/s^2
    accel_y: float
    accel_z: float
    gyro_x: float   # rad/s
    gyro_y: float
    gyro_z: float
    temperature: Optional[float] = None  # °C

class IMUReader:
    """IMU数据读取器"""
    
    def __init__(self, 
                 port: str = '/dev/ttyUSB0',
                 baudrate: int = 115200,
                 mode: str = 'serial',
                 pitch_angle: float = 0.0,
                 roll_angle: float = 0.0,
                 yaw_angle: float = 0.0):
        """
        初始化IMU读取器
        
        Args:
            port: 串口设备路径（serial模式）或I2C设备地址（i2c模式）
            baudrate: 串口波特率
            mode: 数据源模式 'serial', 'i2c', 'ros'
            pitch_angle: IMU安装俯仰角补偿（度）
            roll_angle: IMU安装横滚角补偿（度）
            yaw_angle: IMU安装偏航角补偿（度）
        """
        self.port = port
        self.baudrate = baudrate
        self.mode = mode
        
        self.serial_conn = None
        self.running = False
        self.read_thread = None
        self.data_queue = queue.Queue(maxsize=100)
        
        # IMU校准参数（2026-01-17按安装姿态标定）
        self.accel_bias = np.array([1.194415, -8.360386, 4.964799])
        self.gyro_bias = np.array([0.003968, -0.008629, -0.004527])
        self.accel_scale = np.array([1.0, 1.0, 1.0])
        self.gyro_scale = np.array([1.0, 1.0, 1.0])
        
        # 计算旋转补偿矩阵
        self.rotation_matrix = self._compute_rotation_matrix(
            pitch_angle, roll_angle, yaw_angle
        )
        
        print(f"IMU读取器初始化: mode={mode}, port={port}")
        if pitch_angle != 0 or roll_angle != 0 or yaw_angle != 0:
            print(f"  安装角度补偿: Pitch={pitch_angle:.1f}°, Roll={roll_angle:.1f}°, Yaw={yaw_angle:.1f}°")
    
    def _compute_rotation_matrix(self, pitch_deg: float, roll_deg: float, yaw_deg: float) -> np.ndarray:
        """
        计算IMU安装角度的旋转补偿矩阵
        
        使用欧拉角（ZYX顺序）构建旋转矩阵，将IMU坐标系的测量值转换到车体坐标系
        
        Args:
            pitch_deg: 俯仰角（度），正值表示向上抬起，负值表示向下倾斜
            roll_deg: 横滚角（度），正值表示向右倾斜
            yaw_deg: 偏航角（度），正值表示逆时针旋转
            
        Returns:
            3x3旋转矩阵
        """
        # 转换为弧度
        pitch = math.radians(pitch_deg)
        roll = math.radians(roll_deg)
        yaw = math.radians(yaw_deg)
        
        # Pitch旋转矩阵（绕X轴）
        Rx = np.array([
            [1, 0, 0],
            [0, math.cos(pitch), -math.sin(pitch)],
            [0, math.sin(pitch), math.cos(pitch)]
        ])
        
        # Roll旋转矩阵（绕Y轴）
        Ry = np.array([
            [math.cos(roll), 0, math.sin(roll)],
            [0, 1, 0],
            [-math.sin(roll), 0, math.cos(roll)]
        ])
        
        # Yaw旋转矩阵（绕Z轴）
        Rz = np.array([
            [math.cos(yaw), -math.sin(yaw), 0],
            [math.sin(yaw), math.cos(yaw), 0],
            [0, 0, 1]
        ])
        
        # 组合旋转：R = Rz * Ry * Rx（ZYX欧拉角顺序）
        R = Rz @ Ry @ Rx
        return R
    
    def _apply_rotation_compensation(self, vec: np.ndarray) -> np.ndarray:
        """
        对3D向量应用旋转补偿
        
        Args:
            vec: 3D向量 [x, y, z]
            
        Returns:
            旋转补偿后的3D向量
        """
        return self.rotation_matrix @ vec
    
    def start(self):
        """开始读取IMU数据"""
        if self.running:
            print("警告: IMU读取器已在运行")
            return
        
        try:
            if self.mode == 'serial':
                self._start_serial()
            elif self.mode == 'i2c':
                self._start_i2c()
            elif self.mode == 'ros':
                self._start_ros()
            else:
                raise ValueError(f"不支持的模式: {self.mode}")
            
            self.running = True
            self.read_thread = threading.Thread(target=self._read_loop, daemon=True)
            self.read_thread.start()
            print("IMU数据读取已启动")
            
        except Exception as e:
            print(f"启动IMU读取器失败: {e}")
            self.running = False
    
    def _start_serial(self):
        """初始化串口连接"""
        try:
            self.serial_conn = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=1.0
            )
            print(f"串口连接成功: {self.port} @ {self.baudrate}")
        except Exception as e:
            raise RuntimeError(f"无法打开串口 {self.port}: {e}")
    
    def _start_i2c(self):
        """初始化I2C连接"""
        # TODO: 实现I2C连接（需要根据具体IMU芯片实现）
        print("I2C模式 - 需要根据具体IMU芯片实现")
        raise NotImplementedError("I2C模式尚未实现")
    
    def _start_ros(self):
        """初始化ROS话题订阅"""
        # TODO: 实现ROS话题订阅（当IMU数据已由其他节点发布时）
        print("ROS模式 - 需要rclpy和IMU话题")
        raise NotImplementedError("ROS模式尚未实现")
    
    def _read_loop(self):
        """数据读取循环"""
        while self.running:
            try:
                if self.mode == 'serial':
                    data = self._read_serial()
                elif self.mode == 'i2c':
                    data = self._read_i2c()
                elif self.mode == 'ros':
                    data = self._read_ros()
                else:
                    break
                
                if data is not None:
                    # 应用校准参数
                    data = self._calibrate(data)
                    
                    # 放入队列
                    try:
                        self.data_queue.put(data, block=False)
                    except queue.Full:
                        # 队列满时丢弃最旧数据
                        try:
                            self.data_queue.get_nowait()
                            self.data_queue.put(data, block=False)
                        except:
                            pass
                
                time.sleep(0.001)  # 1ms延迟，避免CPU占用过高
                
            except Exception as e:
                print(f"读取IMU数据错误: {e}")
                time.sleep(0.1)
    
    def _read_serial(self) -> Optional[IMUData]:
        """从串口读取数据 - 支持WIT协议（0x55开头）"""
        if self.serial_conn is None or not self.serial_conn.is_open:
            return None
        
        try:
            # WIT协议解析
            # 数据包格式: 0x55 + type + data[8] + checksum
            # Type: 0x51=加速度, 0x52=角速度, 0x53=角度, 0x54=磁力计
            
            # 查找包头 0x55
            while True:
                byte = self.serial_conn.read(1)
                if not byte:
                    return None
                if byte[0] == 0x55:
                    break
            
            # 读取包类型
            type_byte = self.serial_conn.read(1)
            if not type_byte:
                return None
            
            packet_type = type_byte[0]
            
            # 读取数据和校验和 (8字节数据 + 1字节校验)
            data_bytes = self.serial_conn.read(9)
            if len(data_bytes) != 9:
                return None
            
            # 验证校验和
            checksum = (0x55 + packet_type + sum(data_bytes[:8])) & 0xFF
            if checksum != data_bytes[8]:
                # print(f"校验和错误: 计算={checksum}, 接收={data_bytes[8]}")
                return None
            
            # 解析数据（小端序，16位有符号整数）
            def parse_int16(data, offset):
                """解析16位有符号整数"""
                return int.from_bytes(data[offset:offset+2], byteorder='little', signed=True)
            
            timestamp = time.time()
            
            # 根据包类型解析
            if packet_type == 0x51:  # 加速度数据包
                # 加速度: ±16g, 量程转换: raw/32768*16*9.8
                ax = parse_int16(data_bytes, 0) / 32768.0 * 16.0 * 9.8
                ay = parse_int16(data_bytes, 2) / 32768.0 * 16.0 * 9.8
                az = parse_int16(data_bytes, 4) / 32768.0 * 16.0 * 9.8
                
                # 暂存加速度数据（等待角速度包）
                if not hasattr(self, '_temp_accel'):
                    self._temp_accel = (timestamp, ax, ay, az)
                return None
                
            elif packet_type == 0x52:  # 角速度数据包
                # 角速度: ±2000°/s, 转换为rad/s: raw/32768*2000*π/180
                import math
                gx = parse_int16(data_bytes, 0) / 32768.0 * 2000.0 * math.pi / 180.0
                gy = parse_int16(data_bytes, 2) / 32768.0 * 2000.0 * math.pi / 180.0
                gz = parse_int16(data_bytes, 4) / 32768.0 * 2000.0 * math.pi / 180.0
                
                # 组合加速度和角速度数据
                if hasattr(self, '_temp_accel'):
                    accel_time, ax, ay, az = self._temp_accel
                    delattr(self, '_temp_accel')
                    
                    return IMUData(
                        timestamp=timestamp,
                        accel_x=ax,
                        accel_y=ay,
                        accel_z=az,
                        gyro_x=gx,
                        gyro_y=gy,
                        gyro_z=gz,
                        temperature=None
                    )
                return None
                
            elif packet_type == 0x53:  # 角度数据包（暂不使用）
                return None
                
            elif packet_type == 0x54:  # 磁力计数据包（暂不使用）
                return None
            
            return None
            
        except Exception as e:
            # print(f"解析串口数据失败: {e}")
            return None
    
    def _read_i2c(self) -> Optional[IMUData]:
        """从I2C读取数据"""
        # TODO: 实现I2C读取
        return None
    
    def _read_ros(self) -> Optional[IMUData]:
        """从ROS话题读取数据"""
        # TODO: 实现ROS订阅
        return None
    
    def _calibrate(self, data: IMUData) -> IMUData:
        """应用IMU校准参数和旋转补偿"""
        # 加速度校准
        accel = np.array([data.accel_x, data.accel_y, data.accel_z])
        accel = (accel - self.accel_bias) * self.accel_scale
        
        # 陀螺仪校准
        gyro = np.array([data.gyro_x, data.gyro_y, data.gyro_z])
        gyro = (gyro - self.gyro_bias) * self.gyro_scale
        
        # 应用旋转补偿（将IMU坐标系转换到车体坐标系）
        accel_compensated = self._apply_rotation_compensation(accel)
        gyro_compensated = self._apply_rotation_compensation(gyro)
        
        return IMUData(
            timestamp=data.timestamp,
            accel_x=accel_compensated[0],
            accel_y=accel_compensated[1],
            accel_z=accel_compensated[2],
            gyro_x=gyro_compensated[0],
            gyro_y=gyro_compensated[1],
            gyro_z=gyro_compensated[2],
            temperature=data.temperature
        )
    
    def read(self, timeout: float = 0.1) -> Optional[IMUData]:
        """
        读取最新的IMU数据
        
        Args:
            timeout: 超时时间（秒）
            
        Returns:
            IMUData对象，如果超时返回None
        """
        try:
            return self.data_queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def get_data(self, timeout: float = 0.001) -> Optional[IMUData]:
        """
        获取IMU数据（非阻塞，用于快速批量获取）
        
        Args:
            timeout: 超时时间（秒），默认1ms
            
        Returns:
            IMUData对象，如果无数据返回None
        """
        try:
            return self.data_queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def get_latest(self) -> Optional[IMUData]:
        """获取最新的IMU数据（清空队列）"""
        latest = None
        while not self.data_queue.empty():
            try:
                latest = self.data_queue.get_nowait()
            except queue.Empty:
                break
        return latest
    
    def calibrate_static(self, duration: float = 5.0):
        """
        静态校准（IMU静止时）
        计算加速度计和陀螺仪的零偏
        
        Args:
            duration: 校准持续时间（秒）
        """
        print(f"开始IMU静态校准，请保持传感器静止 {duration} 秒...")
        
        accel_samples = []
        gyro_samples = []
        
        start_time = time.time()
        while time.time() - start_time < duration:
            data = self.read(timeout=0.1)
            if data is not None:
                accel_samples.append([data.accel_x, data.accel_y, data.accel_z])
                gyro_samples.append([data.gyro_x, data.gyro_y, data.gyro_z])
        
        if len(accel_samples) < 10:
            print("警告: 校准数据不足")
            return
        
        accel_samples = np.array(accel_samples)
        gyro_samples = np.array(gyro_samples)
        
        # 陀螺仪零偏（静止时应为0）
        self.gyro_bias = np.mean(gyro_samples, axis=0)
        
        # 加速度计零偏（静止时应为重力加速度9.81 m/s^2）
        accel_mean = np.mean(accel_samples, axis=0)
        accel_norm = np.linalg.norm(accel_mean)
        
        # 假设Z轴向上，调整bias使得||accel|| = 9.81
        self.accel_bias = accel_mean - np.array([0, 0, 9.81])
        
        print(f"校准完成:")
        print(f"  加速度零偏: {self.accel_bias}")
        print(f"  陀螺仪零偏: {self.gyro_bias}")
        print(f"  加速度模值: {accel_norm:.2f} m/s^2")
    
    def stop(self):
        """停止读取"""
        self.running = False
        if self.read_thread is not None:
            self.read_thread.join(timeout=2.0)
        
        if self.serial_conn is not None and self.serial_conn.is_open:
            self.serial_conn.close()
        
        print("IMU读取器已停止")
    
    def __del__(self):
        """析构函数"""
        self.stop()


# 测试代码
if __name__ == "__main__":
    # 使用示例
    print("IMU读取器测试")
    print("=" * 50)
    
    # 创建IMU读取器（需要根据实际硬件修改端口）
    imu = IMUReader(port='/dev/ttyUSB0', baudrate=115200, mode='serial')
    
    try:
        # 启动读取
        imu.start()
        time.sleep(1)
        
        # 静态校准（可选）
        # imu.calibrate_static(duration=3.0)
        
        # 读取数据
        print("\n开始读取IMU数据（按Ctrl+C停止）...")
        while True:
            data = imu.read(timeout=1.0)
            if data is not None:
                print(f"时间: {data.timestamp:.3f}")
                print(f"  加速度: [{data.accel_x:7.3f}, {data.accel_y:7.3f}, {data.accel_z:7.3f}] m/s^2")
                print(f"  角速度: [{data.gyro_x:7.3f}, {data.gyro_y:7.3f}, {data.gyro_z:7.3f}] rad/s")
                if data.temperature is not None:
                    print(f"  温度: {data.temperature:.1f} °C")
                print()
            else:
                print("等待IMU数据...")
    
    except KeyboardInterrupt:
        print("\n停止测试")
    
    finally:
        imu.stop()
