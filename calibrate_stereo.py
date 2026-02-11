#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
双目相机标定工具（支持鱼眼镜头）
"""

import cv2
import numpy as np
import os
import json
import argparse
from datetime import datetime
from stereo_camera import StereoCamera
from config import Config


class StereoCalibrator:
    """双目相机标定器"""
    
    def __init__(self, pattern_size=(7, 10), square_size=30.0, 
                 is_fisheye=False):
        """
        Args:
            pattern_size: 棋盘格内角点数量 (rows, cols)
            square_size: 格子边长（毫米）
            is_fisheye: 是否为鱼眼镜头
        """
        self.pattern_size = pattern_size
        self.square_size = square_size  # mm
        self.is_fisheye = is_fisheye
        
        # 标定数据存储
        self.left_images = []
        self.right_images = []
        self.left_corners = []
        self.right_corners = []
        
        # 标定结果
        self.left_camera_matrix = None
        self.left_dist_coeffs = None
        self.right_camera_matrix = None
        self.right_dist_coeffs = None
        self.R = None  # 旋转矩阵
        self.T = None  # 平移向量
        self.E = None  # 本质矩阵
        self.F = None  # 基础矩阵
        
        print(f"双目相机标定器初始化:")
        print(f"  棋盘格: {pattern_size[0]}×{pattern_size[1]} 内角点")
        print(f"  格子尺寸: {square_size}mm")
        print(f"  镜头类型: {'鱼眼' if is_fisheye else '普通针孔'}")
    
    def collect_calibration_images(self, camera, num_images=20, 
                                   save_dir='calibration_images'):
        """
        采集标定图像
        
        Args:
            camera: StereoCamera对象
            num_images: 需要采集的图像对数量
            save_dir: 图像保存目录
        """
        os.makedirs(save_dir, exist_ok=True)
        
        print(f"\n开始采集标定图像 (目标: {num_images}张)")
        print("操作说明:")
        print("  - 按 [空格] 键拍摄当前帧")
        print("  - 按 [d] 键删除上一张")
        print("  - 按 [q] 键完成采集")
        print("\n拍摄建议:")
        print("  1. 保持棋盘格在两个相机中都清晰可见")
        print("  2. 在不同位置、角度、距离拍摄")
        print("  3. 覆盖图像的中心和边缘区域")
        print("  4. 保持棋盘格平整")
        print("  5. 距离建议: 0.5米 - 2.0米")
        
        collected = 0
        
        while collected < num_images:
            left_img, right_img = camera.read()
            
            if left_img is None or right_img is None:
                print("读取图像失败")
                break
            
            # 尝试检测角点
            left_gray = cv2.cvtColor(left_img, cv2.COLOR_BGR2GRAY)
            right_gray = cv2.cvtColor(right_img, cv2.COLOR_BGR2GRAY)
            
            left_ret, left_corners = cv2.findChessboardCorners(
                left_gray, self.pattern_size, None
            )
            right_ret, right_corners = cv2.findChessboardCorners(
                right_gray, self.pattern_size, None
            )
            
            # 显示检测结果
            left_display = left_img.copy()
            right_display = right_img.copy()
            
            if left_ret:
                cv2.drawChessboardCorners(left_display, self.pattern_size, 
                                         left_corners, left_ret)
            if right_ret:
                cv2.drawChessboardCorners(right_display, self.pattern_size,
                                         right_corners, right_ret)
            
            # 状态显示
            status = f"Collected: {collected}/{num_images}"
            if left_ret and right_ret:
                status += " | BOTH OK - Press [SPACE] to capture"
                cv2.putText(left_display, "READY", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                cv2.putText(right_display, "READY", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            else:
                status += " | PATTERN NOT DETECTED"
                if not left_ret:
                    cv2.putText(left_display, "NOT FOUND", (10, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                if not right_ret:
                    cv2.putText(right_display, "NOT FOUND", (10, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            
            cv2.putText(left_display, status, (10, left_img.shape[0] - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            # 显示
            combined = np.hstack([left_display, right_display])
            cv2.imshow('Calibration Collection', combined)
            
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord(' ') and left_ret and right_ret:
                # 保存图像
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                left_path = os.path.join(save_dir, f"left_{timestamp}.jpg")
                right_path = os.path.join(save_dir, f"right_{timestamp}.jpg")
                
                cv2.imwrite(left_path, left_img)
                cv2.imwrite(right_path, right_img)
                
                self.left_images.append(left_img)
                self.right_images.append(right_img)
                self.left_corners.append(left_corners)
                self.right_corners.append(right_corners)
                
                collected += 1
                print(f"✓ 已采集 {collected}/{num_images}")
                
            elif key == ord('d') and collected > 0:
                # 删除最后一张
                self.left_images.pop()
                self.right_images.pop()
                self.left_corners.pop()
                self.right_corners.pop()
                collected -= 1
                print(f"✗ 已删除最后一张, 当前 {collected}/{num_images}")
                
            elif key == ord('q'):
                if collected >= 10:
                    print(f"采集完成，共 {collected} 张图像")
                    break
                else:
                    print(f"至少需要10张图像，当前只有{collected}张")
        
        cv2.destroyAllWindows()
        return collected
    
    def calibrate(self):
        """执行标定计算"""
        if len(self.left_images) < 10:
            print("错误: 标定图像数量不足（至少需要10张）")
            return False
        
        print(f"\n开始标定计算...")
        print(f"  使用图像: {len(self.left_images)} 对")
        
        # 准备3D点
        objp = np.zeros((self.pattern_size[0] * self.pattern_size[1], 3), 
                       np.float32)
        objp[:, :2] = np.mgrid[0:self.pattern_size[0], 
                               0:self.pattern_size[1]].T.reshape(-1, 2)
        objp *= self.square_size  # 转换为毫米
        
        obj_points = [objp] * len(self.left_images)
        
        img_shape = self.left_images[0].shape[:2][::-1]  # (width, height)
        
        if self.is_fisheye:
            # 鱼眼镜头标定
            print("  使用鱼眼镜头模型...")
            calibration_flags = (cv2.fisheye.CALIB_RECOMPUTE_EXTRINSIC +
                                cv2.fisheye.CALIB_CHECK_COND +
                                cv2.fisheye.CALIB_FIX_SKEW)
            
            # 左相机
            self.left_camera_matrix = np.zeros((3, 3))
            self.left_dist_coeffs = np.zeros((4, 1))
            rvecs_left = [np.zeros((1, 1, 3), dtype=np.float64)] * len(obj_points)
            tvecs_left = [np.zeros((1, 1, 3), dtype=np.float64)] * len(obj_points)
            
            rms_left, _, _, _, _ = cv2.fisheye.calibrate(
                obj_points,
                self.left_corners,
                img_shape,
                self.left_camera_matrix,
                self.left_dist_coeffs,
                rvecs_left,
                tvecs_left,
                calibration_flags,
                (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 1e-6)
            )
            
            # 右相机
            self.right_camera_matrix = np.zeros((3, 3))
            self.right_dist_coeffs = np.zeros((4, 1))
            rvecs_right = [np.zeros((1, 1, 3), dtype=np.float64)] * len(obj_points)
            tvecs_right = [np.zeros((1, 1, 3), dtype=np.float64)] * len(obj_points)
            
            rms_right, _, _, _, _ = cv2.fisheye.calibrate(
                obj_points,
                self.right_corners,
                img_shape,
                self.right_camera_matrix,
                self.right_dist_coeffs,
                rvecs_right,
                tvecs_right,
                calibration_flags,
                (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 1e-6)
            )
            
            # 双目标定
            stereo_flags = cv2.fisheye.CALIB_FIX_INTRINSIC
            self.R = np.zeros((3, 3))
            self.T = np.zeros((3, 1))
            
            rms_stereo = cv2.fisheye.stereoCalibrate(
                obj_points,
                self.left_corners,
                self.right_corners,
                self.left_camera_matrix,
                self.left_dist_coeffs,
                self.right_camera_matrix,
                self.right_dist_coeffs,
                img_shape,
                self.R,
                self.T,
                stereo_flags,
                (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 1e-6)
            )[0]
            
        else:
            # 普通针孔相机标定
            print("  使用针孔相机模型...")
            
            # 左相机
            rms_left, self.left_camera_matrix, self.left_dist_coeffs, _, _ = \
                cv2.calibrateCamera(obj_points, self.left_corners, img_shape,
                                   None, None)
            
            # 右相机
            rms_right, self.right_camera_matrix, self.right_dist_coeffs, _, _ = \
                cv2.calibrateCamera(obj_points, self.right_corners, img_shape,
                                   None, None)
            
            # 双目标定
            flags = cv2.CALIB_FIX_INTRINSIC
            rms_stereo, _, _, _, _, self.R, self.T, self.E, self.F = \
                cv2.stereoCalibrate(
                    obj_points,
                    self.left_corners,
                    self.right_corners,
                    self.left_camera_matrix,
                    self.left_dist_coeffs,
                    self.right_camera_matrix,
                    self.right_dist_coeffs,
                    img_shape,
                    criteria=(cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER,
                             100, 1e-5),
                    flags=flags
                )
        
        # 计算基线距离
        baseline = np.linalg.norm(self.T) / 10.0  # 转换为厘米
        
        print("\n✓ 标定完成!")
        print(f"  左相机RMS误差: {rms_left:.3f} 像素")
        print(f"  右相机RMS误差: {rms_right:.3f} 像素")
        print(f"  双目RMS误差: {rms_stereo:.3f} 像素")
        print(f"  基线距离: {baseline:.2f} cm")
        print(f"  左焦距: fx={self.left_camera_matrix[0,0]:.1f}, "
              f"fy={self.left_camera_matrix[1,1]:.1f}")
        print(f"  右焦距: fx={self.right_camera_matrix[0,0]:.1f}, "
              f"fy={self.right_camera_matrix[1,1]:.1f}")
        
        return True
    
    def save_calibration(self, filename='stereo_calibration.json'):
        """保存标定结果"""
        data = {
            'timestamp': datetime.now().isoformat(),
            'pattern_size': self.pattern_size,
            'square_size_mm': self.square_size,
            'is_fisheye': self.is_fisheye,
            'num_images': len(self.left_images),
            'left_camera_matrix': self.left_camera_matrix.tolist(),
            'left_dist_coeffs': self.left_dist_coeffs.tolist(),
            'right_camera_matrix': self.right_camera_matrix.tolist(),
            'right_dist_coeffs': self.right_dist_coeffs.tolist(),
            'R': self.R.tolist(),
            'T': self.T.tolist(),
            'baseline_cm': float(np.linalg.norm(self.T) / 10.0),
            'focal_length_avg': float((self.left_camera_matrix[0,0] + 
                                      self.right_camera_matrix[0,0]) / 2)
        }
        
        if not self.is_fisheye and self.E is not None:
            data['E'] = self.E.tolist()
            data['F'] = self.F.tolist()
        
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2)
        
        print(f"\n✓ 标定结果已保存: {filename}")
        
        # 同时生成config.py更新建议
        print("\n建议更新 config.py:")
        print(f"  BASELINE = {data['baseline_cm']:.2f}  # cm")
        print(f"  FOCAL_LENGTH = {data['focal_length_avg']:.0f}  # pixels")


def main():
    parser = argparse.ArgumentParser(description='双目相机标定')
    parser.add_argument('--rows', type=int, default=7,
                       help='棋盘格内角点行数')
    parser.add_argument('--cols', type=int, default=10,
                       help='棋盘格内角点列数')
    parser.add_argument('--size', type=float, default=30.0,
                       help='格子边长(mm)')
    parser.add_argument('--num', type=int, default=20,
                       help='采集图像数量')
    parser.add_argument('--fisheye', action='store_true',
                       help='使用鱼眼镜头模型')
    parser.add_argument('--load', type=str, default=None,
                       help='从目录加载已有图像')
    
    args = parser.parse_args()
    
    # 初始化标定器
    calibrator = StereoCalibrator(
        pattern_size=(args.rows, args.cols),
        square_size=args.size,
        is_fisheye=args.fisheye
    )
    
    # 采集图像
    if args.load is None:
        print("\n初始化相机...")
        camera = StereoCamera(
            left_id=Config.LEFT_CAMERA_ID,
            right_id=Config.RIGHT_CAMERA_ID
        )
        
        num_collected = calibrator.collect_calibration_images(
            camera, 
            num_images=args.num
        )
        
        camera.release()
        
        if num_collected < 10:
            print("采集的图像数量不足，退出")
            return
    else:
        print(f"从目录加载图像: {args.load}")
        # TODO: 实现从目录加载已有标定图像
        print("此功能待实现")
        return
    
    # 执行标定
    if calibrator.calibrate():
        calibrator.save_calibration()


if __name__ == '__main__':
    main()
