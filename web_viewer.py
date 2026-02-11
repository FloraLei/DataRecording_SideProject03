#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
实时建图 Web 查看器
用于在无 X11 环境中查看实时画面
"""

import cv2
import numpy as np
import threading
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from io import BytesIO
import os

from stereo_camera import StereoCamera
from hand_detector import HandDetector
from gripper_detector import GripperDetector
from imu_reader import IMUReader
from realtime_mapping import SimpleMapper, RealtimeMappingSystem
from config import Config

# 全局变量存储当前画面
current_frame = None
frame_lock = threading.Lock()

class FrameHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        global current_frame
        
        if self.path == '/':
            # 返回HTML页面
            html = """
            <!DOCTYPE html>
            <html>
            <head>
                <title>实时建图查看器</title>
                <style>
                    body { font-family: Arial; margin: 20px; }
                    img { max-width: 100%; border: 2px solid #333; }
                    #status { padding: 10px; background: #f0f0f0; margin: 10px 0; }
                </style>
            </head>
            <body>
                <h1>实时建图系统</h1>
                <div id="status">加载中...</div>
                <img src="/stream" alt="实时画面">
                <p>
                    <a href="/stream">刷新画面</a> |
                    快捷键：
                    <ul>
                        <li>q - 退出</li>
                        <li>s - 保存</li>
                        <li>h - 切换手部检测</li>
                        <li>g - 切换夹爪检测</li>
                    </ul>
                </p>
            </body>
            </html>
            """
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(html.encode())
        
        elif self.path == '/stream':
            # 返回当前画面为JPEG
            with frame_lock:
                if current_frame is not None:
                    _, buffer = cv2.imencode('.jpg', current_frame)
                    frame_bytes = buffer.tobytes()
                    
                    self.send_response(200)
                    self.send_header('Content-type', 'image/jpeg')
                    self.send_header('Content-length', len(frame_bytes))
                    self.end_headers()
                    self.wfile.write(frame_bytes)
                else:
                    self.send_response(503)
                    self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()
    
    def log_message(self, format, *args):
        # 不输出HTTP日志
        pass

def run_web_server(port=8888):
    """运行Web服务器"""
    server = HTTPServer(('0.0.0.0', port), FrameHandler)
    print(f"✓ Web 服务器启动在 http://localhost:{port}")
    server.serve_forever()

def main():
    global current_frame
    
    print("\n" + "=" * 60)
    print("实时建图 Web 查看器")
    print("=" * 60)
    
    # 启动Web服务器（后台线程）
    server_thread = threading.Thread(target=run_web_server, daemon=True)
    server_thread.start()
    
    # 初始化实时建图系统
    system = RealtimeMappingSystem()
    
    if not system.start():
        print("✗ 系统启动失败")
        return
    
    print("\n开始采集数据...")
    
    try:
        frame_count = 0
        while system.running:
            # 获取双目图像
            left_frame, right_frame = system.stereo_camera.read()
            
            if left_frame is None or right_frame is None:
                time.sleep(0.01)
                continue
            
            # 简单处理（为了演示）
            lh, lw = left_frame.shape[:2]
            rh, rw = right_frame.shape[:2]
            
            # 调整高度一致
            if lh != rh:
                target_h = max(lh, rh)
                if lh != target_h:
                    left_frame = cv2.resize(left_frame, (int(lw * target_h / lh), target_h))
                if rh != target_h:
                    right_frame = cv2.resize(right_frame, (int(rw * target_h / rh), target_h))
            
            # 并排显示
            combined = np.hstack([left_frame, right_frame])
            
            # 添加信息
            frame_count += 1
            cv2.putText(combined, f"Frame: {frame_count}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(combined, "Web Viewer Active", (10, 70),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            cv2.putText(combined, "Open http://localhost:8888 in browser", (10, 110),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 1)
            
            # 保存到全局变量供HTTP服务读取
            with frame_lock:
                current_frame = combined
            
            # 保存文件用于离线查看
            if frame_count % 30 == 0:
                cv2.imwrite(f"frame_{frame_count}.jpg", combined)
                print(f"[Frame {frame_count}] 已保存")
    
    except KeyboardInterrupt:
        print("\n用户中断")
    finally:
        system.stop()
        print("Web 查看器已关闭")

if __name__ == "__main__":
    main()
