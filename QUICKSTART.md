# 快速入门指南

## 1. 安装系统

```bash
cd /home/plusai/workspace/DataRecording
./install.sh
```

安装过程会：
- 安装所有系统依赖
- 创建Python虚拟环境
- 安装Python包
- 配置相机权限

## 2. 连接硬件

1. **连接两颗H120相机**到USB接口
2. **连接麦克风**（用于语音识别）

## 3. 检测相机

运行相机检测工具：

```bash
./test_camera.py
```

这会显示所有可用的相机ID。记录下左右相机的ID。

## 4. 配置系统

编辑 `config.py`，设置相机ID：

```python
LEFT_CAMERA_ID = 0   # 设置为你的左相机ID
RIGHT_CAMERA_ID = 2  # 设置为你的右相机ID
```

## 5. 测试各个模块（可选）

### 测试单个相机的手部检测
```bash
./test_hand.py
```

### 测试音频录制
```bash
./test_audio.py
```

## 6. 启动完整系统

```bash
./run.sh
```

或直接运行：
```bash
source venv/bin/activate
python main.py
```

## 操作说明

启动后：
- **左右两个窗口**显示双目相机画面
- **手部关键点**自动标注
- **手指角度**实时显示
- **距离信息**显示在画面上
- **语音识别**结果显示在终端

### 快捷键

- `q` - 退出程序
- `s` - 保存当前帧和检测结果
- `c` - 启动相机标定流程

## 常见问题

### 相机无法打开

```bash
# 查看相机设备
ls -l /dev/video*

# 检查权限
sudo chmod 666 /dev/video*

# 或将用户添加到video组（需要重新登录）
sudo usermod -a -G video $USER
```

### PyAudio安装失败

```bash
sudo apt-get install portaudio19-dev python3-pyaudio
pip install pyaudio
```

### 语音识别不工作

1. 测试麦克风：
```bash
arecord -l  # 列出录音设备
arecord -d 5 test.wav  # 录制5秒测试
aplay test.wav  # 播放测试
```

2. 检查网络连接（在线语音识别需要）

3. 尝试离线语音识别：
```bash
# 下载Vosk模型
wget https://alphacephei.com/vosk/models/vosk-model-cn-0.22.zip
unzip vosk-model-cn-0.22.zip
mv vosk-model-cn-0.22 models/

# 安装Vosk
pip install vosk

# 修改main.py使用离线识别
```

## 性能优化

如果运行卡顿，可以调整 `config.py`：

```python
# 降低分辨率
CAMERA_WIDTH = 1280
CAMERA_HEIGHT = 720

# 提高检测阈值
DETECTION_CONFIDENCE = 0.7

# 减少检测手数
MAX_NUM_HANDS = 1
```

## 数据保存

按 `s` 键保存数据到 `data/` 目录：
- `left_YYYYMMDD_HHMMSS.jpg` - 左相机图像
- `right_YYYYMMDD_HHMMSS.jpg` - 右相机图像
- `detection_YYYYMMDD_HHMMSS.json` - 检测结果（JSON格式）

## 下一步

- 进行相机标定以获得准确的距离测量
- 根据需求扩展手势识别功能
- 集成到其他应用系统
