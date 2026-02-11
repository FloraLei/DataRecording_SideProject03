#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VIO测试程序 - 双目视觉惯性里程计
集成双目相机和IMU，用于实时定位和建图

功能：
1. 同步采集双目图像和IMU数据
2. 提供ORB-SLAM3接口用于VIO/VSLAM
3. 可视化轨迹和特征点
"""

import cv2
import numpy as np
import time
import threading
import queue
from datetime import datetime
from pathlib import Path

# 导入本地模块
from stereo_camera import StereoCamera
from imu_reader import IMUReader, IMUData
from config import Config


class VIOSystem:
    """视觉惯性里程计系统"""
    
    def __init__(self):
        """初始化VIO系统"""
        print("=" * 60)
        print("VIO系统初始化")
        print("=" * 60)
        
        # 初始化双目相机
        self.stereo_camera = StereoCamera(
            left_cam_id=Config.LEFT_CAMERA_ID,
            right_cam_id=Config.RIGHT_CAMERA_ID,
            baseline=Config.BASELINE,
            enable_sync=True,
            sync_mode="software"
        )
        
        # 初始化IMU
        self.imu_reader = IMUReader(
            port=getattr(Config, 'IMU_PORT', '/dev/ttyUSB0'),
            baudrate=getattr(Config, 'IMU_BAUDRATE', 9600),
            mode='serial'
        )
        
        # 数据队列和同步
        self.sync_data_queue = queue.Queue(maxsize=100)
        self.running = False
        
        # ORB-SLAM3 相关
        self.slam = None  # 将在 initialize_slam() 中初始化
        
        # 特征检测器
        self.orb = cv2.ORB_create(nfeatures=1000)
        
        # 轨迹记录
        self.trajectory = []
        self.timestamps = []
        
        # 保存数据用于后期处理
        self.save_data = False
        self.data_dir = None
        
    def initialize_slam(self, vocab_path: str, config_path: str):
        """
        初始化ORB-SLAM3系统
        
        Args:
            vocab_path: ORB词汇表文件路径 (ORBvoc.txt)
            config_path: SLAM配置文件路径 (stereo_imu.yaml)
        """
        try:
            # 尝试导入ORB-SLAM3 Python绑定
            # 注意：这需要先编译ORB-SLAM3的Python接口
            import orbslam3
            
            print(f"正在加载ORB-SLAM3...")
            print(f"  词汇表: {vocab_path}")
            print(f"  配置文件: {config_path}")
            
            self.slam = orbslam3.System(
                vocab_path, 
                config_path,
                orbslam3.Sensor.STEREO_IMU  # 双目+IMU模式
            )
            
            print("✓ ORB-SLAM3 初始化成功")
            return True
            
        except ImportError:
            print("⚠ ORB-SLAM3 Python模块未安装")
            print("  将使用简化的视觉里程计演示模式")
            print("  若要使用完整SLAM功能，请安装ORB-SLAM3")
            return False
        except Exception as e:
            print(f"✗ ORB-SLAM3 初始化失败: {e}")
            return False
    
    def start(self, enable_save=False):
        """
        启动VIO系统
        
        Args:
            enable_save: 是否保存数据用于离线处理
        """
        self.save_data = enable_save
        
        if self.save_data:
            # 创建数据保存目录
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            self.data_dir = Path(f"data/vio_data_{timestamp}")
            self.data_dir.mkdir(parents=True, exist_ok=True)
            (self.data_dir / "images_left").mkdir(exist_ok=True)
            (self.data_dir / "images_right").mkdir(exist_ok=True)
            print(f"数据将保存到: {self.data_dir}")
        
        # 打开相机
        if not self.stereo_camera.open():
            print("✗ 相机打开失败")
            return False
        
        # 启动IMU
        self.imu_reader.start()
        
        # 等待IMU预热
        print("等待IMU数据稳定 (3秒)...")
        time.sleep(3)
        
        # 启动数据同步线程
        self.running = True
        self.sync_thread = threading.Thread(target=self._sync_data_thread, daemon=True)
        self.sync_thread.start()
        
        print("✓ VIO系统启动成功")
        return True
    
    def _sync_data_thread(self):
        """数据同步线程 - 将相机图像和IMU数据时间同步"""
        imu_buffer = queue.Queue(maxsize=100)
        frame_count = 0
        
        while self.running:
            try:
                # 读取双目图像
                left_frame, right_frame = self.stereo_camera.read()
                if left_frame is None or right_frame is None:
                    time.sleep(0.001)
                    continue
                
                image_timestamp = time.time()
                
                # 收集IMU数据（相机两帧之间的所有IMU数据）
                imu_measurements = []
                try:
                    while True:
                        imu_data = self.imu_reader.get_data(timeout=0.001)
                        if imu_data is None:
                            break
                        imu_measurements.append(imu_data)
                except:
                    pass
                
                # 创建同步数据包
                sync_data = {
                    'timestamp': image_timestamp,
                    'frame_id': frame_count,
                    'left_image': left_frame,
                    'right_image': right_frame,
                    'imu_measurements': imu_measurements
                }
                
                # 放入队列
                try:
                    self.sync_data_queue.put(sync_data, block=False)
                except queue.Full:
                    # 队列满时丢弃最旧数据
                    try:
                        self.sync_data_queue.get_nowait()
                        self.sync_data_queue.put(sync_data, block=False)
                    except:
                        pass
                
                # 保存数据（如果启用）
                if self.save_data:
                    self._save_frame_data(sync_data)
                
                frame_count += 1
                
            except Exception as e:
                print(f"数据同步错误: {e}")
                time.sleep(0.01)
    
    def _save_frame_data(self, sync_data):
        """保存帧数据到磁盘"""
        try:
            frame_id = sync_data['frame_id']
            timestamp = sync_data['timestamp']
            
            # 保存图像
            cv2.imwrite(
                str(self.data_dir / "images_left" / f"{frame_id:06d}.jpg"),
                sync_data['left_image']
            )
            cv2.imwrite(
                str(self.data_dir / "images_right" / f"{frame_id:06d}.jpg"),
                sync_data['right_image']
            )
            
            # 保存IMU数据
            with open(self.data_dir / "imu_data.txt", "a") as f:
                for imu in sync_data['imu_measurements']:
                    f.write(f"{imu.timestamp:.6f} "
                           f"{imu.accel_x:.6f} {imu.accel_y:.6f} {imu.accel_z:.6f} "
                           f"{imu.gyro_x:.6f} {imu.gyro_y:.6f} {imu.gyro_z:.6f}\n")
            
            # 保存时间戳关联
            with open(self.data_dir / "timestamps.txt", "a") as f:
                f.write(f"{frame_id} {timestamp:.6f}\n")
                
        except Exception as e:
            print(f"保存数据错误: {e}")
    
    def process_frame_with_slam(self, sync_data):
        """
        使用ORB-SLAM3处理帧
        
        Args:
            sync_data: 同步数据包
            
        Returns:
            处理后的位姿矩阵 (4x4)
        """
        if self.slam is None:
            return None
        
        try:
            # 准备IMU数据
            imu_measurements = sync_data['imu_measurements']
            
            # 调用ORB-SLAM3处理
            pose = self.slam.track_stereo_imu(
                sync_data['left_image'],
                sync_data['right_image'],
                imu_measurements,
                sync_data['timestamp']
            )
            
            return pose
            
        except Exception as e:
            print(f"SLAM处理错误: {e}")
            return None
    
    def process_frame_simple(self, sync_data):
        """
        简化的视觉里程计（不依赖ORB-SLAM3）
        用于演示和测试
        
        Args:
            sync_data: 同步数据包
            
        Returns:
            特征点匹配可视化图像
        """
        left_img = sync_data['left_image']
        right_img = sync_data['right_image']
        
        # 转换为灰度图
        left_gray = cv2.cvtColor(left_img, cv2.COLOR_BGR2GRAY)
        right_gray = cv2.cvtColor(right_img, cv2.COLOR_BGR2GRAY)
        
        # 检测ORB特征点
        kp_left, des_left = self.orb.detectAndCompute(left_gray, None)
        kp_right, des_right = self.orb.detectAndCompute(right_gray, None)
        
        # 特征匹配
        if des_left is not None and des_right is not None:
            bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
            matches = bf.match(des_left, des_right)
            matches = sorted(matches, key=lambda x: x.distance)
            
            # 绘制匹配
            vis_img = cv2.drawMatches(
                left_img, kp_left,
                right_img, kp_right,
                matches[:50],  # 显示前50个最佳匹配
                None,
                flags=cv2.DrawMatchesFlags_NOT_DRAW_SINGLE_POINTS
            )
            
            # 添加信息文本
            info_text = [
                f"Frame: {sync_data['frame_id']}",
                f"Features L/R: {len(kp_left)}/{len(kp_right)}",
                f"Matches: {len(matches)}",
                f"IMU samples: {len(sync_data['imu_measurements'])}"
            ]
            
            y_offset = 30
            for text in info_text:
                cv2.putText(vis_img, text, (10, y_offset),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                y_offset += 30
            
            return vis_img, len(matches)
        
        return None, 0
    
    def run_demo(self):
        """运行VIO演示"""
        print("\n" + "=" * 60)
        print("VIO演示模式")
        print("=" * 60)
        print("按键说明:")
        print("  's' - 保存当前帧")
        print("  'r' - 重置轨迹")
        print("  'q' - 退出")
        print("=" * 60)
        
        frame_count = 0
        last_time = time.time()
        fps = 0
        
        while self.running:
            try:
                # 获取同步数据
                sync_data = self.sync_data_queue.get(timeout=0.1)
                
                # 处理帧
                if self.slam is not None:
                    # 使用完整SLAM
                    pose = self.process_frame_with_slam(sync_data)
                    # TODO: 可视化pose和地图
                    vis_img = sync_data['left_image']
                else:
                    # 使用简化版本
                    vis_img, num_matches = self.process_frame_simple(sync_data)
                    if vis_img is None:
                        continue
                
                # 计算FPS
                frame_count += 1
                if frame_count % 10 == 0:
                    current_time = time.time()
                    fps = 10 / (current_time - last_time)
                    last_time = current_time
                
                # 添加FPS显示
                cv2.putText(vis_img, f"FPS: {fps:.1f}", (vis_img.shape[1] - 150, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                
                # 显示
                cv2.imshow("VIO Demo", vis_img)
                
                # 处理按键
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key == ord('s'):
                    save_path = f"vio_frame_{sync_data['frame_id']:06d}.jpg"
                    cv2.imwrite(save_path, vis_img)
                    print(f"已保存: {save_path}")
                elif key == ord('r'):
                    self.trajectory = []
                    self.timestamps = []
                    print("轨迹已重置")
                
            except queue.Empty:
                continue
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"处理错误: {e}")
                import traceback
                traceback.print_exc()
        
        print("\n演示结束")
    
    def stop(self):
        """停止VIO系统"""
        print("\n正在停止VIO系统...")
        self.running = False
        
        # 等待同步线程结束
        if hasattr(self, 'sync_thread'):
            self.sync_thread.join(timeout=1.0)
        
        # 释放资源
        self.stereo_camera.release()
        self.imu_reader.stop()
        
        if self.slam is not None:
            self.slam.shutdown()
        
        cv2.destroyAllWindows()
        
        print("✓ VIO系统已停止")
        
        if self.save_data and self.data_dir:
            print(f"数据已保存到: {self.data_dir}")


def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("双目视觉惯性里程计 (VIO) 测试程序")
    print("=" * 60)
    
    # 创建VIO系统
    vio = VIOSystem()
    
    # 询问是否使用ORB-SLAM3
    print("\n是否启用ORB-SLAM3? (需要预先安装)")
    print("  1 - 是 (完整SLAM功能)")
    print("  2 - 否 (简化演示模式)")
    choice = input("请选择 [1/2]: ").strip()
    
    if choice == '1':
        # 配置ORB-SLAM3路径
        vocab_path = input("ORB词汇表路径 [默认: ./ORBvoc.txt]: ").strip() or "./ORBvoc.txt"
        config_path = input("配置文件路径 [默认: ./config/stereo_imu.yaml]: ").strip() or "./config/stereo_imu.yaml"
        
        vio.initialize_slam(vocab_path, config_path)
    
    # 询问是否保存数据
    save_data = input("\n是否保存数据用于离线处理? [y/N]: ").strip().lower() == 'y'
    
    # 启动系统
    try:
        if vio.start(enable_save=save_data):
            vio.run_demo()
    except KeyboardInterrupt:
        print("\n用户中断")
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        vio.stop()


if __name__ == "__main__":
    main()
