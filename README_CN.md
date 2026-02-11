# 双目相机手部检测与录音系统

## 🎯 项目简介

这是一个完整的双目视觉系统，集成了手部检测、角度计算、距离测量和语音识别功能。专为H120双目相机设计，可以实时处理视频流并提供多模态数据采集。

## ✨ 主要功能

1. **双目相机实时捕获** - 同时从两颗H120 USB相机获取1920x1080@30fps视频
2. **手部检测** - 使用MediaPipe AI模型检测21个手部关键点
3. **角度计算** - 实时计算各手指的弯曲角度和手掌方向
4. **距离测量** - 基于双目视差原理计算手部距离（基线10cm）
5. **语音识别** - 实时录音并转换为中文文字
6. **数据保存** - 保存图像和检测结果供后续分析

## 📦 快速安装

### 1. 一键安装（推荐）

```bash
cd /home/plusai/workspace/DataRecording
./install.sh
```

### 2. 手动安装

```bash
# 安装系统依赖
sudo apt-get update
sudo apt-get install -y python3-dev python3-pip python3-venv \
    portaudio19-dev libasound-dev ffmpeg v4l-utils

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装Python依赖
pip install -r requirements.txt
```

## 🚀 使用步骤

### 步骤1: 连接硬件
- 连接两颗H120相机到USB端口
- 连接麦克风（用于语音识别）

### 步骤2: 检测相机
```bash
./test_camera.py
```
这个工具会显示所有可用的相机ID。

### 步骤3: 配置相机ID
编辑 `config.py` 文件，设置正确的相机ID：
```python
LEFT_CAMERA_ID = 0   # 设置为你的左相机ID
RIGHT_CAMERA_ID = 2  # 设置为你的右相机ID
```

### 步骤4: 启动系统
```bash
./run.sh
```

或者手动启动：
```bash
source venv/bin/activate
python main.py
```

## 🎮 操作说明

系统启动后：
- **q** 键 - 退出程序
- **s** 键 - 保存当前帧和检测结果到 `data/` 目录
- **c** 键 - 启动相机标定流程

## 📊 显示内容

系统会实时显示：
- 左右相机的并排视频流（5M分辨率）
- 手部21个关键点和骨架
- 5根手指的弯曲角度
- 手部到相机的距离（厘米）
- 实时帧率（FPS）
- **时间同步延迟（毫秒）** - 显示左右相机同步状态
- 语音识别的文字结果（在终端显示）

## 🔧 测试工具

项目包含多个测试工具，可以单独测试各个模块：

### 完整系统测试
```bash
./test_system.py
```
测试所有依赖和硬件是否正常。

### 相机测试
```bash
./test_camera.py
```
检测所有可用相机并可以预览。

### 手部检测测试
```bash
./test_hand.py
```
使用单个相机测试手部检测功能。

### 音频测试
```bash
./test_audio.py
```
测试麦克风录音和语音识别。

## 📁 项目结构

```
DataRecording/
├── main.py                  # 主程序
├── config.py               # 配置文件
├── stereo_camera.py        # 双目相机模块
├── hand_detector.py        # 手部检测模块
├── audio_recorder.py       # 音频录制模块
├── install.sh              # 安装脚本
├── run.sh                  # 启动脚本
├── test_system.py          # 系统测试
├── test_camera.py          # 相机测试
├── test_hand.py            # 手部检测测试
├── test_audio.py           # 音频测试
├── requirements.txt        # Python依赖
├── README.md               # 英文说明
├── README_CN.md            # 中文说明（本文件）
├── QUICKSTART.md           # 快速入门
├── PROJECT_OVERVIEW.md     # 项目概览
└── config.example.py       # 配置示例
```

## ⚙️ 配置参数

在 `config.py` 中可以调整以下参数：

### 相机参数
```python
LEFT_CAMERA_ID = 0          # 左相机ID
RIGHT_CAMERA_ID = 2         # 右相机ID
CAMERA_WIDTH = 2592         # 5M分辨率宽度
CAMERA_HEIGHT = 1944        # 5M分辨率高度
CAMERA_FPS = 15             # 帧率（5M时建议15fps）
```

### 双目参数
```python
BASELINE = 10.0             # 基线距离（cm）
FOCAL_LENGTH = 1200         # 焦距（像素，5M时约1200-1500）
```

### 时间同步参数（重要！）
```python
ENABLE_TIME_SYNC = True     # 启用时间同步
SYNC_MODE = "software"      # 软件同步模式
MAX_SYNC_DELAY_MS = 5       # 最大允许延迟5ms
```

### 手部检测参数
```python
DETECTION_CONFIDENCE = 0.5  # 检测置信度
MAX_NUM_HANDS = 1           # 5M时建议检测单手
```

### 音频参数
```python
ENABLE_AUDIO = True         # 启用音频
AUDIO_LANGUAGE = "zh-CN"    # 中文识别
```

## 🔍 距离测量原理

系统使用双目立体视觉原理计算距离：

```
距离 (cm) = (基线 × 焦距) / 视差
```

其中：
- **基线**: H120双目相机的两个镜头间距（10cm）
- **焦距**: 通过相机标定获得（像素单位）
- **视差**: 左右图像中对应点的水平像素差

## 📸 相机标定

为获得准确的距离测量，建议进行相机标定：

