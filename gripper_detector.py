#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
机器人夹爪检测模块
基于颜色和轮廓检测橙色夹爪的开合状态
"""

import cv2
import numpy as np


class GripperDetector:
    """橙色夹爪检测器"""
    
    def __init__(self, 
                 color_lower=(5, 100, 100),   # HSV橙色下限
                 color_upper=(20, 255, 255),  # HSV橙色上限
                 min_area=500,                # 最小轮廓面积
                 max_area=50000):             # 最大轮廓面积
        """
        初始化夹爪检测器
        
        Args:
            color_lower: HSV色彩空间的下限 (H, S, V)
            color_upper: HSV色彩空间的上限 (H, S, V)
            min_area: 最小轮廓面积（过滤噪声）
            max_area: 最大轮廓面积（过滤背景）
        """
        self.color_lower = np.array(color_lower)
        self.color_upper = np.array(color_upper)
        self.min_area = min_area
        self.max_area = max_area
        
        # 形态学操作的核
        self.kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        
    def detect(self, frame, debug=False):
        """
        检测夹爪
        
        Args:
            frame: 输入图像（BGR格式）
            debug: 是否返回调试图像
            
        Returns:
            result: 检测结果字典
                - gripper_parts: 检测到的夹爪部件列表
                - opening_distance: 开合距离（像素）
                - opening_distance_3d: 3D开合距离（如果有深度信息）
                - state: 状态（OPEN/CLOSED/PARTIAL）
                - center: 夹爪中心点
            debug_img: 调试图像（如果debug=True）
        """
        # 转换到HSV色彩空间
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # 颜色分割
        mask = cv2.inRange(hsv, self.color_lower, self.color_upper)
        
        # 形态学操作：去除噪声
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, self.kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, self.kernel)
        
        # 查找轮廓
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # 过滤轮廓（按面积）
        valid_contours = []
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if self.min_area < area < self.max_area:
                valid_contours.append(cnt)
        
        # 排序轮廓（按面积从大到小）
        valid_contours = sorted(valid_contours, key=cv2.contourArea, reverse=True)
        
        # 提取夹爪部件信息
        gripper_parts = []
        for cnt in valid_contours[:2]:  # 最多取两个最大的轮廓（两个爪片）
            # 计算轮廓的中心
            M = cv2.moments(cnt)
            if M["m00"] != 0:
                cx = int(M["m10"] / M["m00"])
                cy = int(M["m01"] / M["m00"])
            else:
                cx, cy = 0, 0
            
            # 计算边界框
            x, y, w, h = cv2.boundingRect(cnt)
            
            # 计算最小外接矩形
            rect = cv2.minAreaRect(cnt)
            box = cv2.boxPoints(rect)
            box = np.intp(box)  # 使用intp替代int0
            
            gripper_parts.append({
                'contour': cnt,
                'center': (cx, cy),
                'bbox': (x, y, w, h),
                'area': cv2.contourArea(cnt),
                'rect': rect,
                'box': box
            })
        
        # 计算开合距离
        opening_distance = 0
        center = None
        state = "UNKNOWN"
        
        if len(gripper_parts) >= 2:
            # 计算两个爪片中心的距离
            p1 = gripper_parts[0]['center']
            p2 = gripper_parts[1]['center']
            opening_distance = np.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)
            
            # 计算夹爪整体中心
            center = ((p1[0] + p2[0]) // 2, (p1[1] + p2[1]) // 2)
            
            # 判断状态
            if opening_distance < 30:
                state = "CLOSED"
            elif opening_distance > 100:
                state = "OPEN"
            else:
                state = "PARTIAL"
        elif len(gripper_parts) == 1:
            # 只检测到一个部件（可能完全闭合或只看到一半）
            center = gripper_parts[0]['center']
            state = "CLOSED"
            opening_distance = 0
        
        result = {
            'gripper_parts': gripper_parts,
            'opening_distance': opening_distance,
            'state': state,
            'center': center,
            'detected': len(gripper_parts) > 0
        }
        
        if debug:
            debug_img = self._create_debug_image(frame, mask, result)
            return result, debug_img
        
        return result
    
    def _create_debug_image(self, frame, mask, result):
        """创建调试图像"""
        debug_img = frame.copy()
        
        # 绘制轮廓
        for part in result['gripper_parts']:
            # 绘制轮廓
            cv2.drawContours(debug_img, [part['contour']], -1, (0, 255, 0), 2)
            
            # 绘制中心点
            cv2.circle(debug_img, part['center'], 5, (255, 0, 0), -1)
            
            # 绘制最小外接矩形
            cv2.drawContours(debug_img, [part['box']], 0, (0, 0, 255), 2)
        
        # 绘制连线和距离
        if len(result['gripper_parts']) >= 2:
            p1 = result['gripper_parts'][0]['center']
            p2 = result['gripper_parts'][1]['center']
            
            # 根据状态选择颜色
            if result['state'] == "CLOSED":
                line_color = (0, 0, 255)  # 红色
            elif result['state'] == "OPEN":
                line_color = (0, 255, 0)  # 绿色
            else:
                line_color = (0, 255, 255)  # 黄色
            
            # 绘制连线
            cv2.line(debug_img, p1, p2, line_color, 3)
            
            # 绘制距离文本
            mid_pt = result['center']
            text = f"{result['opening_distance']:.0f}px"
            cv2.putText(debug_img, text, mid_pt,
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, line_color, 2)
        
        # 显示状态
        if result['detected']:
            state_text = f"Gripper: {result['state']}"
            color = (0, 0, 255) if result['state'] == "CLOSED" else \
                    (0, 255, 0) if result['state'] == "OPEN" else (0, 255, 255)
            cv2.putText(debug_img, state_text, (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.0, color, 2)
        else:
            cv2.putText(debug_img, "No Gripper Detected", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
        
        # 在右上角显示掩码
        mask_rgb = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
        h, w = mask.shape
        small_mask = cv2.resize(mask_rgb, (w//4, h//4))
        debug_img[0:h//4, w-w//4:w] = small_mask
        
        return debug_img
    
    def draw_results(self, frame, result):
        """
        在图像上绘制检测结果
        
        Args:
            frame: 输入图像
            result: 检测结果
            
        Returns:
            frame: 绘制后的图像
        """
        if not result['detected']:
            cv2.putText(frame, "No Gripper Detected", (10, 50),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
            return frame
        
        # 绘制轮廓
        for part in result['gripper_parts']:
            cv2.drawContours(frame, [part['contour']], -1, (0, 255, 0), 2)
            cv2.circle(frame, part['center'], 5, (255, 0, 0), -1)
        
        # 绘制连线和距离
        if len(result['gripper_parts']) >= 2:
            p1 = result['gripper_parts'][0]['center']
            p2 = result['gripper_parts'][1]['center']
            
            # 根据状态选择颜色
            if result['state'] == "CLOSED":
                line_color = (0, 0, 255)  # 红色
            elif result['state'] == "OPEN":
                line_color = (0, 255, 0)  # 绿色
            else:
                line_color = (0, 255, 255)  # 黄色
            
            cv2.line(frame, p1, p2, line_color, 3)
            
            mid_pt = result['center']
            text = f"{result['opening_distance']:.0f}px ({result['state']})"
            cv2.putText(frame, text, (mid_pt[0]-50, mid_pt[1]-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, line_color, 2)
        
        return frame
    
    def calculate_3d_position(self, result, disparity_map, camera_params):
        """
        计算夹爪的3D位置（需要深度图）
        
        Args:
            result: 检测结果
            disparity_map: 视差图
            camera_params: 相机参数 (focal_length, baseline, cx, cy)
            
        Returns:
            position_3d: (x, y, z) 3D位置
            opening_3d: 3D空间中的开合距离（米）
        """
        if not result['detected'] or result['center'] is None:
            return None, 0
        
        focal_length, baseline, cx, cy = camera_params
        
        # 获取夹爪中心的深度
        center_x, center_y = result['center']
        
        # 确保坐标在范围内
        h, w = disparity_map.shape
        center_x = max(0, min(w-1, center_x))
        center_y = max(0, min(h-1, center_y))
        
        d = disparity_map[center_y, center_x]
        
        if d > 0:
            # 计算深度
            Z = (focal_length * baseline) / d
            X = (center_x - cx) * Z / focal_length
            Y = (center_y - cy) * Z / focal_length
            
            # 计算3D开合距离
            opening_3d = result['opening_distance'] * Z / focal_length
            
            return (X, Y, Z), opening_3d
        
        return None, 0
    
    def adjust_color_range(self, h_range=10, s_range=50, v_range=50):
        """
        调整颜色检测范围（用于调试）
        
        Args:
            h_range: 色调范围
            s_range: 饱和度范围
            v_range: 亮度范围
        """
        center_h = (self.color_lower[0] + self.color_upper[0]) // 2
        self.color_lower = np.array([center_h - h_range, 100 - s_range, 100 - v_range])
        self.color_upper = np.array([center_h + h_range, 255, 255])
        print(f"调整颜色范围: Lower={self.color_lower}, Upper={self.color_upper}")
