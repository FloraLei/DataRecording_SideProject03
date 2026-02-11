#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
双目相机模块
"""

import cv2
import numpy as np
import threading
import time


class StereoCamera:
    """双目相机类"""
    
    def __init__(self, left_cam_id=0, right_cam_id=2, baseline=10.0, enable_sync=True, sync_mode="software"):
        """
        初始化双目相机
        
        Args:
            left_cam_id: 左相机设备ID
            right_cam_id: 右相机设备ID
            baseline: 基线距离（cm）
            enable_sync: 是否启用时间同步
            sync_mode: 同步模式 ("software" 或 "hardware")
        """
        self.left_cam_id = left_cam_id
        self.right_cam_id = right_cam_id
        self.baseline = baseline  # cm
        self.enable_sync = enable_sync
        self.sync_mode = sync_mode
        
        self.left_cap = None
        self.right_cap = None
        
        # 时间同步相关
        self.left_frame_buffer = None
        self.right_frame_buffer = None
        self.left_timestamp = 0
        self.right_timestamp = 0
        self.sync_lock = threading.Lock()
        self.capture_threads_running = False
        
        # 相机参数（需要通过标定获得）
        self.focal_length = 800  # 像素
        self.left_camera_matrix = None
        self.right_camera_matrix = None
        self.left_dist_coeffs = None
        self.right_dist_coeffs = None
        self.R = None  # 旋转矩阵
        self.T = None  # 平移向量
        
    def open(self):
        """打开双目相机"""
        print(f"正在打开左相机 (ID: {self.left_cam_id})...")
        self.left_cap = cv2.VideoCapture(self.left_cam_id)
        
        if not self.left_cap.isOpened():
            print(f"错误：无法打开左相机 (ID: {self.left_cam_id})")
            return False
        
        print(f"正在打开右相机 (ID: {self.right_cam_id})...")
        self.right_cap = cv2.VideoCapture(self.right_cam_id)
        
        if not self.right_cap.isOpened():
            print(f"错误：无法打开右相机 (ID: {self.right_cam_id})")
            self.left_cap.release()
            return False
        
        # 设置相机参数
        # 从配置文件获取参数，如果不存在则使用默认值
        try:
            from config import Config
            width = Config.CAMERA_WIDTH
            height = Config.CAMERA_HEIGHT
            fps = Config.CAMERA_FPS
        except:
            width, height, fps = 2592, 1944, 15  # 5M分辨率默认值
        
        for cap in [self.left_cap, self.right_cap]:
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
            cap.set(cv2.CAP_PROP_FPS, fps)
            # 设置缓冲区大小为1，减少延迟
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        # 读取实际的分辨率和fps（相机可能不支持请求的配置）
        actual_width = int(self.left_cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_height = int(self.left_cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        actual_fps = int(self.left_cap.get(cv2.CAP_PROP_FPS))
        
        print(f"双目相机打开成功 ({actual_width}x{actual_height}@{actual_fps}fps)")
        if actual_width != width or actual_height != height:
            print(f"  注: 实际分辨率与配置不同 (配置: {width}x{height})")
        
        # 如果启用软件同步，启动捕获线程
        if self.enable_sync and self.sync_mode == "software":
            self._start_sync_capture()
        
        return True
    
    def _start_sync_capture(self):
        """启动同步捕获线程"""
        self.capture_threads_running = True
        
        def capture_left():
            while self.capture_threads_running:
                if self.left_cap is not None:
                    ret, frame = self.left_cap.read()
                    if ret:
                        with self.sync_lock:
                            self.left_frame_buffer = frame.copy()
                            self.left_timestamp = time.time()
        
        def capture_right():
            while self.capture_threads_running:
                if self.right_cap is not None:
                    ret, frame = self.right_cap.read()
                    if ret:
                        with self.sync_lock:
                            self.right_frame_buffer = frame.copy()
                            self.right_timestamp = time.time()
        
        left_thread = threading.Thread(target=capture_left, daemon=True)
        right_thread = threading.Thread(target=capture_right, daemon=True)
        
        left_thread.start()
        right_thread.start()
        
        # 等待缓冲区被初始化
        import time as time_module
        max_wait = 5  # 最多等待5秒
        waited = 0
        while (self.left_frame_buffer is None or self.right_frame_buffer is None) and waited < max_wait:
            time_module.sleep(0.1)
            waited += 0.1
        
        if self.left_frame_buffer is None or self.right_frame_buffer is None:
            print("警告: 同步缓冲初始化超时")
        
        print("时间同步捕获线程已启动")
    
    def read(self):
        """
        读取双目图像
        
        Returns:
            left_frame, right_frame: 左右图像
            如果启用同步，会等待两个相机的时间戳接近
        """
        if self.left_cap is None or self.right_cap is None:
            return None, None
        
        if self.enable_sync and self.sync_mode == "software":
            # 软件同步模式：从缓冲区读取并检查时间戳
            max_attempts = 100
            for _ in range(max_attempts):
                with self.sync_lock:
                    if self.left_frame_buffer is not None and self.right_frame_buffer is not None:
                        # 检查时间戳差异
                        time_diff = abs(self.left_timestamp - self.right_timestamp) * 1000  # 转换为毫秒
                        
                        # 获取最大允许延迟
                        try:
                            from config import Config
                            max_delay = Config.MAX_SYNC_DELAY_MS
                        except:
                            max_delay = 5  # 默认5ms
                        
                        if time_diff <= max_delay:
                            # 时间戳足够接近，返回帧
                            return self.left_frame_buffer.copy(), self.right_frame_buffer.copy()
                
                # 短暂等待
                time.sleep(0.001)
            
            # 超时，返回最新的帧（即使不完全同步）
            with self.sync_lock:
                if self.left_frame_buffer is not None and self.right_frame_buffer is not None:
                    time_diff = abs(self.left_timestamp - self.right_timestamp) * 1000
                    print(f"警告: 相机同步超时，时间差: {time_diff:.2f}ms")
                    return self.left_frame_buffer.copy(), self.right_frame_buffer.copy()
            
            return None, None
        else:
            # 硬件同步或不启用同步：直接读取
            # 使用最快的方式读取两个相机
            ret_left, left_frame = self.left_cap.read()
            ret_right, right_frame = self.right_cap.read()
            
            if not ret_left or not ret_right:
                return None, None
            
            return left_frame, right_frame
    
    def calculate_distance(self, left_landmarks, right_landmarks):
        """
        计算手部到相机的距离
        
        使用双目视差原理计算距离
        distance = (baseline * focal_length) / disparity
        
        Args:
            left_landmarks: 左相机检测到的手部关键点
            right_landmarks: 右相机检测到的手部关键点
            
        Returns:
            distance: 距离（cm），如果无法计算则返回None
        """
        if left_landmarks is None or right_landmarks is None:
            return None
        
        if len(left_landmarks) == 0 or len(right_landmarks) == 0:
            return None
        
        # 使用手腕点（landmark 0）计算视差
        left_wrist = left_landmarks[0]
        right_wrist = right_landmarks[0]
        
        # 计算视差（水平方向的像素差）
        disparity = abs(left_wrist['x'] - right_wrist['x'])
        
        # 避免除以零
        if disparity < 1:
            return None
        
        # 计算距离: Z = (baseline * focal_length) / disparity
        distance = (self.baseline * self.focal_length) / disparity
        
        return distance
    
    def get_sync_info(self):
        """
        获取同步信息
        
        Returns:
            dict: 包含同步状态和时间差的字典
        """
        if not self.enable_sync or self.sync_mode != "software":
            return {"enabled": False}
        
        with self.sync_lock:
            if self.left_timestamp > 0 and self.right_timestamp > 0:
                time_diff_ms = abs(self.left_timestamp - self.right_timestamp) * 1000
                return {
                    "enabled": True,
                    "time_diff_ms": time_diff_ms,
                    "left_timestamp": self.left_timestamp,
                    "right_timestamp": self.right_timestamp
                }
        
        return {"enabled": True, "time_diff_ms": None}
    
    def release(self):
        """释放相机资源"""
        # 停止捕获线程
        if self.capture_threads_running:
            self.capture_threads_running = False
            time.sleep(0.1)  # 等待线程退出
        
        if self.left_cap is not None:
            self.left_cap.release()
        if self.right_cap is not None:
            self.right_cap.release()
        print("相机资源已释放")
    
    def calibrate(self):
        """
        相机标定
        
        使用棋盘格标定双目相机
        需要用户提供多组棋盘格图像
        """
        print("相机标定功能")
        print("请准备棋盘格标定板（建议使用9x6的棋盘格）")
        print("按'c'捕获标定图像，至少需要20组图像")
        print("按'q'结束捕获并开始标定")
        
        # 棋盘格配置
        pattern_size = (9, 6)  # 内部角点数量
        square_size = 2.5  # 棋盘格大小（cm）
        
        # 存储标定图像
        left_images = []
        right_images = []
        
        while True:
            left_frame, right_frame = self.read()
            
            if left_frame is None or right_frame is None:
                continue
            
            # 显示图像
            combined = np.hstack([left_frame, right_frame])
            cv2.imshow('Calibration - Press "c" to capture, "q" to finish', combined)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('c'):
                left_images.append(left_frame.copy())
                right_images.append(right_frame.copy())
                print(f"已捕获 {len(left_images)} 组图像")
            elif key == ord('q'):
                break
        
        cv2.destroyWindow('Calibration - Press "c" to capture, "q" to finish')
        
        if len(left_images) < 10:
            print(f"错误：标定图像不足（需要至少10组，当前{len(left_images)}组）")
            return False
        
        print("开始标定...")
        # 这里应该实现完整的立体标定算法
        # 为了简化，这里只打印提示信息
        print("标定功能需要完整实现OpenCV立体标定流程")
        print("建议使用OpenCV的stereoCalibrate函数")
        
        return True
    
    def release(self):
        """释放相机资源"""
        if self.left_cap is not None:
            self.left_cap.release()
        if self.right_cap is not None:
            self.right_cap.release()
        print("相机资源已释放")