1. 准备一个9x6的棋盘格标定板
2. 运行程序后按 **c** 键
3. 从不同角度和距离拍摄20组以上的棋盘格图像
4. 按 **q** 键完成标定
5. 系统会自动计算焦距和其他参数

## 🐛 常见问题

### 相机无法打开

**问题**: 提示"无法打开相机"

**解决方案**:
```bash
# 查看相机设备
ls -l /dev/video*

# 设置权限
sudo chmod 666 /dev/video*

# 或添加用户到video组
sudo usermod -a -G video $USER
# 需要注销重新登录
```

### 语音识别不工作

**问题**: 无法录音或识别

**解决方案**:
```bash
# 测试麦克风
arecord -l

# 测试录音
arecord -d 5 test.wav
aplay test.wav

# 检查PyAudio安装
pip install pyaudio
```

### 系统运行卡顿

**问题**: 帧率低，画面卡顿

**解决方案**:
在 `config.py` 中调整：
```python
CAMERA_WIDTH = 1280      # 降低分辨率
CAMERA_HEIGHT = 720
MAX_NUM_HANDS = 1        # 减少检测手数
ENABLE_AUDIO = False     # 关闭音频
```

### 距离测量不准确

**问题**: 显示的距离不正确

**解**进行相机标定**（按'c'键）
2. **确认BASELINE参数正确**（10cm）
3. **检查时间同步**:
   ```python
   ENABLE_TIME_SYNC = True  # 必须启用
   ```
4. **观察同步延迟**: 画面上显示的 "Sync: X.XXms" 应该 < 5ms
5. **确保两个相机都检测到手部**10cm）
3. 检查两个相机是否同时检测到手920x1080代替2592x1944
2. **减少检测手数**: 设置 `MAX_NUM_HANDS = 1`（5M时强烈建议）
3. **提高检测阈值**: 设置 `DETECTION_CONFIDENCE = 0.7`
4. **关闭音频**: 设置 `ENABLE_AUDIO = False`
5. **优化USB连接**: 使用USB 3.0直连主板
6. **调整同步参数**: 如性能不足可设置 `MAX_SYNC_DELAY_MS = 10`

### 5M分辨率推荐配置
```python
CAMERA_WIDTH = 2592
CAMERA_HEIGHT = 1944
CAMERA_FPS = 15
MAX_NUM_HANDS = 1           # 只检测单手
DETECTION_CONFIDENCE = 0.6
ENABLE_TIME_SYNC = True     # 必须启用
MAX_SYNC_DELAY_MS = 5
```

详细信息请参考: [CAMERA_SYNC.md](CAMERA_SYNC.md)

1. **降低分辨率**: 使用1280x720代替1920x1080
2. **减少检测手数**: 设置 `MAX_NUM_HANDS = 1`
3. **提高检测阈值**: 设置 `DETECTION_CONFIDENCE = 0.7`
4. **关闭音频**: 设置 `ENABLE_AUDIO = False`
5. **使用更强的GPU**: MediaPipe支持GPU加速

## 🎯 应用场景

这个系统可以用于：
- 🤖 机器人手势控制
- 🎮 体感游戏开发
- 🏥 康复训练评估
- 👋 手语识别系统
- 📊 手部运动数据采集
- 🔬 人机交互研究

## 📝 数据格式

保存的数据包括：

### 图像文件
- `left_YYYYMMDD_HHMMSS.jpg` - 左相机图像
- `right_YYYYMMDD_HHMMSS.jpg` - 右相机图像

### JSON文件
```json
{
  "timestamp": "20260111_141530",
  "left_hands": [{
    "landmarks": [...],
    "handedness": "Left",
    "angles": {
      "Thumb": 145.2,
      "Index": 178.5,
      ...
    }
  }],
  "right_hands": [...]
}
```

## 🔄 技术栈

- **OpenCV** - 视频捕获和图像处理
- **MediaPipe** - Google开发的手部检测AI模型
- **NumPy** - 数值计算和矩阵运算
- **SpeechRecognition** - 语音识别接口
- **PyAudio** - 音频录制

## 📚 文档

- [START_HERE.txt](START_HERE.txt) - 快速启动指南
- [README_CN.md](README_CN.md) - 中文完整说明（本文件）
- [README.md](README.md) - 英文完整说明
- [QUICKSTART.md](QUICKSTART.md) - 快速入门指南
- [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) - 项目技术概览
- [CAMERA_SYNC.md](CAMERA_SYNC.md) - 相机时间同步详解 ⭐重要
- [config.example.py](config.example.py) - 配置文件详解

## 🎓 技术原理

### 手部检测
使用MediaPipe Hands模型，可以检测21个3D手部关键点：
- 手腕 (1点)
- 拇指 (4点)
- 食指到小指 (各4点)

### 角度计算
使用三点间的向量夹角公式：
```python
角度 = arccos((v1 · v2) / (|v1| × |v2|))
```

### 距离测量
基于三角测量原理：
```
Z = (B × f) / d
```

## 📄 许可证

MIT License - 可自由使用和修改

## 👥 贡献

欢迎提交问题报告和改进建议！

## 📞 技术支持

遇到问题？

1. 首先运行 `./test_system.py` 检查系统状态
2. 查看文档中的常见问题部分
3. 确认硬件连接和权限设置

---

**版本**: 1.0.0  
**最后更新**: 2026-01-11  
**适用系统**: Ubuntu 18.04+
