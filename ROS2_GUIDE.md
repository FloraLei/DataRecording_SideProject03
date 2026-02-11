# ROS 2 数据采集和Rosbag录制

## 快速开始

### 1. 安装ROS 2 Jazzy (首次使用)

```bash
chmod +x install_ros2.sh
./install_ros2.sh
```

安装完成后，将ROS 2添加到环境变量：
```bash
echo 'source /opt/ros/jazzy/setup.bash' >> ~/.bashrc
source ~/.bashrc
```

### 2. 录制数据到Rosbag

```bash
chmod +x record_rosbag.sh
./record_rosbag.sh
```

这将启动ROS 2节点并自动开始录制rosbag。

### 3. 停止录制

按 `Ctrl+C` 停止录制。Rosbag文件将保存在当前目录，格式为 `rosbag2_YYYYMMDD_HHMMSS/`

## 数据话题说明

录制的rosbag包含以下话题：

| 话题名称 | 消息类型 | 说明 |
|---------|---------|------|
| `/camera/left/image_raw/compressed` | sensor_msgs/CompressedImage | 左相机压缩图像 (JPEG) |
| `/camera/right/image_raw/compressed` | sensor_msgs/CompressedImage | 右相机压缩图像 (JPEG) |
| `/speech/text` | std_msgs/String | 语音识别文字 |

## 播放Rosbag

### 查看rosbag信息

```bash
ros2 bag info rosbag2_YYYYMMDD_HHMMSS
```

### 播放rosbag

```bash
ros2 bag play rosbag2_YYYYMMDD_HHMMSS
```

### 播放并可视化图像

终端1 - 播放rosbag：
```bash
ros2 bag play rosbag2_YYYYMMDD_HHMMSS
```

终端2 - 查看图像：
```bash
# 左相机
ros2 run image_view image_view --ros-args --remap image:=/camera/left/image_raw/compressed

# 或右相机
ros2 run image_view image_view --ros-args --remap image:=/camera/right/image_raw/compressed
```

### 监听语音识别文字

```bash
ros2 topic echo /speech/text
```

## 高级配置

### 修改图像压缩质量

编辑 `ros2_recorder.py`，修改节点参数：

```python
self.declare_parameter('image_quality', 90)  # 90 = 高质量，50 = 低质量
```

### 使用未压缩图像

编辑 `ros2_recorder.py`，修改节点参数：

```python
self.declare_parameter('use_compressed', False)  # 使用未压缩图像
```

注意：未压缩图像会占用大量磁盘空间！

### 录制特定话题

只录制左相机和语音：
```bash
ros2 bag record /camera/left/image_raw/compressed /speech/text
```

## 故障排除

### 问题：找不到cv_bridge模块

```bash
sudo apt install ros-jazzy-cv-bridge ros-jazzy-vision-opencv
```

### 问题：相机无法打开

确保相机未被其他程序占用：
```bash
pkill -f "python main.py"
pkill -f "python3 ros2_recorder.py"
```

### 问题：rosdep初始化失败

如果已经初始化过rosdep，跳过 `sudo rosdep init` 步骤，只运行：
```bash
rosdep update
```

## 与原有系统的区别

| 特性 | 原有系统 (main.py) | ROS 2系统 (ros2_recorder.py) |
|-----|-------------------|----------------------------|
| 显示界面 | ✅ 实时显示窗口 | ❌ 无界面（后台录制） |
| 手部检测可视化 | ✅ 显示关键点和角度 | ❌ 仅录制原始图像 |
| 数据保存 | ❌ 需手动按's'保存帧 | ✅ 自动录制所有数据 |
| 数据格式 | 图片文件 + JSON | Rosbag (标准ROS格式) |
| 时间同步 | ✅ 软件同步 | ✅ ROS时间戳同步 |

## 推荐工作流程

1. **开发和调试**: 使用 `./run.sh` (main.py)
   - 实时可视化
   - 调整参数
   - 测试手部检测

2. **数据采集**: 使用 `./record_rosbag.sh` (ros2_recorder.py)
   - 长时间录制
   - 标准化数据格式
   - 便于后期处理

## 数据后处理

### 导出图像序列

```python
import rosbag2_py
from cv_bridge import CvBridge
import cv2

# 读取rosbag并导出图像
# 代码示例...
```

### 与其他ROS工具集成

- **RViz2**: 3D可视化
- **rqt**: 图形化工具集
- **rosbag2**: 数据处理工具链
