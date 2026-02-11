# 相机-IMU联合标定指南

## 概述

在使用VIO/VSLAM系统之前，必须进行相机和IMU之间的精确标定，获取：
1. **相机内参** (Camera Intrinsics): 焦距、主点、畸变参数
2. **IMU内参** (IMU Intrinsics): 加速度计和陀螺仪的噪声、偏置参数
3. **相机-IMU外参** (Camera-IMU Extrinsics): 相机与IMU之间的相对位姿（旋转、平移）
4. **时间偏移** (Time Offset): 相机与IMU时间戳的偏移

## 推荐工具

### Kalibr (推荐)
开源的相机-IMU标定工具，支持多相机和IMU联合标定。

**安装:**
```bash
# 安装依赖
sudo apt-get install python3-catkin-tools python3-osrf-pycommon

# 克隆Kalibr仓库
cd ~/workspace
git clone https://github.com/ethz-asl/kalibr.git
cd kalibr

# 构建
catkin build -DCMAKE_BUILD_TYPE=Release -j4
source devel/setup.bash
```

## 标定步骤

### 步骤1: 准备标定板

**打印Aprilgrid标定板:**
1. 下载标定板PDF: https://github.com/ethz-asl/kalibr/wiki/downloads
2. 推荐尺寸: A3纸，6x6个AprilTag，每个标签50mm
3. 打印后贴在刚性平板上（如铝板、玻璃）

**创建标定板配置文件 `april_6x6.yaml`:**
```yaml
target_type: 'aprilgrid'
tagCols: 6       # 列数
tagRows: 6       # 行数  
tagSize: 0.050   # 标签边长 (米)
tagSpacing: 0.3  # 标签间距相对于边长的比例
```

### 步骤2: 采集标定数据

**录制rosbag数据（约60-90秒）:**

```bash
# 启动数据采集节点（带IMU支持）
source /opt/ros/jazzy/setup.bash
source venv/bin/activate

# 启动录制，确保enable_imu=True
ros2 run DataRecording ros2_recorder.py --ros-args \
    -p enable_imu:=True \
    -p imu_port:=/dev/ttyUSB0 \
    -p imu_baudrate:=115200

# 在另一个终端开始录制
ros2 bag record -o calibration_data \
    /camera/left/image_raw/compressed \
    /camera/right/image_raw/compressed \
    /imu/data
```

**录制要求:**
- 以不同角度、距离拍摄标定板（约50-100张图像）
- 缓慢移动，避免运动模糊
- 覆盖整个图像区域
- 包含旋转和平移运动
- 保持标定板完整可见
- IMU必须经历充分的激励（旋转和加速度）

### 步骤3: 创建配置文件

**相机配置 `camchain.yaml` (初始值):**
```yaml
cam0:
  camera_model: pinhole
  distortion_model: radtan
  intrinsics: [1200.0, 1200.0, 1296.0, 972.0]  # fx, fy, cx, cy
  distortion_coeffs: [0.0, 0.0, 0.0, 0.0]
  resolution: [2592, 1944]
  rostopic: /camera/left/image_raw/compressed
  timeshift_cam_imu: 0.0

cam1:
  camera_model: pinhole
  distortion_model: radtan
  intrinsics: [1200.0, 1200.0, 1296.0, 972.0]
  distortion_coeffs: [0.0, 0.0, 0.0, 0.0]
  resolution: [2592, 1944]
  rostopic: /camera/right/image_raw/compressed
  timeshift_cam_imu: 0.0
```

**IMU配置 `imu.yaml`:**
```yaml
imu0:
  rostopic: /imu/data
  update_rate: 200.0  # IMU采样率 (Hz)
  
  # 加速度计噪声参数（需根据IMU数据手册填写）
  accelerometer_noise_density: 2.0e-3   # [m/s^2/sqrt(Hz)]
  accelerometer_random_walk: 3.0e-3     # [m/s^3/sqrt(Hz)]
  
  # 陀螺仪噪声参数
  gyroscope_noise_density: 1.6e-4       # [rad/s/sqrt(Hz)]
  gyroscope_random_walk: 1.9e-5         # [rad/s^2/sqrt(Hz)]
```

**常见IMU芯片参数参考:**

