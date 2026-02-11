#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
系统测试脚本
测试所有模块的功能
"""

import sys
import os


def test_imports():
    """测试所有必需的库是否可以导入"""
    print("\n" + "="*60)
    print("测试 Python 依赖库")
    print("="*60)
    
    required_packages = {
        'cv2': 'opencv-python',
        'numpy': 'numpy',
        'mediapipe': 'mediapipe',
        'speech_recognition': 'SpeechRecognition',
    }
    
    success = True
    
    for module, package in required_packages.items():
        try:
            __import__(module)
            print(f"✓ {package:30s} - 已安装")
        except ImportError:
            print(f"✗ {package:30s} - 未安装")
            success = False
    
    # 测试PyAudio（可能不可用）
    try:
        import pyaudio
        print(f"✓ {'PyAudio':30s} - 已安装")
    except ImportError:
        print(f"⚠ {'PyAudio':30s} - 未安装 (音频功能不可用)")
    
    return success


def test_cameras():
    """测试相机"""
    print("\n" + "="*60)
    print("测试相机设备")
    print("="*60)
    
    try:
        import cv2
        
        available_cameras = []
        for i in range(10):
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                ret, frame = cap.read()
                if ret:
                    available_cameras.append(i)
                    print(f"✓ 相机 {i} - 可用 ({frame.shape[1]}x{frame.shape[0]})")
                cap.release()
        
        if len(available_cameras) >= 2:
            print(f"\n✓ 找到 {len(available_cameras)} 个相机 - 可以使用双目功能")
            return True
        elif len(available_cameras) == 1:
            print(f"\n⚠ 只找到 1 个相机 - 双目功能不可用")
            return False
        else:
            print(f"\n✗ 未找到相机设备")
            return False
            
    except Exception as e:
        print(f"✗ 相机测试失败: {e}")
        return False


def test_mediapipe():
    """测试MediaPipe手部检测"""
    print("\n" + "="*60)
    print("测试 MediaPipe 手部检测")
    print("="*60)
    
    try:
        import mediapipe as mp
        
        mp_hands = mp.solutions.hands
        hands = mp_hands.Hands(
            static_image_mode=True,
            max_num_hands=2,
            min_detection_confidence=0.5
        )
        
        print("✓ MediaPipe 初始化成功")
        hands.close()
        return True
        
    except Exception as e:
        print(f"✗ MediaPipe 测试失败: {e}")
        return False


def test_audio():
    """测试音频设备"""
    print("\n" + "="*60)
    print("测试音频设备")
    print("="*60)
    
    try:
        import speech_recognition as sr
        
        recognizer = sr.Recognizer()
        
        # 尝试列出麦克风
        try:
            mics = sr.Microphone.list_microphone_names()
            print(f"✓ 找到 {len(mics)} 个麦克风设备")
            for i, mic in enumerate(mics[:3]):  # 只显示前3个
                print(f"  - {mic}")
        except:
            print("⚠ 无法列出麦克风设备")
        
        # 尝试初始化麦克风
        try:
            mic = sr.Microphone()
            print("✓ 麦克风初始化成功")
            return True
        except:
            print("⚠ 麦克风初始化失败")
            return False
            
    except ImportError:
        print("✗ SpeechRecognition 未安装")
        return False
    except Exception as e:
        print(f"⚠ 音频测试警告: {e}")
        return False


def test_modules():
    """测试项目模块"""
    print("\n" + "="*60)
    print("测试项目模块")
    print("="*60)
    
    modules = [
        'config',
        'stereo_camera',
        'hand_detector',
        'audio_recorder'
    ]
    
    success = True
    
    for module in modules:
        try:
            __import__(module)
            print(f"✓ {module:20s} - 可导入")
        except Exception as e:
            print(f"✗ {module:20s} - 导入失败: {e}")
            success = False
    
    return success


def main():
    """主函数"""
    print("\n" + "="*60)
    print("双目相机系统 - 完整测试")
    print("="*60)
    
    results = {
        'Python依赖': test_imports(),
        '相机设备': test_cameras(),
        'MediaPipe': test_mediapipe(),
        '音频设备': test_audio(),
        '项目模块': test_modules()
    }
    
    # 总结
    print("\n" + "="*60)
    print("测试总结")
    print("="*60)
    
    for test_name, result in results.items():
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{test_name:15s}: {status}")
    
    # 建议
    print("\n" + "="*60)
    print("建议")
    print("="*60)
    
    if all(results.values()):
        print("✓ 所有测试通过！系统可以正常运行。")
        print("\n下一步:")
        print("1. 运行 ./test_camera.py 确定相机ID")
        print("2. 修改 config.py 设置相机ID")
        print("3. 运行 ./run.sh 启动系统")
    else:
        print("⚠ 部分测试失败，请根据上述信息解决问题。")
        
        if not results['Python依赖']:
            print("\n安装缺失的依赖:")
            print("  pip install -r requirements.txt")
        
        if not results['相机设备']:
            print("\n检查相机连接:")
            print("  ls -l /dev/video*")
            print("  sudo chmod 666 /dev/video*")
        
        if not results['音频设备']:
            print("\n安装音频依赖:")
            print("  sudo apt-get install portaudio19-dev")
            print("  pip install pyaudio")
    
    print("="*60 + "\n")
    
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
