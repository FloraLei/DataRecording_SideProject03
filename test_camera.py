#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试相机工具
用于检测系统中可用的相机设备
"""

import cv2
import sys


def test_cameras(max_cameras=10):
    """
    测试系统中的相机设备
    
    Args:
        max_cameras: 最大测试相机数量
    """
    print("=" * 60)
    print("相机检测工具")
    print("=" * 60)
    
    available_cameras = []
    
    for camera_id in range(max_cameras):
        cap = cv2.VideoCapture(camera_id)
        
        if cap.isOpened():
            # 获取相机信息
            width = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
            height = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
            fps = cap.get(cv2.CAP_PROP_FPS)
            
            # 尝试读取一帧
            ret, frame = cap.read()
            
            if ret:
                print(f"\n✓ 相机 {camera_id} 可用")
                print(f"  分辨率: {int(width)} x {int(height)}")
                print(f"  帧率: {fps:.1f} FPS")
                print(f"  实际帧大小: {frame.shape[1]} x {frame.shape[0]}")
                available_cameras.append(camera_id)
            else:
                print(f"\n✗ 相机 {camera_id} 无法读取帧")
            
            cap.release()
        else:
            # 不打印未找到的相机，避免输出过多
            pass
    
    print("\n" + "=" * 60)
    if available_cameras:
        print(f"找到 {len(available_cameras)} 个可用相机: {available_cameras}")
        print("\n建议配置:")
        if len(available_cameras) >= 2:
            print(f"  LEFT_CAMERA_ID = {available_cameras[0]}")
            print(f"  RIGHT_CAMERA_ID = {available_cameras[1]}")
        else:
            print("  警告: 需要至少两个相机来构建双目系统")
    else:
        print("未找到可用相机")
    print("=" * 60)
    
    return available_cameras


def preview_camera(camera_id):
    """
    预览指定相机
    
    Args:
        camera_id: 相机设备ID
    """
    print(f"\n正在打开相机 {camera_id} 进行预览...")
    print("按 'q' 退出预览")
    
    cap = cv2.VideoCapture(camera_id)
    
    if not cap.isOpened():
        print(f"错误: 无法打开相机 {camera_id}")
        return False
    
    # 设置分辨率
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
    
    window_name = f'Camera {camera_id} Preview'
    
    while True:
        ret, frame = cap.read()
        
        if not ret:
            print("无法读取帧")
            break
        
        # 显示相机信息
        info_text = f"Camera {camera_id} - {frame.shape[1]}x{frame.shape[0]}"
        cv2.putText(frame, info_text, (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        
        # 调整显示大小
        display_height = 720
        scale = display_height / frame.shape[0]
        display_width = int(frame.shape[1] * scale)
        frame_resized = cv2.resize(frame, (display_width, display_height))
        
        cv2.imshow(window_name, frame_resized)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()
    print("预览结束")
    
    return True


def main():
    """主函数"""
    print("双目相机检测工具\n")
    
    # 测试所有相机
    available_cameras = test_cameras()
    
    if not available_cameras:
        print("\n未找到可用相机，请检查相机连接")
        return
    
    # 询问是否预览
    print("\n是否要预览某个相机? (y/n): ", end='')
    try:
        choice = input().strip().lower()
        
        if choice == 'y':
            print("\n可用相机列表:")
            for i, cam_id in enumerate(available_cameras):
                print(f"  {i+1}. 相机 {cam_id}")
            
            print(f"\n选择要预览的相机 (1-{len(available_cameras)}): ", end='')
            idx = int(input().strip()) - 1
            
            if 0 <= idx < len(available_cameras):
                preview_camera(available_cameras[idx])
            else:
                print("无效选择")
    except KeyboardInterrupt:
        print("\n\n已取消")
    except Exception as e:
        print(f"\n错误: {e}")


if __name__ == "__main__":
    main()
