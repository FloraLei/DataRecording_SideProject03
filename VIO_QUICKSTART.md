# VIO (Visual-Inertial Odometry) 使用指南

## 概述

本项目已集成双目视觉惯性里程计（VIO）功能，可以使用双目摄像头和IMU实现**实时定位和建图**。

## 硬件要求

✅ **已支持的硬件：**
- 双目相机：2x H120 USB摄像头（1280x720@5fps）
- IMU传感器：WIT系列IMU（通过串口连接，/dev/ttyUSB0）

## 快速开始

### 1. 硬件连接

```bash
# 1. 连接双目相机（USB）
左相机 → USB口 → /dev/video0
右相机 → USB口 → /dev/video6

# 2. 连接IMU（USB串口）
IMU → USB转串口 → /dev/ttyUSB0
```

### 2. 设置串口权限（首次使用）

```bash
# 添加用户到dialout组
sudo usermod -aG dialout $USER

# 重新登录后生效，或临时设置权限
sudo chmod 666 /dev/ttyUSB0
```

### 3. 运行VIO测试

```bash
# 方式1：使用启动脚本（推荐）
./run_vio.sh

# 方式2：直接运行Python程序
source venv/bin/activate
python3 vio_test.py
```

## 使用模式

### 模式1：简化演示模式（无需ORB-SLAM3）

**特点：**
- ✅ 快速启动，无需额外安装
- ✅ 实时显示双目特征匹配
- ✅ 可视化IMU数据
- ❌ 不生成完整地图

**使用：**
```bash
./run_vio.sh
# 选择: 1) VIO测试 (简化模式)
```

**按键操作：**
- `s` - 保存当前帧
- `r` - 重置轨迹
- `q` - 退出

### 模式2：完整SLAM模式（需要ORB-SLAM3）

**特点：**
- ✅ 完整的视觉SLAM功能
- ✅ 生成3D地图
- ✅ 闭环检测和全局优化
- ⚠️ 需要安装ORB-SLAM3

**安装ORB-SLAM3：**
```bash
./install_orbslam3.sh
```

**下载词汇表文件：**
```bash
# 从ORB-SLAM3项目下载（约500MB）
wget https://github.com/UZ-SLAMLab/ORB_SLAM3/raw/master/Vocabulary/ORBvoc.txt
```

**使用：**
```bash
./run_vio.sh
# 选择: 2) VIO测试 (完整SLAM)
```

## 标定流程

### Step 1: IMU噪声标定（必需）

**目的：** 获取IMU噪声参数，用于ORB-SLAM3配置

**步骤：**
```bash
# 1. 运行标定程序
./run_vio.sh
# 选择: 3) IMU噪声标定

# 2. 按提示操作
#    - 将IMU放置在平稳表面
#    - 保持完全静止
#    - 采集600秒（10分钟）

# 3. 标定完成后，参数自动保存到:
#    config/imu_noise_calibration.json
#    config/imu_params.yaml
```

**输出参数：**
- `IMU.NoiseGyro` - 陀螺仪噪声密度
- `IMU.NoiseAcc` - 加速度计噪声密度
- `IMU.GyroWalk` - 陀螺仪随机游走
- `IMU.AccWalk` - 加速度计随机游走

### Step 2: 双目相机标定（必需）

**使用OpenCV标定工具：**
```bash
# 打印标定板（9x6棋盘格，25mm方格）
# 然后运行相机标定程序

source venv/bin/activate
python3 test_camera.py
# 选择双目标定模式
```

**输出参数：**
- 左/右相机内参矩阵
- 畸变系数
- 双目外参（R, t）

### Step 3: 相机-IMU外参标定（可选）

**方法1：手动测量（简单）**
- 测量IMU相对于左相机的位置和姿态
- 手动填写到 `config/stereo_imu.yaml` 中的 `IMU.T_b_c1`

**方法2：使用Kalibr工具（精确）**
```bash
# 安装Kalibr
# https://github.com/ethz-asl/kalibr

# 采集标定数据
rosbag record /cam0/image_raw /cam1/image_raw /imu0

# 运行标定
kalibr_calibrate_imu_camera \
  --bag calibration.bag \
  --cam camchain.yaml \
  --imu imu.yaml \
  --target april_6x6.yaml
```

## 配置文件说明

### config/stereo_imu.yaml

ORB-SLAM3的主配置文件，包含：

