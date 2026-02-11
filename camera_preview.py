#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
摄像头实时预览工具 - 查看每个摄像头的画面
"""

import cv2
import numpy as np
import sys

def preview_camera(cam_id, duration=5):
    """预览单个摄像头"""
    print(f"\n预览摄像头 {cam_id}...")
    
    cap = cv2.VideoCapture(cam_id)
    if not cap.isOpened():
        print(f"✗ 无法打开摄像头 {cam_id}")
        return None
    
    # 读取几帧以了解分辨率和内容
    frames = []
    for i in range(30):  # 读取30帧
        ret, frame = cap.read()
        if ret and frame is not None:
            frames.append(frame)
        else:
            break
    
    cap.release()
    
    if frames:
        h, w = frames[0].shape[:2]
        print(f"✓ 摄像头 {cam_id} 可用: {w}x{h}, 读取到 {len(frames)} 帧")
        
        # 显示第一帧
        display_frame = frames[0].copy()
        cv2.putText(display_frame, f"Camera {cam_id}: {w}x{h}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2)
        cv2.putText(display_frame, f"Press any key to continue", (10, 70),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 1)
        
        # 缩放显示
        scale = 0.5
        display_h = int(h * scale)
        display_w = int(w * scale)
        display_frame = cv2.resize(display_frame, (display_w, display_h))
        
        cv2.imshow(f"Camera {cam_id}", display_frame)
        print(f"  显示摄像头{cam_id}的画面，按任意键继续...")
        cv2.waitKey(0)
        cv2.destroyWindow(f"Camera {cam_id}")
        
        return {'id': cam_id, 'width': w, 'height': h, 'frames': len(frames)}
    else:
        print(f"✗ 摄像头 {cam_id} 无法读取画面")
        return None

def preview_stereo(left_id, right_id, duration=10):
    """预览立体摄像头对"""
    print(f"\n预览立体摄像头对: 左={left_id}, 右={right_id}")
    print("按 'q' 退出预览")
    
    cap_left = cv2.VideoCapture(left_id)
    cap_right = cv2.VideoCapture(right_id)
    
    if not cap_left.isOpened() or not cap_right.isOpened():
        print("✗ 无法打开摄像头")
        return False
    
    frame_count = 0
    while frame_count < 100:  # 预览100帧
        ret_left, frame_left = cap_left.read()
        ret_right, frame_right = cap_right.read()
        
        if not ret_left or not ret_right:
            print("✗ 读取失败")
            break
        
        frame_count += 1
        
        # 调整高度一致
        lh, lw = frame_left.shape[:2]
        rh, rw = frame_right.shape[:2]
        
        if lh != rh:
            target_h = max(lh, rh)
            if lh != target_h:
                frame_left = cv2.resize(frame_left, (int(lw * target_h / lh), target_h))
            if rh != target_h:
                frame_right = cv2.resize(frame_right, (int(rw * target_h / rh), target_h))
        
        # 并排显示
        combined = np.hstack([frame_left, frame_right])
        
        # 添加信息
        cv2.putText(combined, f"Left (ID {left_id})", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(combined, f"Right (ID {right_id})", (frame_left.shape[1] + 10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(combined, f"Frame: {frame_count}", (10, 70),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 1)
        
        # 缩放显示
        scale = 0.4
        combined = cv2.resize(combined, (int(combined.shape[1] * scale), 
                                        int(combined.shape[0] * scale)))
        
        cv2.imshow("Stereo Preview", combined)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
    
    cap_left.release()
    cap_right.release()
    cv2.destroyAllWindows()
    
    print(f"✓ 预览完成，共显示 {frame_count} 帧")
    return True

def main():
    print("\n" + "=" * 60)
    print("摄像头预览工具")
    print("=" * 60)
    
    # 扫描可用摄像头
    available_ids = []
    for i in [0, 2, 4, 6, 8]:
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            ret, frame = cap.read()
            if ret and frame is not None:
                available_ids.append(i)
            cap.release()
    
    print(f"\n发现可用摄像头: {available_ids}")
    
    if len(available_ids) < 2:
        print("✗ 需要至少2个摄像头")
        return
    
    # 逐个预览每个摄像头
    cameras_info = []
    for cam_id in available_ids:
        info = preview_camera(cam_id)
        if info:
            cameras_info.append(info)
    
    # 建议配置
    print("\n" + "=" * 60)
    print("配置建议")
    print("=" * 60)
    
    print("\n可用的立体摄像头组合:")
    combo_idx = 1
    valid_combos = []
    for i in range(len(available_ids)):
        for j in range(i + 1, len(available_ids)):
            left_id = available_ids[i]
            right_id = available_ids[j]
            print(f"  {combo_idx}. LEFT_CAMERA_ID = {left_id}, RIGHT_CAMERA_ID = {right_id}")
            valid_combos.append((left_id, right_id))
            combo_idx += 1
    
    # 让用户选择
    while True:
        try:
            choice = input("\n请选择立体摄像头组合 (输入数字): ").strip()
            choice_idx = int(choice) - 1
            if 0 <= choice_idx < len(valid_combos):
                left_id, right_id = valid_combos[choice_idx]
                print(f"\n已选择: LEFT_CAMERA_ID = {left_id}, RIGHT_CAMERA_ID = {right_id}")
                
                # 预览选中的组合
                preview_stereo(left_id, right_id)
                
                # 保存配置
                print("\n" + "=" * 60)
                print("更新配置")
                print("=" * 60)
                print(f"\n请更新 config.py 中的以下配置:")
                print(f"  LEFT_CAMERA_ID = {left_id}")
                print(f"  RIGHT_CAMERA_ID = {right_id}")
                break
            else:
                print("✗ 选择无效，请重试")
        except ValueError:
            print("✗ 请输入有效的数字")

if __name__ == "__main__":
    main()
