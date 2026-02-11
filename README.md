# 双目相机手部检测与录音系统 + VIO建图

一个基于Python的实时系统，使用双目H120相机进行手部检测、角度计算、距离测量，并支持实时语音转文字。**现已集成视觉惯性里程计（VIO）功能，支持双目+IMU建图！**

## 功能特性

### 基础功能
- ✅ **双目相机捕获**：同时从两颗H120 USB相机捕获视频流
- ✅ **手部检测**：使用MediaPipe实时检测手部关键点
- ✅ **角度计算**：自动计算各手指的弯曲角度
- ✅ **距离测量**：基于双目视差原理计算手部到相机的距离
- ✅ **语音识别**：实时录音并转换为文字（支持中文）
- ✅ **实时显示**：并排显示左右相机画面和检测结果

### 🆕 VIO/SLAM功能（新增）
- ✅ **视觉惯性里程计**：双目相机 + IMU融合定位
- ✅ **实时建图**：支持ORB-SLAM3进行3D地图构建
- ✅ **IMU集成**：支持WIT系列IMU（串口连接）
- ✅ **数据同步**：相机图像与IMU数据时间同步
- ✅ **标定工具**：IMU噪声标定、相机-IMU外参标定
- ✅ **简化模式**：无需ORB-SLAM3即可运行演示

**📖 查看 [VIO_QUICKSTART.md](VIO_QUICKSTART.md) 了解详细使用方法**

## 系统要求

- Ubuntu 18.04 或更高版本
- Python 3.8+
- 两颗H120 USB相机
- 麦克风（用于语音识别）

## 安装步骤

### 1. 克隆或下载项目

```bash
cd /home/plusai/workspace/DataRecording
```

### 2. 安装系统依赖

```bash
# 安装音频相关依赖
sudo apt-get update
sudo apt-get install -y portaudio19-dev python3-pyaudio
sudo apt-get install -y libasound-dev

# 安装ffmpeg（可选，用于音频处理）
sudo apt-get install -y ffmpeg
```

### 3. 创建Python虚拟环境（推荐）

```bash
python3 -m venv venv
source venv/bin/activate
```

### 4. 安装Python依赖

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**注意**：如果PyAudio安装失败，可以尝试：
```bash
pip install pipwin
pipwin install pyaudio
```

或者使用conda：
```bash
conda install pyaudio
```

## 配置

### 1. 确定相机设备ID

连接两颗H120相机后，运行以下命令查看相机设备：

```bash
ls /dev/video*
```

通常会看到 `/dev/video0`, `/dev/video1`, `/dev/video2` 等。

你也可以使用以下Python脚本测试：

```python
import cv2
for i in range(10):
    cap = cv2.VideoCapture(i)
    if cap.isOpened():
        print(f"Camera {i} is available")
        cap.release()
```

### 2. 修改配置文件

编辑 `config.py`，设置正确的相机ID：

```python
LEFT_CAMERA_ID = 0   # 左相机设备ID
RIGHT_CAMERA_ID = 2  # 右相机设备ID
```

### 3. 相机标定（可选但推荐）

为了获得准确的距离测量，建议进行相机标定：

1. 准备一个9x6的棋盘格标定板
2. 运行程序并按'c'键进行标定
3. 从不同角度和距离捕获至少20组图像
4. 按'q'键完成标定

## 使用方法

### 基础功能 - 手部检测系统

```bash
# 启动手部检测系统
python main.py
```

**操作说明：**
- **q**：退出程序
- **s**：保存当前帧和检测结果
- **c**：启动相机标定流程

### 🆕 VIO功能 - 视觉惯性里程计

```bash
# 快速启动（推荐）
./run_vio.sh

# 或直接运行
python3 vio_test.py
```

**运行模式：**
1. **简化演示模式**（立即可用）
   - 实时双目特征匹配
   - IMU数据显示
   - 无需额外安装

2. **完整SLAM模式**（需安装ORB-SLAM3）
   - 3D地图构建
   - 实时轨迹估计
   - 闭环检测

**详细说明见：** [VIO_QUICKSTART.md](VIO_QUICKSTART.md)

### 显示信息

