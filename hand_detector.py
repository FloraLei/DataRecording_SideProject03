#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
手部检测模块
使用MediaPipe进行手部关键点检测和角度计算
"""

import cv2
import numpy as np
import mediapipe as mp


class HandDetector:
    """手部检测器"""
    
    def __init__(self, detection_confidence=0.5, tracking_confidence=0.5, max_num_hands=2):
        """
        初始化手部检测器
        
        Args:
            detection_confidence: 检测置信度阈值
            tracking_confidence: 跟踪置信度阈值
            max_num_hands: 最多检测手的数量
        """
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles
        
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=max_num_hands,
            min_detection_confidence=detection_confidence,
            min_tracking_confidence=tracking_confidence
        )
        
        # 手指名称
        self.finger_names = ['Thumb', 'Index', 'Middle', 'Ring', 'Pinky']
        
        # 关键点索引
        self.WRIST = 0
        self.THUMB_TIP = 4
        self.INDEX_TIP = 8
        self.MIDDLE_TIP = 12
        self.RING_TIP = 16
        self.PINKY_TIP = 20
        
    def detect(self, frame):
        """
        检测手部
        
        Args:
            frame: 输入图像
            
        Returns:
            results: 检测结果列表，每个元素包含：
                - landmarks: 关键点列表
                - handedness: 左右手信息
                - angles: 各手指角度
        """
        # 转换为RGB
        image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # 检测
        results = self.hands.process(image_rgb)
        
        if not results.multi_hand_landmarks:
            return []
        
        h, w, c = frame.shape
        detected_hands = []
        
        for hand_idx, hand_landmarks in enumerate(results.multi_hand_landmarks):
            # 获取左右手信息
            # 注意：MediaPipe返回的是镜像视角，需要翻转
            handedness_raw = results.multi_handedness[hand_idx].classification[0].label
            handedness = "Right" if handedness_raw == "Left" else "Left"  # 翻转左右
            handedness_score = results.multi_handedness[hand_idx].classification[0].score
            
            # 转换关键点为像素坐标
            landmarks = []
            for landmark in hand_landmarks.landmark:
                landmarks.append({
                    'x': landmark.x * w,
                    'y': landmark.y * h,
                    'z': landmark.z,  # 相对深度
                    'visibility': landmark.visibility if hasattr(landmark, 'visibility') else 1.0
                })
            
            # 计算手指角度
            angles = self.calculate_finger_angles(landmarks)
            
            detected_hands.append({
                'landmarks': landmarks,
                'handedness': handedness,
                'handedness_score': handedness_score,
                'angles': angles,
                'raw_landmarks': hand_landmarks
            })
        
        return detected_hands
    
    def calculate_finger_angles(self, landmarks):
        """
        计算各手指的角度
        
        Args:
            landmarks: 手部关键点
            
        Returns:
            angles: 字典，包含各手指的角度
        """
        angles = {}
        
        # 手指关节点索引
        finger_joints = {
            'Thumb': [1, 2, 3, 4],
            'Index': [5, 6, 7, 8],
            'Middle': [9, 10, 11, 12],
            'Ring': [13, 14, 15, 16],
            'Pinky': [17, 18, 19, 20]
        }
        
        for finger_name, joints in finger_joints.items():
            if len(joints) >= 3:
                # 计算手指弯曲角度（使用三个关键点）
                p1 = np.array([landmarks[joints[0]]['x'], landmarks[joints[0]]['y']])
                p2 = np.array([landmarks[joints[1]]['x'], landmarks[joints[1]]['y']])
                p3 = np.array([landmarks[joints[2]]['x'], landmarks[joints[2]]['y']])
                
                angle = self.calculate_angle(p1, p2, p3)
                angles[finger_name] = angle
        
        # 计算手掌平面角度
        wrist = np.array([landmarks[0]['x'], landmarks[0]['y']])
        index_mcp = np.array([landmarks[5]['x'], landmarks[5]['y']])
        pinky_mcp = np.array([landmarks[17]['x'], landmarks[17]['y']])
        
        # 手掌方向向量
        palm_vector = index_mcp - wrist
        palm_angle = np.degrees(np.arctan2(palm_vector[1], palm_vector[0]))
        angles['Palm'] = palm_angle
        
        return angles
    
    @staticmethod
    def calculate_angle(p1, p2, p3):
        """
        计算三点形成的角度
        
        Args:
            p1, p2, p3: 三个点的坐标
            
        Returns:
            angle: 角度（度）
        """
        v1 = p1 - p2
        v2 = p3 - p2
        
        # 计算向量夹角
        cos_angle = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-6)
        cos_angle = np.clip(cos_angle, -1.0, 1.0)
        angle = np.degrees(np.arccos(cos_angle))
        
        return angle
    
    def draw_results(self, frame, results):
        """
        在图像上绘制检测结果
        
        Args:
            frame: 输入图像
            results: 检测结果
            
        Returns:
            frame: 绘制后的图像
        """
        if not results:
            # 显示"未检测到手"提示
            cv2.putText(frame, "No Hand Detected", 
                       (10, 50),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
            return frame
        
        for hand_idx, hand in enumerate(results):
            # 绘制关键点和连接线
            if 'raw_landmarks' in hand:
                self.mp_drawing.draw_landmarks(
                    frame,
                    hand['raw_landmarks'],
                    self.mp_hands.HAND_CONNECTIONS,
                    self.mp_drawing_styles.get_default_hand_landmarks_style(),
                    self.mp_drawing_styles.get_default_hand_connections_style()
                )
            
            # 显示左右手信息
            handedness = hand['handedness']
            score = hand['handedness_score']
            wrist = hand['landmarks'][0]
            
            text = f"{handedness} ({score:.2f})"
            cv2.putText(frame, text, 
                       (int(wrist['x']), int(wrist['y']) - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)
            
            # 显示角度信息 - 每只手显示在不同列
            x_offset = 10 + hand_idx * 200  # 第一只手在左边，第二只手偏右200像素
            y_offset = 100
            
            # 显示手的序号
            cv2.putText(frame, f"Hand {hand_idx+1} ({handedness})", 
                       (x_offset, y_offset - 20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            
            for finger_name, angle in hand['angles'].items():
                if finger_name != 'Palm':
                    text = f"{finger_name}: {angle:.1f}°"
                    cv2.putText(frame, text,
                              (x_offset, y_offset),
                              cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 255), 2)
                    y_offset += 30
        
        return frame
    
    def is_fist(self, angles):
        """
        判断是否握拳
        
        Args:
            angles: 手指角度字典
            
        Returns:
            bool: 是否握拳
        """
        # 简单判断：如果所有手指角度都小于90度，认为是握拳
        finger_angles = [angles.get(name, 180) for name in self.finger_names if name in angles]
        return all(angle < 90 for angle in finger_angles)
    
    def is_open_hand(self, angles):
        """
        判断是否张开手掌
        
        Args:
            angles: 手指角度字典
            
        Returns:
            bool: 是否张开手掌
        """
        # 简单判断：如果所有手指角度都大于160度，认为是张开手掌
        finger_angles = [angles.get(name, 0) for name in self.finger_names if name in angles]
        return all(angle > 160 for angle in finger_angles)
    
    def calculate_gripper_opening(self, landmarks, image_width=None):
        """
        计算夹爪开合尺寸（拇指和食指尖端距离）
        
        Args:
            landmarks: 手部关键点列表
            image_width: 图像宽度（用于归一化，可选）
            
        Returns:
            dict: 包含开合距离信息
                - distance_pixels: 像素距离
                - distance_normalized: 归一化距离（0-1）
                - is_pinching: 是否捏合状态（距离<20像素）
        """
        # 拇指尖端（索引4）
        thumb_tip = landmarks[self.THUMB_TIP]
        # 食指尖端（索引8）
        index_tip = landmarks[self.INDEX_TIP]
        
        # 计算像素距离
        dx = thumb_tip['x'] - index_tip['x']
        dy = thumb_tip['y'] - index_tip['y']
        dz = thumb_tip['z'] - index_tip['z']  # Z轴深度差
        
        distance_2d = np.sqrt(dx**2 + dy**2)
        distance_3d = np.sqrt(dx**2 + dy**2 + dz**2)
        
        # 归一化距离（假设手掌宽度为参考）
        wrist = landmarks[self.WRIST]
        middle_mcp = landmarks[9]  # 中指根部
        palm_width = np.sqrt((wrist['x'] - middle_mcp['x'])**2 + 
                            (wrist['y'] - middle_mcp['y'])**2)
        
        distance_normalized = distance_2d / (palm_width + 1e-6)
        
        # 判断是否捏合状态（夹爪闭合）
        is_pinching = distance_2d < 20  # 小于20像素认为是捏合
        is_open = distance_2d > 80  # 大于80像素认为是张开
        
        return {
            'distance_2d_pixels': distance_2d,
            'distance_3d': distance_3d,
            'distance_normalized': distance_normalized,
            'is_pinching': is_pinching,
            'is_open': is_open,
            'thumb_tip': (thumb_tip['x'], thumb_tip['y']),
            'index_tip': (index_tip['x'], index_tip['y']),
            'palm_width': palm_width
        }
    
    def __del__(self):
        """析构函数"""
        if hasattr(self, 'hands'):
            self.hands.close()
