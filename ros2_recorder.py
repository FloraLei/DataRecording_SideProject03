#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ROS 2节点 - 录制双目相机、音频和IMU数据到rosbag
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image, CompressedImage, Imu
from std_msgs.msg import String
from cv_bridge import CvBridge
import cv2
import numpy as np
import threading
import queue
from stereo_camera import StereoCamera
from hand_detector import HandDetector
from audio_recorder import AudioRecorder
from imu_reader import IMUReader
from config import Config


class DataRecordingNode(Node):
    """ROS 2数据采集节点"""
    
    def __init__(self):
        super().__init__('data_recording_node')
        
        # 声明参数
        self.declare_parameter('use_compressed', True)  # 是否使用压缩图像
        self.declare_parameter('image_quality', 90)      # 图像压缩质量
        self.declare_parameter('enable_imu', False)      # 是否启用IMU
        self.declare_parameter('imu_port', '/dev/ttyUSB0')  # IMU串口
        self.declare_parameter('imu_baudrate', 115200)   # IMU波特率
        
        # 获取参数
        use_compressed = self.get_parameter('use_compressed').value
        self.image_quality = self.get_parameter('image_quality').value
        enable_imu = self.get_parameter('enable_imu').value
        imu_port = self.get_parameter('imu_port').value
        imu_baudrate = self.get_parameter('imu_baudrate').value
        
        # 加载配置
        self.config = Config()
        
        # 初始化各个模块
        self.stereo_camera = StereoCamera(
            left_cam_id=self.config.LEFT_CAMERA_ID,
            right_cam_id=self.config.RIGHT_CAMERA_ID,
            baseline=self.config.BASELINE,
            enable_sync=self.config.ENABLE_TIME_SYNC if hasattr(self.config, 'ENABLE_TIME_SYNC') else True,
            sync_mode=self.config.SYNC_MODE if hasattr(self.config, 'SYNC_MODE') else "software"
        )
        
        self.hand_detector = HandDetector()
        self.audio_recorder = AudioRecorder() if self.config.ENABLE_AUDIO else None
        
        # 初始化IMU（如果启用）
        self.imu_reader = None
        if enable_imu:
            try:
                self.imu_reader = IMUReader(port=imu_port, baudrate=imu_baudrate, mode='serial')
                self.imu_reader.start()
                self.get_logger().info(f'IMU已启动: {imu_port} @ {imu_baudrate}')
            except Exception as e:
                self.get_logger().warn(f'IMU启动失败: {e}')
        
        # CV Bridge用于图像转换
        self.bridge = CvBridge()
        IMU数据发布者
        if enable_imu:
            self.imu_pub = self.create_publisher(Imu, '/imu/data', 10)
        else:
            self.imu_pub = None
        
        # 
        # 创建发布者
        if use_compressed:
            self.left_image_pub = self.create_publisher(
                CompressedImage, '/camera/left/image_raw/compressed', 10)
            self.right_image_pub = self.create_publisher(
                CompressedImage, '/camera/right/image_raw/compressed', 10)
        else:
            self.left_image_pub = self.create_publisher(
                Image, '/camera/left/image_raw', 10)
            self.right_image_pub = self.create_publisher(
                Image, '/camera/right/image_raw', 10)
        
        # 语音识别结果发布者
        self.speech_pub = self.create_publisher(String, '/speech/text', 10)
        
        # 音频文本队列
        self.audio_text_queue = queue.Queue()
        
        # 打开相机
        if not self.stereo_camera.open():
            self.get_logger().error('无法打开双目相机')
            return
        
        # 启动录音线程
        if self.audio_recorder:
            audio_thread = threading.Thread(
                target=self.audio_recorder.start_recording,
                args=(self.audio_text_queue,))
            audio_thread.daemon = True
            audio_thread.start()
        
        # 创建定时器
        if enable_imu:
            self.get_logger().info('IMU话题: /imu/data')
        self.timer = self.create_timer(1.0 / self.config.CAMERA_FPS, self.timer_callback)
        
        self.get_logger().info('数据采集节点已启动')
        self.get_logger().info(f'左相机话题: /camera/left/image_raw{"_compressed" if use_compressed else ""}')
        self.get_logger().info(f'右相机话题: /camera/right/image_raw{"_compressed" if use_compressed else ""}')
        self.get_logger().info('语音识别话题: /speech/text')
        
    def timer_callback(self):
        """定时器回调，读取并发布图像"""
        # 获取双目图像
        left_frame, right_frame = self.stereo_camera.read()
        
        if left_frame is None or right_frame is None:
            return
        
        # 发布图像
        timestamp = self.get_clock().now().to_msg()
        
        use_compressed = self.get_parameter('use_compressed').value
        
        if use_compressed:
            # 发布压缩图像
            self.publish_compressed_image(left_frame, self.left_image_pub, timestamp, 'left_camera')
            self.publish_compressed_image(right_frame, self.right_image_pub, timestamp, 'right_camera')
        else:
            # 发布未压缩图像
            self.publish_image(left_frame, self.left_image_pub, timestamp, 'left_camera')
            self.publish_image(right_frame, self.right_image_pub, timestamp, 'right_camera')
        
        # 发布IMU数据
        if self.imu_reader is not None and self.imu_pub is not None:
            imu_data = self.imu_reader.get_latest()
            if imu_data is not None:
                self.publish_imu(imu_data, timestamp)
        
        # 处理语音识别结果
        while not self.audio_text_queue.empty():
            try:
                text = self.audio_text_queue.get_nowait()
                msg = String()
                msg.data = text
                self.speech_pub.publish(msg)
                self.get_logger().info(f'语音识别: {text}')
            except queue.Empty:
                break
    
    def publish_image(self, cv_image, publisher, timestamp, frame_id):
        """发布ROS图像消息"""
        try:
            ros_image = self.bridge.cv2_to_imgmsg(cv_image, encoding='bgr8')
            ros_image.header.stamp = timestamp
            ros_image.header.frame_id = frame_id
            publisher.publish(ros_image)
        except Exception as e:
            self.get_logger().error(f'发布图像失败: {e}')
    
    def publish_compressed_image(self, cv_image, publisher, timestamp, frame_id):
        """发布压缩ROS图像消息"""
        try:
            msg = CompressedImage()
            msg.header.stamp = timestamp
            msg.header.frame_id = frame_id
            msg.format = "jpeg"
            
            # 压缩图像
            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), self.image_quality]
            _, buffer = cv2.imencode('.jpg', cv_image, encode_param)
            msg.data = buffer.tobytes()
            
            publisher.publish(msg)
        except Exception as e:
            self.get_logger().error(f'发布压缩图像失败: {e}')
    
    def publish_imu(self, imu_data, timestamp):
        """发布IMU数据消息"""
        try:
            msg = Imu()
            msg.header.stamp = timestamp
            msg.header.frame_id = 'imu_link'
            
            # 线性加速度
            msg.linear_acceleration.x = imu_data.accel_x
            msg.linear_acceleration.y = imu_data.accel_y
            msg.linear_acceleration.z = imu_data.accel_z
            
            # 角速度
            msg.angular_velocity.x = imu_data.gyro_x
            msg.angular_velocity.y = imu_data.gyro_y
            msg.angular_velocity.z = imu_data.gyro_z
            
            # 方向（四元数）- 如果没有磁力计，设为0表示未知
            msg.orientation.x = 0.0
            msg.orientation.y = 0.0
            msg.orientation.z = 0.0
            msg.orientation.w = 1.0  # 单位四元数
            
            # 协方差矩阵（-1表示未知）
            msg.orientation_covariance = [-1.0] * 9
            msg.angular_velocity_covariance = [-1.0] * 9
            msg.linear_acceleration_covariance = [-1.0] * 9
            
            self.imu_pub.publish(msg)
        except Exception as e:
            self.get_logger().error(f'发布IMU数据失败: {e}')
    
    def cleanup(self):
        """清理资源"""
        if self.audio_recorder:
            self.audio_recorder.stop()
        if self.imu_reader:
            self.imu_reader.stop()
        self.stereo_camera.release()
        self.get_logger().info('资源已释放')


def main(args=None):
    """主函数"""
    rclpy.init(args=args)
    
    try:
        node = DataRecordingNode()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if 'node' in locals():
            node.cleanup()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
