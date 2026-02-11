#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试手部检测
单相机测试手部检测功能
"""

import cv2
from hand_detector import HandDetector


def main():
    """主函数"""
    print("手部检测测试")
    print("按 'q' 退出")
    
    # 初始化相机
    camera_id = 0
    cap = cv2.VideoCapture(camera_id)
    
    if not cap.isOpened():
        print(f"错误: 无法打开相机 {camera_id}")
        return
    
    # 设置分辨率
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    
    # 初始化手部检测器
    detector = HandDetector(
        detection_confidence=0.5,
        tracking_confidence=0.5,
        max_num_hands=2
    )
    
    print("手部检测器已初始化")
    
    import time
    fps_time = time.time()
    frame_count = 0
    
    while True:
        ret, frame = cap.read()
        
        if not ret:
            print("无法读取帧")
            break
        
        # 检测手部
        results = detector.detect(frame)
        
        # 绘制结果
        display_frame = detector.draw_results(frame.copy(), results)
        
        # 显示检测信息
        info_y = 30
        for i, hand in enumerate(results):
            info = f"Hand {i+1}: {hand['handedness']} ({hand['handedness_score']:.2f})"
            cv2.putText(display_frame, info, (10, info_y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            info_y += 25
            
            # 显示角度
            for finger_name, angle in hand['angles'].items():
                if finger_name != 'Palm':
                    info = f"  {finger_name}: {angle:.1f}°"
                    cv2.putText(display_frame, info, (10, info_y),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
                    info_y += 20
        
        # 计算FPS
        frame_count += 1
        if frame_count >= 10:
            current_time = time.time()
            fps = frame_count / (current_time - fps_time)
            fps_time = current_time
            frame_count = 0
            
            cv2.putText(display_frame, f"FPS: {fps:.1f}",
                       (display_frame.shape[1] - 150, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        
        # 显示
        cv2.imshow('Hand Detection Test', display_frame)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()
    print("测试结束")


if __name__ == "__main__":
    main()
