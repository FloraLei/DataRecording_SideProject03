#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单的摄像头显示测试脚本
"""

import cv2
import numpy as np
from stereo_camera import StereoCamera
from config import Config

def main():
    print("启动摄像头显示测试...")
    
    # 初始化相机
    stereo_cam = StereoCamera(
        left_cam_id=Config.LEFT_CAMERA_ID,
        right_cam_id=Config.RIGHT_CAMERA_ID,
        baseline=Config.BASELINE,
        enable_sync=True,
        sync_mode="software"
    )
    
    if not stereo_cam.open():
        print("错误：无法打开相机")
        return
    
    print("相机已打开，显示中... 按 'q' 退出")
    
    frame_count = 0
    while True:
        left_frame, right_frame = stereo_cam.read()
        
        if left_frame is None or right_frame is None:
            print(f"警告：第 {frame_count} 帧读取失败")
            continue
        
        frame_count += 1
        
        # 获取图像尺寸
        lh, lw = left_frame.shape[:2]
        rh, rw = right_frame.shape[:2]
        
        # 调整图像尺寸以便并排显示
        if lh != rh:
            target_h = max(lh, rh)
            if lh != target_h:
                new_lw = int(lw * (target_h / lh))
                left_frame = cv2.resize(left_frame, (new_lw, target_h))
            if rh != target_h:
                new_rw = int(rw * (target_h / rh))
                right_frame = cv2.resize(right_frame, (new_rw, target_h))
        
        # 并排显示
        combined = np.hstack([left_frame, right_frame])
        
        # 添加帧计数和文字
        cv2.putText(combined, f"Frame: {frame_count}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2)
        cv2.putText(combined, f"Left: {left_frame.shape[1]}x{left_frame.shape[0]}", (10, 70),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
        cv2.putText(combined, f"Right: {right_frame.shape[1]}x{right_frame.shape[0]}", 
                   (left_frame.shape[1] + 10, 70),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        
        # 缩放显示
        scale = 0.5
        display_w = int(combined.shape[1] * scale)
        display_h = int(combined.shape[0] * scale)
        combined_resized = cv2.resize(combined, (display_w, display_h))
        
        # 显示
        cv2.imshow('Camera Display Test', combined_resized)
        
        # 按键处理
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            print(f"保存第 {frame_count} 帧...")
            cv2.imwrite(f"test_frame_{frame_count}_left.jpg", left_frame)
            cv2.imwrite(f"test_frame_{frame_count}_right.jpg", right_frame)
            print("已保存")
    
    stereo_cam.release()
    cv2.destroyAllWindows()
    print(f"程序结束，共读取 {frame_count} 帧")

if __name__ == "__main__":
    main()
