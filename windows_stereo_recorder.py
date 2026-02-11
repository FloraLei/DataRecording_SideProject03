#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Windows 上位机：双目相机预览 + 录像
- 一键启动预览
- 一键开始/停止录像（保存为并排双目视频）
"""

import os
import time
import threading
from datetime import datetime

import cv2
import numpy as np
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    from PIL import Image, ImageTk
except ImportError as exc:  # pragma: no cover
    raise SystemExit("请先安装 Pillow：pip install Pillow") from exc


def _get_default_config():
    """读取项目内配置，若不可用则返回默认值。"""
    defaults = {
        "left_id": 0,
        "right_id": 1,
        "width": 1280,
        "height": 720,
        "fps": 30,
    }
    try:
        from config import Config  # type: ignore

        defaults["left_id"] = getattr(Config, "LEFT_CAMERA_ID", defaults["left_id"])
        defaults["right_id"] = getattr(Config, "RIGHT_CAMERA_ID", defaults["right_id"])
        defaults["width"] = getattr(Config, "CAMERA_WIDTH", defaults["width"])
        defaults["height"] = getattr(Config, "CAMERA_HEIGHT", defaults["height"])
        defaults["fps"] = getattr(Config, "CAMERA_FPS", defaults["fps"])
    except Exception:
        pass

    return defaults


class StereoRecorderApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("双目相机上位机 - 预览与录像")
        self.root.geometry("1100x760")

        defaults = _get_default_config()

        self.left_id_var = tk.StringVar(value=str(defaults["left_id"]))
        self.right_id_var = tk.StringVar(value=str(defaults["right_id"]))
        self.width_var = tk.StringVar(value=str(defaults["width"]))
        self.height_var = tk.StringVar(value=str(defaults["height"]))
        self.fps_var = tk.StringVar(value=str(defaults["fps"]))
        self.output_dir_var = tk.StringVar(value=os.path.abspath("output"))
        self.filename_var = tk.StringVar(value="stereo_record")

        self.preview_width = 960
        self.preview_height = 540

        self.left_cap = None
        self.right_cap = None
        self.writer = None

        self.running = False
        self.recording = False
        self.capture_thread = None
        self.frame_lock = threading.Lock()
        self.latest_frame = None
        self.record_start_time = None

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self._update_preview()

    def _build_ui(self) -> None:
        settings_frame = ttk.LabelFrame(self.root, text="相机与保存设置")
        settings_frame.pack(fill="x", padx=12, pady=8)

        row1 = ttk.Frame(settings_frame)
        row1.pack(fill="x", padx=8, pady=4)

        ttk.Label(row1, text="左相机ID:").pack(side="left")
        ttk.Entry(row1, textvariable=self.left_id_var, width=6).pack(side="left", padx=4)

        ttk.Label(row1, text="右相机ID:").pack(side="left", padx=(12, 0))
        ttk.Entry(row1, textvariable=self.right_id_var, width=6).pack(side="left", padx=4)

        ttk.Label(row1, text="分辨率:").pack(side="left", padx=(12, 0))
        ttk.Entry(row1, textvariable=self.width_var, width=6).pack(side="left", padx=4)
        ttk.Label(row1, text="x").pack(side="left")
        ttk.Entry(row1, textvariable=self.height_var, width=6).pack(side="left", padx=4)

        ttk.Label(row1, text="FPS:").pack(side="left", padx=(12, 0))
        ttk.Entry(row1, textvariable=self.fps_var, width=6).pack(side="left", padx=4)

        row2 = ttk.Frame(settings_frame)
        row2.pack(fill="x", padx=8, pady=4)

        ttk.Label(row2, text="保存目录:").pack(side="left")
        ttk.Entry(row2, textvariable=self.output_dir_var, width=60).pack(side="left", padx=4)
        ttk.Button(row2, text="选择", command=self.choose_output_dir).pack(side="left", padx=4)

        ttk.Label(row2, text="文件名:").pack(side="left", padx=(12, 0))
        ttk.Entry(row2, textvariable=self.filename_var, width=20).pack(side="left", padx=4)

        control_frame = ttk.LabelFrame(self.root, text="控制")
        control_frame.pack(fill="x", padx=12, pady=8)

        ttk.Button(control_frame, text="启动预览", command=self.start_preview).pack(
            side="left", padx=8, pady=6
        )
        ttk.Button(control_frame, text="停止预览", command=self.stop_preview).pack(
            side="left", padx=8, pady=6
        )
        ttk.Button(control_frame, text="扫描相机", command=self.scan_cameras).pack(
            side="left", padx=8, pady=6
        )
        ttk.Button(control_frame, text="开始录像", command=self.start_recording).pack(
            side="left", padx=8, pady=6
        )
        ttk.Button(control_frame, text="停止录像", command=self.stop_recording).pack(
            side="left", padx=8, pady=6
        )

        self.status_var = tk.StringVar(value="就绪")
        ttk.Label(control_frame, textvariable=self.status_var).pack(side="left", padx=12)

        preview_frame = ttk.LabelFrame(self.root, text="实时预览")
        preview_frame.pack(fill="both", expand=True, padx=12, pady=8)

        self.preview_label = ttk.Label(preview_frame)
        self.preview_label.pack(fill="both", expand=True)

    def choose_output_dir(self) -> None:
        directory = filedialog.askdirectory()
        if directory:
            self.output_dir_var.set(directory)

    def scan_cameras(self) -> None:
        available = []
        for i in range(10):
            cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
            if not cap.isOpened():
                cap.release()
                continue

            ret, frame = cap.read()
            if ret and frame is not None:
                height, width = frame.shape[:2]
                fps = int(cap.get(cv2.CAP_PROP_FPS))
                available.append((i, width, height, fps))
            cap.release()

        if not available:
            self.status_var.set("未发现可用摄像头")
            messagebox.showwarning("扫描结果", "未发现可用摄像头")
            return

        lines = ["可用摄像头:"]
        for cam_id, width, height, fps in available:
            lines.append(f"  ID {cam_id}: {width}x{height}@{fps}fps")

        if len(available) >= 2:
            lines.append("")
            lines.append(f"建议: LEFT={available[0][0]}, RIGHT={available[1][0]}")

        self.status_var.set(f"发现 {len(available)} 个摄像头")
        messagebox.showinfo("扫描结果", "\n".join(lines))

    def _open_cameras(self) -> bool:
        try:
            left_id = int(self.left_id_var.get())
            right_id = int(self.right_id_var.get())
            width = int(self.width_var.get())
            height = int(self.height_var.get())
            fps = int(self.fps_var.get())
        except ValueError:
            messagebox.showerror("参数错误", "请确认相机ID/分辨率/FPS为整数")
            return False

        self.left_cap = cv2.VideoCapture(left_id, cv2.CAP_DSHOW)
        self.right_cap = cv2.VideoCapture(right_id, cv2.CAP_DSHOW)

        if not self.left_cap.isOpened():
            messagebox.showerror("相机错误", f"无法打开左相机 ID={left_id}")
            return False
        if not self.right_cap.isOpened():
            messagebox.showerror("相机错误", f"无法打开右相机 ID={right_id}")
            self.left_cap.release()
            self.left_cap = None
            return False

        for cap in (self.left_cap, self.right_cap):
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
            cap.set(cv2.CAP_PROP_FPS, fps)

        actual_w = int(self.left_cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_h = int(self.left_cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        actual_fps = int(self.left_cap.get(cv2.CAP_PROP_FPS))
        self.status_var.set(f"预览中 {actual_w}x{actual_h}@{actual_fps}fps")
        return True

    def _release_cameras(self) -> None:
        if self.left_cap is not None:
            self.left_cap.release()
            self.left_cap = None
        if self.right_cap is not None:
            self.right_cap.release()
            self.right_cap = None

    def _start_capture_thread(self) -> None:
        self.running = True
        self.capture_thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.capture_thread.start()

    def _capture_loop(self) -> None:
        while self.running:
            if self.left_cap is None or self.right_cap is None:
                time.sleep(0.05)
                continue

            ret_l, frame_l = self.left_cap.read()
            ret_r, frame_r = self.right_cap.read()

            if not ret_l or not ret_r:
                time.sleep(0.01)
                continue

            # 统一高度再拼接
            if frame_l.shape[0] != frame_r.shape[0]:
                target_h = min(frame_l.shape[0], frame_r.shape[0])
                frame_l = cv2.resize(frame_l, (int(frame_l.shape[1] * target_h / frame_l.shape[0]), target_h))
                frame_r = cv2.resize(frame_r, (int(frame_r.shape[1] * target_h / frame_r.shape[0]), target_h))

            combined = np.hstack((frame_l, frame_r))

            with self.frame_lock:
                self.latest_frame = combined

            if self.recording and self.writer is not None:
                self.writer.write(combined)

        self._release_cameras()

    def start_preview(self) -> None:
        if self.running:
            return
        if not self._open_cameras():
            return
        self._start_capture_thread()

    def stop_preview(self) -> None:
        if not self.running:
            return
        self.running = False
        if self.capture_thread is not None:
            self.capture_thread.join(timeout=2)
        self.capture_thread = None
        self.status_var.set("已停止预览")

    def start_recording(self) -> None:
        if not self.running:
            messagebox.showwarning("提示", "请先启动预览")
            return
        if self.recording:
            return

        output_dir = self.output_dir_var.get().strip()
        if not output_dir:
            messagebox.showerror("保存路径错误", "请设置保存目录")
            return
        os.makedirs(output_dir, exist_ok=True)

        base_name = self.filename_var.get().strip() or "stereo_record"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{base_name}_{timestamp}.mp4"
        output_path = os.path.join(output_dir, filename)

        with self.frame_lock:
            frame = self.latest_frame

        if frame is None:
            messagebox.showwarning("提示", "尚未获取到画面")
            return

        height, width = frame.shape[:2]
        try:
            fps = int(self.fps_var.get())
        except ValueError:
            fps = 30

        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        self.writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        if not self.writer.isOpened():
            self.writer = None
            messagebox.showerror("录像错误", "无法创建视频文件，请检查编码器或路径")
            return

        self.recording = True
        self.record_start_time = time.time()
        self.status_var.set(f"录像中：{output_path}")

    def stop_recording(self) -> None:
        if not self.recording:
            return
        self.recording = False
        if self.writer is not None:
            self.writer.release()
            self.writer = None
        duration = 0
        if self.record_start_time:
            duration = time.time() - self.record_start_time
        self.status_var.set(f"录像已停止（{duration:.1f}s）")

    def _update_preview(self) -> None:
        with self.frame_lock:
            frame = None if self.latest_frame is None else self.latest_frame.copy()

        if frame is not None:
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frame_resized = cv2.resize(frame_rgb, (self.preview_width, self.preview_height))
            image = Image.fromarray(frame_resized)
            photo = ImageTk.PhotoImage(image=image)
            self.preview_label.configure(image=photo)
            self.preview_label.image = photo

        self.root.after(30, self._update_preview)

    def on_close(self) -> None:
        try:
            self.stop_recording()
            self.stop_preview()
        finally:
            self.root.destroy()


def main() -> None:
    root = tk.Tk()
    app = StereoRecorderApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