| IMU型号 | Accel Noise | Accel Walk | Gyro Noise | Gyro Walk |
|---------|-------------|------------|------------|-----------|
| MPU6050 | 2.0e-3 | 3.0e-3 | 1.6e-4 | 1.9e-5 |
| BMI088  | 1.5e-3 | 2.0e-3 | 1.2e-4 | 1.5e-5 |
| ICM20948| 2.5e-3 | 3.5e-3 | 2.0e-4 | 2.5e-5 |

### 步骤4: 执行标定

**仅相机标定（获取内参和外参）:**
```bash
kalibr_calibrate_cameras \
    --bag calibration_data.db3 \
    --topics /camera/left/image_raw/compressed /camera/right/image_raw/compressed \
    --models pinhole-radtan pinhole-radtan \
    --target april_6x6.yaml
```

**相机-IMU联合标定:**
```bash
kalibr_calibrate_imu_camera \
    --bag calibration_data.db3 \
    --cam camchain.yaml \
    --imu imu.yaml \
    --target april_6x6.yaml \
    --bag-from-to 5 65  # 跳过前5秒，使用5-65秒数据
```

### 步骤5: 分析结果

标定完成后会生成以下文件：
- `camchain-imucam.yaml`: 相机和IMU的标定结果
- `results-imucam.txt`: 详细的标定报告
- `report-imucam-*.pdf`: 可视化报告

**检查标定质量:**
1. **重投影误差** < 1.0 像素（越小越好）
2. **IMU误差图** 应该平滑，无明显跳变
3. **相机-IMU外参** 的旋转和平移应该合理
4. **时间偏移** 通常在 ±50ms 范围内

**标定结果示例 `camchain-imucam.yaml`:**
```yaml
cam0:
  T_cam_imu:  # 从IMU到cam0的变换矩阵
  - [0.9999, -0.0050, 0.0087, 0.025]
  - [0.0051, 0.9999, -0.0089, -0.015]
  - [-0.0087, 0.0089, 0.9999, 0.003]
  - [0.0, 0.0, 0.0, 1.0]
  cam_overlaps: [1]
  camera_model: pinhole
  distortion_coeffs: [-0.1234, 0.0567, -0.0012, 0.0008]
  distortion_model: radtan
  intrinsics: [1205.6, 1204.8, 1298.3, 975.2]
  resolution: [2592, 1944]
  rostopic: /camera/left/image_raw/compressed
  timeshift_cam_imu: -0.0123
```

## 验证标定结果

**方法1: 可视化对齐**
使用Kalibr验证工具检查IMU和相机数据的时间同步：
```bash
kalibr_validate \
    --bag calibration_data.db3 \
    --cam camchain-imucam.yaml \
    --imu imu.yaml
```

**方法2: 运行VIO并观察**
- 轨迹应该平滑连续
- 静止时位姿漂移应该很小
- 快速运动时不应该丢失跟踪

## 常见问题

### Q1: 标定失败，提示"无法检测到标定板"
- 检查标定板是否清晰、光照充足
- 确保标定板配置文件参数正确
- 降低图像分辨率或调整曝光

### Q2: 重投影误差很大
- 标定板必须固定在刚性平面上
- 打印时不能有变形或褶皱
- 重新采集数据，增加不同角度的图像

### Q3: IMU误差图有明显跳变
- IMU时间戳可能不准确
- 检查IMU采样率是否正确
- 确保IMU数据同步良好

### Q4: 找不到ROS 2的db3格式支持
Kalibr目前主要支持ROS 1的bag格式，需要转换：
```bash
# 安装rosbags工具
pip install rosbags

# 转换ROS 2 bag到ROS 1格式
rosbags-convert calibration_data --dst calibration_data_ros1
```

## IMU坐标系约定

**标准坐标系定义:**
- X轴: 前方
- Y轴: 左方
- Z轴: 上方

**相机坐标系:**
- X轴: 右方
- Y轴: 下方
- Z轴: 前方

标定结果中的 `T_cam_imu` 表示从IMU坐标系到相机坐标系的变换。

## 下一步

标定完成后，可以：
1. 将标定结果保存到配置文件
2. 安装VIO/VSLAM系统（如ORB-SLAM3）
3. 使用标定参数运行VIO算法
4. 录制数据集并评估性能

详见: [VIO_GUIDE.md](VIO_GUIDE.md)
