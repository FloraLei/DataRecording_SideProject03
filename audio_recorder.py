#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
音频录制和语音识别模块
"""

import threading
import queue
import time
import speech_recognition as sr


class AudioRecorder:
    """音频录制和语音识别类"""
    
    def __init__(self, language="zh-CN", chunk_duration=5):
        """
        初始化音频录制器
        
        Args:
            language: 语音识别语言
            chunk_duration: 音频块时长（秒）
        """
        self.language = language
        self.chunk_duration = chunk_duration
        self.running = False
        
        # 初始化语音识别器
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        
        # 调整环境噪音
        print("正在校准麦克风，请保持安静...")
        with self.microphone as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=1)
        print("麦克风校准完成")
        
    def start_recording(self, text_queue):
        """
        开始录音和语音识别
        
        Args:
            text_queue: 用于传递识别文字的队列
        """
        self.running = True
        print("开始录音和语音识别...")
        
        while self.running:
            try:
                with self.microphone as source:
                    # 录音
                    print("监听中...")
                    audio = self.recognizer.listen(source, timeout=self.chunk_duration, phrase_time_limit=self.chunk_duration)
                    
                    # 语音识别
                    try:
                        # 使用Google Speech Recognition
                        text = self.recognizer.recognize_google(audio, language=self.language)
                        
                        if text:
                            # 将识别的文字放入队列传给主程序
                            text_queue.put(text)
                            
                    except sr.UnknownValueError:
                        # 无法识别语音
                        pass
                    except sr.RequestError as e:
                        print(f"语音识别服务错误: {e}")
                        
            except sr.WaitTimeoutError:
                # 超时，继续监听
                continue
            except Exception as e:
                print(f"录音错误: {e}")
                time.sleep(1)
    
    def stop(self):
        """停止录音"""
        self.running = False
        print("录音已停止")


class AudioRecorderOffline:
    """
    离线语音识别版本（使用Vosk或其他离线引擎）
    需要安装: pip install vosk
    """
    
    def __init__(self, language="zh-CN", model_path=None):
        """
        初始化离线音频录制器
        
        Args:
            language: 语音识别语言
            model_path: 离线模型路径
        """
        self.language = language
        self.running = False
        
        try:
            import vosk
            import pyaudio
            
            # 加载模型
            if model_path is None:
                print("警告：未指定Vosk模型路径")
                print("请从 https://alphacephei.com/vosk/models 下载模型")
                model_path = "models/vosk-model-cn-0.22"
            
            self.model = vosk.Model(model_path)
            self.recognizer = vosk.KaldiRecognizer(self.model, 16000)
            
            # 初始化音频
            self.audio = pyaudio.PyAudio()
            self.stream = self.audio.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=16000,
                input=True,
                frames_per_buffer=8000
            )
            
            self.available = True
            print("离线语音识别初始化成功")
            
        except ImportError:
            print("警告：Vosk未安装，离线语音识别不可用")
            self.available = False
        except Exception as e:
            print(f"离线语音识别初始化失败: {e}")
            self.available = False
    
    def start_recording(self, text_queue):
        """
        开始录音和语音识别
        
        Args:
            text_queue: 用于传递识别文字的队列
        """
        if not self.available:
            print("离线语音识别不可用")
            return
        
        self.running = True
        print("开始录音和离线语音识别...")
        
        import json
        
        while self.running:
            try:
                data = self.stream.read(4000, exception_on_overflow=False)
                
                if self.recognizer.AcceptWaveform(data):
                    result = json.loads(self.recognizer.Result())
                    text = result.get('text', '')
                    
                    if text:
                        text_queue.put(text)
                        print(f"[语音识别] {text}")
                else:
                    # 部分结果
                    partial = json.loads(self.recognizer.PartialResult())
                    # print(f"[部分识别] {partial.get('partial', '')}")
                    
            except Exception as e:
                print(f"录音错误: {e}")
                time.sleep(0.1)
    
    def stop(self):
        """停止录音"""
        self.running = False
        
        if self.available:
            try:
                self.stream.stop_stream()
                self.stream.close()
                self.audio.terminate()
            except:
                pass
        
        print("录音已停止")
