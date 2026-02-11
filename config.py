#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置文件
"""


class Config:
    """系统配置"""
    
    # 相机配置
    LEFT_CAMERA_ID = 0  # 左相机设备ID
    RIGHT_CAMERA_ID = 1  # 右相机设备ID
    CAMERA_WIDTH = 640  # 相机分辨率宽度
    CAMERA_HEIGHT = 480  # 相机分辨率高度
    CAMERA_FPS = 30  # 帧率
    
    # 时间同步配置
    ENABLE_TIME_SYNC = True  # 启用时间同步
    SYNC_MODE = "software"  # 同步模式: "software" 或 "hardware"
    MAX_SYNC_DELAY_MS = 100  # 最大允许同步延迟（毫秒）- 720p@5fps时放宽到100ms
    
    # 双目相机配置
    BASELINE = 10.0  # 基线距离（cm）
    FOCAL_LENGTH = 400  # 焦距（像素），根据实际测试校准（20cm实测→30cm显示，系数0.667）
    
    # 手部检测配置
    DETECTION_CONFIDENCE = 0.5  # 手部检测置信度
    TRACKING_CONFIDENCE = 0.5  # 手部跟踪置信度
    MAX_NUM_HANDS = 2  # 最多检测手的数量（1080p可以检测2只手）
    
    # 音频配置
    ENABLE_AUDIO = True  # 是否启用音频录制
    AUDIO_LANGUAGE = "zh-CN"  # 语音识别语言
    AUDIO_CHUNK_DURATION = 5  # 音频块时长（秒）
    
    # 显示配置（适配15寸屏幕）
    DISPLAY_SCALE = 0.45  # 显示缩放比例（0.45倍，适合15寸1920x1080屏幕）
    DISPLAY_WIDTH = 800
    DISPLAY_HEIGHT = 600
    
    # IMU配置（用于VIO）
    IMU_PORT = '/dev/ttyUSB0'  # IMU串口设备
    IMU_BAUDRATE = 9600  # WIT IMU默认波特率
    
    # IMU坐标系定义
    # IMU坐标系：X-右，Y-前（行进方向），Z-上
    # 相机坐标系：X-右，Y-下，Z-前（光轴方向）
    IMU_Y_IS_FORWARD = True  # IMU的Y轴指向行进方向
    IMU_TO_CAMERA_ROTATION = True  # 启用IMU到相机坐标系的转换
    
    # IMU安装角度补偿（欧拉角，单位：度）
    # 用于补偿IMU相对于车体坐标系的安装偏差
    # Pitch: 俯仰角（绕X轴旋转），正值向上抬起，负值向下倾斜
    # Roll: 横滚角（绕Y轴旋转），正值向右倾斜，负值向左倾斜
    # Yaw: 偏航角（绕Z轴旋转），正值逆时针，负值顺时针
    IMU_PITCH_ANGLE = 0.0    # 临时禁用角度补偿测试
    IMU_ROLL_ANGLE = 0.0     # 临时禁用
    IMU_YAW_ANGLE = 0.0      # 无偏航偏差