```yaml
# 相机参数
Camera1.fx: 800.0      # 左相机焦距x (需要标定)
Camera1.fy: 800.0      # 左相机焦距y
Camera1.cx: 640.0      # 光心x
Camera1.cy: 360.0      # 光心y
Camera.baseline: 0.1   # 基线距离 (米)

# IMU噪声参数（从标定获得）
IMU.NoiseGyro: 0.01    # rad/s/√Hz
IMU.NoiseAcc: 0.1      # m/s²/√Hz
IMU.Frequency: 100.0   # Hz

# 相机-IMU外参
IMU.T_b_c1:            # 4x4变换矩阵
  [...]
```

**⚠️ 重要：使用前请替换为实际标定值！**

## 测试程序

### 测试IMU连接
```bash
./run_vio.sh
# 选择: 4) 测试IMU连接

# 或直接运行
python3 test_imu.py /dev/ttyUSB0 9600
```

### 测试相机
```bash
./run_vio.sh
# 选择: 5) 测试相机

# 或直接运行
python3 test_camera.py
```

## 数据录制

VIO系统可以保存数据用于离线处理：

```bash
# 启动时选择保存数据
python3 vio_test.py
# 提示: 是否保存数据? [y/N]: y

# 数据保存位置
data/vio_data_YYYYMMDD_HHMMSS/
  ├── images_left/      # 左相机图像
  ├── images_right/     # 右相机图像
  ├── imu_data.txt      # IMU数据
  └── timestamps.txt    # 时间戳
```

## 性能优化

### 提高帧率
```python
# config.py
CAMERA_WIDTH = 640      # 降低分辨率
CAMERA_HEIGHT = 480
CAMERA_FPS = 15         # 提高帧率
```

### 降低延迟
```python
# config.py
MAX_SYNC_DELAY_MS = 20  # 减小同步延迟容忍度
```

### 减少特征点
```yaml
# config/stereo_imu.yaml
ORBextractor.nFeatures: 500  # 减少特征点数量
```

## 故障排查

### IMU无数据
```bash
# 1. 检查设备
ls -l /dev/ttyUSB*

# 2. 检查权限
sudo chmod 666 /dev/ttyUSB0

# 3. 测试连接
python3 test_imu.py

# 4. 检查波特率（WIT IMU默认9600）
```

### 相机打不开
```bash
# 1. 检查设备
ls -l /dev/video*

# 2. 查看相机信息
v4l2-ctl --list-devices

# 3. 测试相机
python3 test_camera.py
```

### 特征匹配太少
- 检查光照条件（避免强光/暗光）
- 增加特征点数量：`ORBextractor.nFeatures`
- 降低FAST阈值：`ORBextractor.minThFAST`

### 系统运行慢
- 降低相机分辨率
- 减少特征点数量
- 关闭可视化
- 使用更强的CPU

## 预期效果

### 简化模式
- 实时显示双目特征匹配（50-200个匹配点）
- 帧率：5-15 FPS（取决于硬件）
- IMU数据采样：50-200 Hz

### 完整SLAM模式
- 实时3D轨迹
- 稀疏点云地图
- 关键帧可视化
- 定位精度：<1% 相对误差

## 技术细节

### 坐标系定义
- **相机坐标系：** X右，Y下，Z前（OpenCV标准）
- **IMU坐标系：** X前，Y左，Z上（常见定义）
- **世界坐标系：** Z上，X-Y水平

### 时间同步
- 软件时间戳同步（精度约1-5ms）
- 相机帧和IMU测量对齐
- 使用系统时间 `time.time()`

### IMU预积分
- ORB-SLAM3使用预积分方法
- 相机两帧之间的IMU测量预积分
- 用于初始位姿估计和优化

## 参考资料

- [ORB-SLAM3 论文](https://arxiv.org/abs/2007.11898)
- [VINS-Fusion](https://github.com/HKUST-Aerial-Robotics/VINS-Fusion)
- [Kalibr 标定工具](https://github.com/ethz-asl/kalibr)
- [VIO_GUIDE.md](VIO_GUIDE.md) - 完整实施指南

## 获取帮助

遇到问题？
1. 查看 [VIO_GUIDE.md](VIO_GUIDE.md)
2. 运行测试程序确认硬件正常
3. 检查配置文件是否正确
4. 查看日志输出

---

**版本：** 1.0  
**更新时间：** 2025-01-17
