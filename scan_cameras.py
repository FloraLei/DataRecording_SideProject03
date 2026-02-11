#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
摄像头扫描工具 - 找出正确的摄像头编号
"""

import cv2
import sys

def scan_cameras(max_id=10):
    """扫描可用的摄像头"""
    print("=" * 60)
    print("摄像头扫描工具")
    print("=" * 60)
    print()
    
    available_cameras = []
    
    for i in range(max_id):
        try:
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                # 获取分辨率
                width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                fps = int(cap.get(cv2.CAP_PROP_FPS))
                
                # 测试读取
                ret, frame = cap.read()
                if ret and frame is not None:
                    actual_h, actual_w = frame.shape[:2]
                    print(f"✓ /dev/video{i} - 分辨率: {actual_w}x{actual_h}, FPS: {fps}")
                    available_cameras.append({
                        'id': i,
                        'width': actual_w,
                        'height': actual_h,
                        'fps': fps
                    })
                else:
                    print(f"⚠ /dev/video{i} - 打开但无法读取")
                
                cap.release()
            else:
                print(f"✗ /dev/video{i} - 无法打开")
        except Exception as e:
            pass
    
    print()
    print("=" * 60)
    print("总结")
    print("=" * 60)
    print(f"发现 {len(available_cameras)} 个可用摄像头:")
    for cam in available_cameras:
        print(f"  ID {cam['id']}: {cam['width']}x{cam['height']}@{cam['fps']}fps")
    
    print()
    if len(available_cameras) >= 2:
        # 推荐配置
        print("推荐配置:")
        cams = sorted(available_cameras, key=lambda x: x['id'])
        
        # 尝试找到两个分辨率不同的摄像头（立体配置）
        if cams[0]['height'] != cams[1]['height']:
            print(f"  LEFT_CAMERA_ID = {cams[0]['id']}")
            print(f"  RIGHT_CAMERA_ID = {cams[1]['id']}")
        else:
            # 分辨率相同，就用前两个
            print(f"  LEFT_CAMERA_ID = {cams[0]['id']}")
            print(f"  RIGHT_CAMERA_ID = {cams[1]['id'] if len(cams) > 1 else 'N/A'}")
    
    print()
    return available_cameras

if __name__ == "__main__":
    available = scan_cameras()
    
    if len(available) < 2:
        print("⚠ 警告: 需要至少2个摄像头用于立体拍摄")
        sys.exit(1)
