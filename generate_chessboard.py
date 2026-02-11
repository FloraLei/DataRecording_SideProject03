#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成标定用棋盘格图案（A3尺寸）
"""

import cv2
import numpy as np
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A3, A4
from reportlab.lib.units import mm
import argparse


def generate_chessboard_image(rows=7, cols=10, square_size_mm=30, dpi=300):
    """
    生成棋盘格PNG图像（高分辨率打印用）
    
    Args:
        rows: 内角点行数（不是格子数）
        cols: 内角点列数
        square_size_mm: 每个格子的边长（毫米）
        dpi: 打印分辨率
    """
    # 计算像素尺寸
    square_size_px = int(square_size_mm * dpi / 25.4)
    
    # 棋盘格实际是(rows+1)×(cols+1)个格子
    img_height = square_size_px * (rows + 1)
    img_width = square_size_px * (cols + 1)
    
    # 创建图像
    img = np.zeros((img_height, img_width), dtype=np.uint8)
    
    # 绘制棋盘格
    for i in range(rows + 1):
        for j in range(cols + 1):
            if (i + j) % 2 == 0:
                y1 = i * square_size_px
                y2 = (i + 1) * square_size_px
                x1 = j * square_size_px
                x2 = (j + 1) * square_size_px
                img[y1:y2, x1:x2] = 255
    
    return img


def generate_chessboard_pdf(filename, rows=7, cols=10, square_size_mm=30, 
                            paper_size='A3', add_border=True):
    """
    生成PDF格式的棋盘格（更精确，推荐）
    
    Args:
        filename: 输出PDF文件名
        rows: 内角点行数
        cols: 内角点列数  
        square_size_mm: 格子边长（毫米）
        paper_size: 纸张大小 'A3' 或 'A4'
        add_border: 是否添加边框和标注
    """
    # 选择纸张尺寸
    if paper_size.upper() == 'A3':
        page_size = A3
        page_name = 'A3'
    else:
        page_size = A4
        page_name = 'A4'
    
    c = canvas.Canvas(filename, pagesize=page_size)
    page_width, page_height = page_size
    
    # 计算棋盘格总尺寸
    board_width = (cols + 1) * square_size_mm * mm
    board_height = (rows + 1) * square_size_mm * mm
    
    # 留出边距（10mm）
    margin = 10 * mm
    usable_width = page_width - 2 * margin
    usable_height = page_height - 2 * margin
    
    # 检查是否能放下
    if board_width > usable_width or board_height > usable_height:
        print(f"警告: 棋盘格太大，超出{page_name}可用范围")
        print(f"  棋盘格: {board_width/mm:.0f}×{board_height/mm:.0f}mm")
        print(f"  可用区域: {usable_width/mm:.0f}×{usable_height/mm:.0f}mm (含10mm边距)")
        print(f"  建议减小square_size_mm或格子数量")
    
    # 居中放置（考虑边距）
    start_x = (page_width - board_width) / 2
    start_y = (page_height - board_height) / 2
    
    # 绘制棋盘格
    for i in range(rows + 1):
        for j in range(cols + 1):
            if (i + j) % 2 == 0:
                x = start_x + j * square_size_mm * mm
                y = start_y + i * square_size_mm * mm
                c.setFillColorRGB(0, 0, 0)  # 黑色
                c.rect(x, y, square_size_mm * mm, square_size_mm * mm, 
                      fill=True, stroke=False)
    
    if add_border:
        # 添加外框
        c.setStrokeColorRGB(1, 0, 0)  # 红色边框
        c.setLineWidth(2)
        c.rect(start_x, start_y, board_width, board_height, 
              fill=False, stroke=True)
        
        # 添加标注信息
        c.setFillColorRGB(0, 0, 0)
        c.setFont("Helvetica", 12)
        
        info_y = start_y - 20
        c.drawString(start_x, info_y, 
                    f"Chessboard Pattern for Camera Calibration")
        c.drawString(start_x, info_y - 15, 
                    f"Inner Corners: {rows}×{cols}")
        c.drawString(start_x, info_y - 30, 
                    f"Square Size: {square_size_mm}mm")
        c.drawString(start_x, info_y - 45, 
                    f"Paper: {page_name} ({page_width/mm:.0f}×{page_height/mm:.0f}mm)")
        
        # 添加使用说明
        c.setFont("Helvetica", 10)
        instructions = [
            "打印说明 (Print Instructions):",
            "1. 使用实际尺寸打印 (Print at 100% scale, NO scaling)",
            "2. 打印后测量格子尺寸验证 (Measure square size to verify)",
            f"3. 每个格子应为 {square_size_mm}mm × {square_size_mm}mm",
            "4. 贴在平整硬板上 (Mount on rigid flat surface)",
        ]
        
        inst_y = start_y + board_height + 20
        for i, inst in enumerate(instructions):
            c.drawString(start_x, inst_y + i * 12, inst)
    
    c.save()
    print(f"✓ PDF已生成: {filename}")
    print(f"  纸张: {page_name}")
    print(f"  内角点: {rows}×{cols}")
    print(f"  格子尺寸: {square_size_mm}mm")
    print(f"  棋盘格总尺寸: {board_width/mm:.0f}×{board_height/mm:.0f}mm")


def main():
    parser = argparse.ArgumentParser(description='生成相机标定用棋盘格')
    parser.add_argument('--rows', type=int, default=7, 
                       help='内角点行数 (default: 7)')
    parser.add_argument('--cols', type=int, default=10, 
                       help='内角点列数 (default: 10)')
    parser.add_argument('--size', type=int, default=30, 
                       help='格子边长(mm) (default: 30)')
    parser.add_argument('--paper', type=str, default='A3', choices=['A3', 'A4'],
                       help='纸张大小 (default: A3)')
    parser.add_argument('--format', type=str, default='pdf', choices=['pdf', 'png'],
                       help='输出格式 (default: pdf)')
    parser.add_argument('--output', type=str, default=None,
                       help='输出文件名')
    
    args = parser.parse_args()
    
    # 推荐配置检查
    print("=" * 60)
    print("相机标定棋盘格生成器")
    print("=" * 60)
    
    # A3推荐配置
    if args.paper == 'A3':
        if args.rows == 7 and args.cols == 10 and args.size == 30:
            print("✓ 使用A3推荐配置: 7×10内角点, 30mm格子")
            print(f"  棋盘格尺寸: {(args.cols+1)*args.size}×{(args.rows+1)*args.size}mm")
        elif args.size < 25:
            print("⚠ 格子太小(<25mm)，角点检测可能不准确")
        elif (args.cols + 1) * args.size > 400 or (args.rows + 1) * args.size > 280:
            print("⚠ 棋盘格可能超出A3纸张范围")
    
    # 生成文件
    if args.output is None:
        args.output = f"chessboard_{args.rows}x{args.cols}_{args.size}mm_{args.paper}.{args.format}"
    
    if args.format == 'pdf':
        generate_chessboard_pdf(
            args.output, 
            rows=args.rows, 
            cols=args.cols,
            square_size_mm=args.size,
            paper_size=args.paper
        )
    else:
        img = generate_chessboard_image(
            rows=args.rows,
            cols=args.cols,
            square_size_mm=args.size,
            dpi=300
        )
        cv2.imwrite(args.output, img)
        print(f"✓ PNG已生成: {args.output}")
        print(f"  内角点: {args.rows}×{args.cols}")
        print(f"  分辨率: {img.shape[1]}×{img.shape[0]} (300dpi)")
    
    print("\n" + "=" * 60)
    print("下一步:")
    print("  1. 打印棋盘格（100%实际尺寸，不要缩放）")
    print("  2. 打印后用尺子测量验证格子尺寸")
    print(f"  3. 贴在平整硬板上（泡沫板/亚克力板）")
    print("  4. 运行标定: python3 calibrate_stereo.py")
    print("=" * 60)


if __name__ == '__main__':
    main()
