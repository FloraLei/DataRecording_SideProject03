# 双目相机系统 - 项目总览

## 📋 项目文件说明

### 核心模块
- **main.py** - 主程序入口，整合所有功能
- **stereo_camera.py** - 双目相机模块，处理相机捕获和距离计算
- **hand_detector.py** - 手部检测模块，使用MediaPipe检测手部和计算角度
- **audio_recorder.py** - 音频录制和语音识别模块
- **config.py** - 配置文件，包含所有可调参数

### 测试工具
- **test_camera.py** - 相机检测工具，查找可用相机并预览
- **test_hand.py** - 手部检测测试，测试单相机手部检测功能
- **test_audio.py** - 音频测试，测试语音识别功能

### 脚本
- **install.sh** - 自动安装脚本，安装所有依赖
- **run.sh** - 启动脚本，快速启动系统

### 文档
- **README.md** - 完整说明文档
- **QUICKSTART.md** - 快速入门指南
- **requirements.txt** - Python依赖列表

## 🚀 快速开始

```bash
# 1. 安装依赖
./install.sh

# 2. 连接两颗H120相机和麦克风

# 3. 检测相机
./test_camera.py

# 4. 配置相机ID（编辑config.py）

# 5. 启动系统
./run.sh
```

## 💡 功能特性

### 1. 双目相机捕获
- 同时从两个USB相机捕获1920x1080@30fps视频流
- 实时并排显示左右相机画面
- 支持相机标定功能

### 2. 手部检测
- 使用MediaPipe检测21个手部关键点
- 实时绘制手部骨架和关键点
- 识别左右手
- 支持同时检测多只手

### 3. 角度计算
- 自动计算5根手指的弯曲角度
- 计算手掌平面方向
- 可扩展手势识别（握拳、张开等）

### 4. 距离测量
- 基于双目视差原理计算距离
- 使用公式：Z = (基线 × 焦距) / 视差
- 实时显示手部到相机的距离

### 5. 语音识别
- 实时录音并转换为文字
- 支持在线识别（Google Speech Recognition）
- 支持离线识别（Vosk，需要下载模型）
- 默认支持中文，可配置其他语言

### 6. 数据保存
- 保存左右相机图像
- 保存手部检测结果（JSON格式）
- 包含时间戳和完整检测信息

## 📊 系统架构

```
┌─────────────────────────────────────────────────┐
│              主程序 (main.py)                    │
└────────┬─────────────┬─────────────┬────────────┘
         │             │             │
    ┌────▼────┐   ┌────▼────┐   ┌────▼────┐
    │ 双目相机 │   │ 手部检测 │   │ 音频录制 │
    │ 模块    │   │ 模块    │   │ 模块    │
    └────┬────┘   └────┬────┘   └────┬────┘
         │             │             │
    ┌────▼────┐   ┌────▼────┐   ┌────▼────┐
    │左右相机  │   │MediaPipe│   │Google   │
    │视频流   │   │手部检测  │   │语音识别  │
    └─────────┘   └─────────┘   └─────────┘
```

## ⚙️ 配置参数

在 `config.py` 中可调整的参数：

### 相机参数
```python
LEFT_CAMERA_ID = 0       # 左相机设备ID
RIGHT_CAMERA_ID = 2      # 右相机设备ID
CAMERA_WIDTH = 1920      # 分辨率宽度
CAMERA_HEIGHT = 1080     # 分辨率高度
CAMERA_FPS = 30          # 帧率
```

### 双目参数
```python
BASELINE = 10.0          # 基线距离（cm）
FOCAL_LENGTH = 800       # 焦距（像素）
```

### 检测参数
```python
DETECTION_CONFIDENCE = 0.5   # 检测置信度
TRACKING_CONFIDENCE = 0.5    # 跟踪置信度
MAX_NUM_HANDS = 2            # 最多检测手数
```

### 音频参数
```python
ENABLE_AUDIO = True          # 启用音频
AUDIO_LANGUAGE = "zh-CN"     # 识别语言
AUDIO_CHUNK_DURATION = 5     # 音频块时长
```

## 🔧 依赖项

### 系统依赖
- Python 3.8+
- portaudio19-dev
- libasound-dev
- ffmpeg
- v4l-utils

### Python依赖
- opencv-python (图像处理)
- mediapipe (手部检测)
- numpy (数值计算)
- SpeechRecognition (语音识别)
- PyAudio (音频录制)

## 📸 相机标定

为了获得准确的距离测量，建议进行相机标定：

1. 准备9x6棋盘格标定板
2. 运行程序并按'c'键
3. 从不同角度捕获20+组图像
4. 系统会计算焦距等参数

标定公式：
```
distance (cm) = (baseline × focal_length) / disparity
```

## 🎯 应用场景

- 手势控制系统
- 虚拟现实/增强现实
- 机器人交互
- 3D手部建模
- 手语识别
- 康复训练评估

## 🐛 故障排除

### 相机问题
```bash
# 检查设备
ls -l /dev/video*

# 设置权限
sudo chmod 666 /dev/video*

# 测试相机
./test_camera.py
```

### 音频问题
```bash
# 列出设备
arecord -l

# 测试录音
arecord -d 5 test.wav && aplay test.wav
```

### 性能问题
- 降低分辨率
- 减少检测手数
- 提高检测阈值
- 关闭音频功能

## 📝 数据格式

保存的JSON数据格式：
```json
{
  "timestamp": "20260111_141530",
  "left_hands": [
    {
      "landmarks": [...],
      "handedness": "Left",
      "handedness_score": 0.98,
      "angles": {
        "Thumb": 145.2,
        "Index": 178.5,
        ...
      }
    }
  ],
  "right_hands": [...]
}
```

## 🔄 未来扩展

- [ ] 完整的立体相机标定流程
- [ ] 3D手部姿态重建
- [ ] 手势识别和分类
- [ ] 视频录制功能
- [ ] 数据可视化和分析
- [ ] ROS集成
- [ ] 网络流传输

## 📞 技术支持

遇到问题？

1. 查看 README.md 完整文档
2. 查看 QUICKSTART.md 快速指南
3. 运行测试工具排查问题
4. 检查系统依赖和权限

## 📄 许可证

MIT License

---

**最后更新**: 2026-01-11
**版本**: 1.0.0
