#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
主程序 - 集成腾讯智能体版本
支持语音识别 → 智能体对话 → 语音合成回复（可选）
"""

import cv2
import numpy as np
import time
import queue
import threading
from PIL import Image, ImageDraw, ImageFont
from stereo_camera import StereoCamera
from hand_detector import HandDetector
from audio_recorder import AudioRecorder
from tencent_agent import TencentAgent
from config import Config

class DataRecordingSystemWithAgent:
    """数据采集系统（集成智能体）"""
    
    def __init__(self):
        self.config = Config()
        
        # 初始化各模块
        self.stereo_camera = StereoCamera(
            left_cam_id=self.config.LEFT_CAMERA_ID,
            right_cam_id=self.config.RIGHT_CAMERA_ID,
            baseline=self.config.BASELINE,
            enable_sync=self.config.ENABLE_TIME_SYNC,
            sync_mode=self.config.SYNC_MODE
        )
        
        # 为左右相机创建独立的检测器（避免内部状态互相干扰）
        self.left_hand_detector = HandDetector(
            detection_confidence=self.config.DETECTION_CONFIDENCE,
            tracking_confidence=self.config.TRACKING_CONFIDENCE,
            max_num_hands=self.config.MAX_NUM_HANDS
        )
        self.right_hand_detector = HandDetector(
            detection_confidence=self.config.DETECTION_CONFIDENCE,
            tracking_confidence=self.config.TRACKING_CONFIDENCE,
            max_num_hands=self.config.MAX_NUM_HANDS
        )
        self.audio_recorder = AudioRecorder() if self.config.ENABLE_AUDIO else None
        
        # 初始化腾讯智能体
        self.agent = TencentAgent(
            api_key="",  # 在这里填入你的API密钥
            api_secret="",
            agent_type="hunyuan"
        )
        
        # 音频和智能体响应队列
        self.audio_text_queue = queue.Queue()
        self.agent_response_history = []  # 保存最近的对话
        self.max_display_history = 5
        
        # 加载中文字体
        self.chinese_font = self._load_chinese_font()
        
    def _load_chinese_font(self):
        """加载中文字体"""
        font_paths = [
            '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',
            '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
            '/System/Library/Fonts/PingFang.ttc'
        ]
        
        for font_path in font_paths:
            try:
                return ImageFont.truetype(font_path, 32)
            except:
                continue
        
        return ImageFont.load_default()
    
    def _put_chinese_text(self, img, text, position, color=(255, 255, 0)):
        """使用PIL在图像上绘制中文"""
        img_pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(img_pil)
        draw.text(position, text, font=self.chinese_font, fill=color)
        return cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
    
    def run(self):
        """主运行循环"""
        print("=" * 60)
        print("数据采集系统启动（集成腾讯智能体）")
        print("=" * 60)
        
        # 打开相机
        if not self.stereo_camera.open():
            print("错误: 无法打开相机")
            return
        
        # 启动录音线程
        if self.audio_recorder:
            audio_thread = threading.Thread(
                target=self.audio_recorder.start_recording,
                args=(self.audio_text_queue,))
            audio_thread.daemon = True
            audio_thread.start()
        
        print("\n系统运行中...")
        print("  - 语音识别: 说话后会显示识别文字")
        print("  - 智能体: 自动回复你的问题")
        print("  - 手部检测: 检测手部关键点和距离")
        print("  - 按 'q' 键退出")
        print("  - 按 'c' 键清除对话历史")
        print()
        
        try:
            while True:
                # 读取双目图像
                left_frame, right_frame = self.stereo_camera.read()
                
                if left_frame is None or right_frame is None:
                    continue
                
                # 手部检测（使用独立的检测器）
                left_results = self.left_hand_detector.detect(left_frame)
                
                if left_results:
                    # 绘制手部检测结果
                    self.left_hand_detector.draw_results(left_frame, left_results)
                
                # 处理语音识别结果并发送给智能体
                while not self.audio_text_queue.empty():
                    try:
                        text = self.audio_text_queue.get_nowait()
                        print(f"\n[语音识别] 用户: {text}")
                        
                        # 异步调用智能体
                        self.agent.chat_async(text)
                        
                    except queue.Empty:
                        break
                
                # 获取智能体响应
                agent_result = self.agent.get_response(timeout=0.01)
                if agent_result:
                    user_input = agent_result["user_input"]
                    response = agent_result["response"]
                    
                    print(f"[智能助手] 回复: {response}")
                    
                    # 保存到历史
                    self.agent_response_history.append({
                        "user": user_input,
                        "assistant": response,
                        "timestamp": time.time()
                    })
                    
                    # 限制历史长度
                    if len(self.agent_response_history) > self.max_display_history:
                        self.agent_response_history.pop(0)
                
                # 显示对话历史
                display_frame = self._add_conversation_display(left_frame)
                
                # 显示同步信息
                sync_info = self.stereo_camera.get_sync_info()
                if sync_info and sync_info.get("enabled") and sync_info.get("time_diff_ms") is not None:
                    info_text = f"Sync: {sync_info['time_diff_ms']:.1f}ms"
                    cv2.putText(display_frame, info_text, (10, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                
                # 调整显示大小（适配15寸屏幕）
                scale = self.config.DISPLAY_SCALE
                display_width = int(display_frame.shape[1] * scale)
                display_height = int(display_frame.shape[0] * scale)
                display_frame_resized = cv2.resize(display_frame, (display_width, display_height))
                
                # 显示图像
                cv2.imshow('AI Assistant System', display_frame_resized)
                
                # 键盘控制
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key == ord('c'):
                    self.agent.clear_history()
                    self.agent_response_history.clear()
                    print("对话历史已清除")
        
        except KeyboardInterrupt:
            print("\n中断...")
        
        finally:
            # 清理资源
            if self.audio_recorder:
                self.audio_recorder.stop()
            self.stereo_camera.release()
            cv2.destroyAllWindows()
            print("系统已关闭")
    
    def _add_conversation_display(self, frame):
        """在图像下方添加对话历史显示"""
        h, w = frame.shape[:2]
        
        # 创建对话显示区域（黑色背景）
        conversation_height = 250
        conversation_area = np.zeros((conversation_height, w, 3), dtype=np.uint8)
        
        # 显示标题
        conversation_area = self._put_chinese_text(
            conversation_area,
            "💬 智能对话",
            (10, 5),
            color=(0, 255, 255)
        )
        
        # 显示最近的对话
        y_offset = 45
        for idx, item in enumerate(self.agent_response_history[-3:]):  # 最近3条
            # 用户输入
            user_text = f"🗣️  {item['user'][:40]}"  # 限制长度
            conversation_area = self._put_chinese_text(
                conversation_area,
                user_text,
                (10, y_offset),
                color=(200, 200, 200)
            )
            y_offset += 35
            
            # 助手回复
            assistant_text = f"🤖 {item['assistant'][:40]}"
            conversation_area = self._put_chinese_text(
                conversation_area,
                assistant_text,
                (10, y_offset),
                color=(100, 255, 100)
            )
            y_offset += 40
        
        # 提示信息
        if not self.agent_response_history:
            hint_text = "💡 说话后，智能助手会自动回复..."
            conversation_area = self._put_chinese_text(
                conversation_area,
                hint_text,
                (10, 100),
                color=(150, 150, 150)
            )
        
        # 拼接图像
        combined = np.vstack([frame, conversation_area])
        return combined


def main():
    system = DataRecordingSystemWithAgent()
    system.run()


if __name__ == "__main__":
    main()
