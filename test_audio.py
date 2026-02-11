#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试音频录制和语音识别
"""

import queue
import time
import threading
from audio_recorder import AudioRecorder


def main():
    """主函数"""
    print("=" * 60)
    print("音频录制和语音识别测试")
    print("=" * 60)
    print("\n说话以测试语音识别...")
    print("按 Ctrl+C 退出\n")
    
    # 创建文本队列
    text_queue = queue.Queue()
    
    # 创建音频录制器
    try:
        recorder = AudioRecorder(language="zh-CN", chunk_duration=5)
    except Exception as e:
        print(f"错误: 无法初始化音频录制器 - {e}")
        print("\n可能的原因:")
        print("1. 麦克风未连接或未启用")
        print("2. PyAudio未正确安装")
        print("3. 权限问题")
        return
    
    # 启动录音线程
    audio_thread = threading.Thread(
        target=recorder.start_recording,
        args=(text_queue,)
    )
    audio_thread.daemon = True
    audio_thread.start()
    
    print("录音已启动，开始监听...\n")
    
    try:
        while True:
            # 检查识别结果
            if not text_queue.empty():
                text = text_queue.get()
                print(f"\n[识别结果] {text}")
                print(f"[时间] {time.strftime('%H:%M:%S')}")
                print("-" * 60)
            
            time.sleep(0.1)
            
    except KeyboardInterrupt:
        print("\n\n正在停止...")
        recorder.stop()
        print("测试结束")


if __name__ == "__main__":
    main()