**手部检测系统：**
- 左右相机的实时画面
- 手部关键点和骨架
- 各手指的弯曲角度
- 手部到相机的距离（厘米）
- 实时FPS
- 语音识别的文字结果（在终端显示）

**VIO系统：**
- 双目特征匹配可视化
- ORB特征点数量
- IMU采样率和数据
- 系统帧率
- （完整模式）3D轨迹和地图

## 项目结构

```
DataRecording/
├── main.py                     # 主程序入口（手部检测）
├── config.py                   # 配置文件
├── stereo_camera.py            # 双目相机模块
├── hand_detector.py            # 手部检测模块
├── audio_recorder.py           # 音频录制和语音识别模块
├── imu_reader.py               # IMU数据读取（支持WIT协议）
│
├── 🆕 VIO相关文件
├── vio_test.py                 # VIO主程序
├── camera_imu_calibration.py   # 相机-IMU标定工具
├── test_imu.py                 # IMU测试工具
├── run_vio.sh                  # VIO启动脚本
├── VIO_QUICKSTART.md           # VIO快速入门
├── VIO_INTEGRATION_SUMMARY.md  # VIO集成总结
│
├── config/
│   └── stereo_imu.yaml         # ORB-SLAM3配置文件
│
├── 其他指南文档
├── VIO_GUIDE.md                # VIO完整实施指南
├── CAMERA_SYNC.md              # 相机同步指南
├── CALIBRATION_GUIDE.md        # 标定指南
├── requirements.txt       # Python依赖
├── README.md             # 说明文档
└── data/                 # 保存的数据目录（自动创建）
    ├── left_*.jpg        # 左相机图像
    ├── right_*.jpg       # 右相机图像
    └── detection_*.json  # 检测结果
```

## 技术细节

### 双目距离测量原理

距离计算公式：
```
Z = (B × f) / d
```
其中：
- Z：目标到相机的距离
- B：基线距离（10cm）
- f：焦距（像素，通过标定获得）
- d：视差（左右图像中对应点的水平像素差）

### 手部角度计算

使用MediaPipe检测21个手部关键点，然后计算：
- 各手指关节的弯曲角度
- 手掌平面的方向角度
- 可判断握拳、张开手掌等手势

### 语音识别

支持两种模式：
1. **在线识别**（默认）：使用Google Speech Recognition
2. **离线识别**：使用Vosk（需要下载语言模型）

## 常见问题

### 1. 无法打开相机

- 检查相机是否正确连接
- 确认设备ID是否正确
- 检查相机权限：`sudo chmod 666 /dev/video*`
- 关闭其他可能占用相机的程序

### 2. 语音识别不工作

- 检查麦克风是否正常工作：`arecord -l`
- 测试录音：`arecord -d 5 test.wav`
- 确保网络连接正常（在线识别需要网络）
- 检查语音识别语言设置

### 3. 距离测量不准确

- 进行相机标定以获得准确的焦距
- 确保两个相机的基线距离准确（10cm）
- 检查相机同步性
- 确保手部在两个相机中都能被检测到

### 4. PyAudio安装失败

Ubuntu上安装PyAudio：
```bash
sudo apt-get install portaudio19-dev
pip install pyaudio
```

### 5. MediaPipe性能问题

- 降低相机分辨率
- 减少检测的手的数量（max_num_hands）
- 使用GPU加速（如果可用）

## 性能优化

- 调整相机分辨率：在 `config.py` 中修改 `CAMERA_WIDTH` 和 `CAMERA_HEIGHT`
- 调整检测置信度：提高 `DETECTION_CONFIDENCE` 可以减少误检但可能降低检测率
- 多线程处理：已实现音频录制的多线程处理

## 扩展功能

可以基于此系统扩展：
- 手势识别和控制
- 数据记录和回放
- 3D手部重建
- 与机器人系统集成
- 实时数据传输

## 许可证

MIT License

## 作者

DataRecording System

## 更新日志

- v1.0.0 (2026-01-11)
  - 初始版本
  - 支持双目相机捕获
  - 手部检测和角度计算
  - 距离测量
  - 语音识别

## 联系方式

如有问题或建议，请提交Issue。
