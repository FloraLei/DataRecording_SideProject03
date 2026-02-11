#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
双目相机手部检测与录音系统
功能：
1. 双目相机实时捕获
2. 手部检测和角度计算
3. 立体视觉距离测量
4. 实时录音转文字
"""

import cv2
import numpy as np
import threading
import queue
import time
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
from stereo_camera import StereoCamera
from hand_detector import HandDetector
from audio_recorder import AudioRecorder
from config import Config


class DataRecordingSystem:
    """数据采集系统主类"""
    
    def __init__(self, config):
        self.config = config
        self.running = False
        
        # 初始化各个模块
        self.stereo_camera = StereoCamera(
            left_cam_id=config.LEFT_CAMERA_ID,
            right_cam_id=config.RIGHT_CAMERA_ID,
            baseline=config.BASELINE,
            enable_sync=config.ENABLE_TIME_SYNC if hasattr(config, 'ENABLE_TIME_SYNC') else True,
            sync_mode=config.SYNC_MODE if hasattr(config, 'SYNC_MODE') else "software"
        )
        
        # 为左右相机创建独立的检测器（避免内部状态互相干扰）
        self.left_hand_detector = HandDetector(
            detection_confidence=config.DETECTION_CONFIDENCE,
            tracking_confidence=config.TRACKING_CONFIDENCE,
            max_num_hands=config.MAX_NUM_HANDS
        )
        self.right_hand_detector = HandDetector(
            detection_confidence=config.DETECTION_CONFIDENCE,
            tracking_confidence=config.TRACKING_CONFIDENCE,
            max_num_hands=config.MAX_NUM_HANDS
        )
        self.audio_recorder = AudioRecorder() if config.ENABLE_AUDIO else None
        
        # 数据队列
        self.audio_text_queue = queue.Queue()
        
        # 语音识别文本历史（保存最近5条）
        self.speech_history = []
        self.max_speech_history = 5
        
        # 初始化中文字体
        self.font = self._load_chinese_font()
    
    def _load_chinese_font(self):
        """加载中文字体"""
        try:
            # 尝试加载系统中文字体
            font_paths = [
                "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
                "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
                "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
            ]
            
            for font_path in font_paths:
                try:
                    return ImageFont.truetype(font_path, 40)
                except:
                    continue
            
            # 如果都失败，使用默认字体
            return ImageFont.load_default()
        except:
            return ImageFont.load_default()
    
    def _put_chinese_text(self, img, text, position, color=(0, 255, 255)):
        """在图像上绘制中文文字"""
        img_pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(img_pil)
        draw.text(position, text, font=self.font, fill=color)
        return cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
        
    def start(self):
        """启动系统"""
        print("正在启动数据采集系统...")
        
        # 打开相机
        if not self.stereo_camera.open():
            print("错误：无法打开双目相机")
            return False
        
        # 启动录音线程
        if self.audio_recorder:
            audio_thread = threading.Thread(target=self.audio_recorder.start_recording, 
                                           args=(self.audio_text_queue,))
            audio_thread.daemon = True
            audio_thread.start()
        
        self.running = True
        print("系统启动成功！")
        print("按 'q' 退出, 's' 保存当前帧, 'c' 进行相机标定")
        
        return True
    
    def run(self):
        """主循环"""
        if not self.start():
            return
        
        fps_time = time.time()
        frame_count = 0
        
        try:
            while self.running:
                # 获取双目图像
                left_frame, right_frame = self.stereo_camera.read()
                
                if left_frame is None or right_frame is None:
                    print("警告：无法读取相机帧")
                    continue
                
                # 在左右图像上检测手部（使用独立的检测器）
                left_results = self.left_hand_detector.detect(left_frame)
                right_results = self.right_hand_detector.detect(right_frame)
                
                # 绘制手部关键点和角度
                left_display = self.left_hand_detector.draw_results(left_frame.copy(), left_results)
                right_display = self.right_hand_detector.draw_results(right_frame.copy(), right_results)
                
                # 计算距离（如果两个相机都检测到手）
                if left_results and right_results:
                    distance = self.stereo_camera.calculate_distance(
                        left_results[0]['landmarks'],
                        right_results[0]['landmarks']
                    )
                    
                    if distance is not None:
                        # 在左图显示距离信息
                        cv2.putText(left_display, f"Distance: {distance:.2f} cm", 
                                  (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 
                                  1.2, (0, 0, 255), 3)
                
                # 显示音频转文字结果
                while not self.audio_text_queue.empty():
                    try:
                        text = self.audio_text_queue.get_nowait()
                        # 在终端清晰显示识别的文字
                        print(f"\n{'='*60}")
                        print(f"[语音识别] {text}")
                        print(f"{'='*60}\n")
                        
                        # 添加到历史记录
                        self.speech_history.append(text)
                        if len(self.speech_history) > self.max_speech_history:
                            self.speech_history.pop(0)
                    except queue.Empty:
                        break
                
                # 计算FPS
                frame_count += 1
                if frame_count >= 10:
                    current_time = time.time()
                    fps = frame_count / (current_time - fps_time)
                    fps_time = current_time
                    frame_count = 0
                    
                    # 显示FPS
                    cv2.putText(left_display, f"FPS: {fps:.1f}", 
                              (10, left_display.shape[0] - 10),
                              cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                    
                    # 显示同步信息
                    sync_info = self.stereo_camera.get_sync_info()
                    if sync_info.get("enabled") and sync_info.get("time_diff_ms") is not None:
                        sync_text = f"Sync: {sync_info['time_diff_ms']:.2f}ms"
                        cv2.putText(left_display, sync_text,
                                  (10, left_display.shape[0] - 40),
                                  cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                
                # 组合显示左右图像（确保高度一致，避免因分辨率差异导致 hstack 失败）
                lh, lw = left_display.shape[:2]
                rh, rw = right_display.shape[:2]
                if lh != rh:
                    target_h = max(lh, rh)
                    if lh != target_h:
                        new_lw = int(lw * (target_h / lh))
                        left_display = cv2.resize(left_display, (new_lw, target_h))
                    if rh != target_h:
                        new_rw = int(rw * (target_h / rh))
                        right_display = cv2.resize(right_display, (new_rw, target_h))

                combined = np.hstack([left_display, right_display])
                
                # 在图像下方添加文字区域
                if self.speech_history:
                    # 计算文字区域高度
                    text_height = 55
                    padding = 20
                    text_area_height = len(self.speech_history) * text_height + padding * 2
                    
                    # 创建黑色文字区域
                    text_area = np.zeros((text_area_height, combined.shape[1], 3), dtype=np.uint8)
                    
                    # 在文字区域绘制语音识别文本
                    y_offset = padding
                    for i, text in enumerate(self.speech_history):
                        display_text = f"[{i+1}] {text}"
                        text_area = self._put_chinese_text(text_area, display_text, 
                                                          (25, y_offset), color=(255, 255, 0))
                        y_offset += text_height
                    
                    # 将文字区域添加到图像下方
                    combined = np.vstack([combined, text_area])
                
                # 调整显示大小（适配15寸屏幕）
                scale = self.config.DISPLAY_SCALE
                display_width = int(combined.shape[1] * scale)
                display_height = int(combined.shape[0] * scale)
                combined_resized = cv2.resize(combined, (display_width, display_height))
                
                cv2.imshow('Stereo Camera - Hand Detection', combined_resized)
                
                # 处理按键
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    self.running = False
                elif key == ord('s'):
                    self.save_frame(left_frame, right_frame, left_results, right_results)
                elif key == ord('c'):
                    print("开始相机标定...")
                    self.stereo_camera.calibrate()
                    
        except KeyboardInterrupt:
            print("\n接收到退出信号...")
        finally:
            self.stop()
    
    def save_frame(self, left_frame, right_frame, left_results, right_results):
        """保存当前帧和检测结果"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 保存图像
        cv2.imwrite(f"data/left_{timestamp}.jpg", left_frame)
        cv2.imwrite(f"data/right_{timestamp}.jpg", right_frame)
        
        # 保存检测结果
        data = {
            'timestamp': timestamp,
            'left_hands': left_results,
            'right_hands': right_results
        }
        
        import json
        with open(f"data/detection_{timestamp}.json", 'w') as f:
            json.dump(data, f, indent=2, default=str)
        
        print(f"已保存帧: {timestamp}")
    
    def stop(self):
        """停止系统"""
        print("正在停止系统...")
        self.running = False
        
        if self.audio_recorder:
            self.audio_recorder.stop()
        
        self.stereo_camera.release()
        cv2.destroyAllWindows()
        print("系统已停止")


def main():
    """主函数"""
    # 加载配置
    config = Config()
    
    # 创建数据目录
    import os
    os.makedirs('data', exist_ok=True)
    
    # 创建并运行系统
    system = DataRecordingSystem(config)
    system.run()


if __name__ == "__main__":
    main()
