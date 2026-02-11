# VIO/VSLAM 实施完整指南

## 概述

本指南介绍如何在双目相机+IMU系统上实现视觉惯性里程计（VIO）或视觉SLAM。

**VIO vs VSLAM:**
- **VIO**: 主要用于实时定位和姿态估计，适合机器人导航
- **VSLAM**: 在VIO基础上增加闭环检测和全局地图优化，适合建图和重定位

## 系统要求

### 硬件要求
- ✅ 双目相机（已有：H120 @ 2592x1944）
- ✅ IMU传感器（6轴：加速度计+陀螺仪）
- 📍 推荐：9轴IMU（额外包含磁力计）
- 💻 计算平台：推荐i5或以上，8GB+内存

### 软件要求
- ✅ Ubuntu 24.04 + ROS 2 Jazzy（已安装）
- ✅ OpenCV 4.x（已安装）
- ⏳ ORB-SLAM3 或 VINS-Fusion

## 实施步骤总览

```
1. 硬件连接 → 2. 数据采集 → 3. 相机-IMU标定 → 4. 配置VIO → 5. 运行测试 → 6. 性能优化
```

---

## 步骤1: 硬件连接

### IMU连接方式

**方式A: USB串口（推荐）**
```
IMU → USB转串口模块 → 计算机USB口
```
- 优点：简单、稳定、即插即用
- 缺点：可能有轻微延迟（1-5ms）
- 示例：MPU6050/BMI088 + CH340/CP2102模块

**方式B: I2C直连**
```
IMU → Raspberry Pi/Jetson I2C引脚
```
- 优点：低延迟、精确时间戳
- 缺点：需要嵌入式平台、驱动开发

**方式C: 相机自带IMU**
```
部分相机模组（如Intel RealSense D435i）内置IMU
```
- 优点：硬件时间同步、标定简单
- 缺点：需要购买特定硬件

### 时间同步

**关键要求**: 相机和IMU的时间戳必须同步！

- **软件同步**: 使用同一系统时间（`time.time()`）
- **硬件同步**: 使用外部触发信号
- **推荐**: 如果延迟<10ms，软件同步已足够

### 测试IMU连接

```bash
# 运行IMU测试程序
source venv/bin/activate
python3 imu_reader.py
```

预期输出：
```
IMU读取器初始化: mode=serial, port=/dev/ttyUSB0
串口连接成功: /dev/ttyUSB0 @ 115200
IMU数据读取已启动

时间: 1736598123.456
  加速度: [  0.123,  -0.045,   9.812] m/s^2
  角速度: [  0.001,   0.002,  -0.001] rad/s
  温度: 25.3 °C
```

---

## 步骤2: 数据采集

### 2.1 启动数据录制

```bash
cd /home/plusai/workspace/DataRecording

# 启动ROS 2数据录制节点（带IMU支持）
./record_rosbag.sh --enable-imu

# 或手动启动
source /opt/ros/jazzy/setup.bash
source venv/bin/activate

ros2 run DataRecording ros2_recorder.py --ros-args \
    -p enable_imu:=True \
    -p imu_port:=/dev/ttyUSB0 \
    -p imu_baudrate:=115200
```

### 2.2 录制标定数据

**用于相机-IMU联合标定（约60-90秒）:**

1. 打印并固定Aprilgrid标定板（参考 [CALIBRATION_GUIDE.md](CALIBRATION_GUIDE.md)）
2. 开始录制rosbag
3. 以不同角度、距离缓慢移动标定板
4. 确保充分的旋转和平移激励
5. 停止录制（Ctrl+C）

**录制命令:**
```bash
ros2 bag record -o calibration_data \
    /camera/left/image_raw/compressed \
    /camera/right/image_raw/compressed \
    /imu/data
```

### 2.3 录制测试数据

**用于VIO算法测试和评估:**

录制真实场景数据（室内走廊、办公室等）：
- 正常行走速度
- 包含前进、转弯、上下楼梯
- 不同光照条件
- 时长：1-5分钟

---

## 步骤3: 相机-IMU联合标定

**详细步骤请参考:** [CALIBRATION_GUIDE.md](CALIBRATION_GUIDE.md)

### 快速标定流程

```bash
# 1. 安装Kalibr标定工具
sudo apt-get install python3-catkin-tools
cd ~/workspace
git clone https://github.com/ethz-asl/kalibr.git
cd kalibr && catkin build -DCMAKE_BUILD_TYPE=Release
source devel/setup.bash

# 2. 准备配置文件（参考CALIBRATION_GUIDE.md中的模板）

# 3. 执行标定
kalibr_calibrate_imu_camera \
    --bag calibration_data \
    --cam camchain.yaml \
    --imu imu.yaml \
    --target april_6x6.yaml
```

### 标定结果

标定完成后获得 `camchain-imucam.yaml`，包含：
- 相机内参（焦距、主点、畸变）
- IMU噪声参数
- 相机-IMU外参（T_cam_imu变换矩阵）
- 时间偏移

**保存此文件，后续VIO配置需要用到！**

---

## 步骤4: 安装和配置VIO系统

### 选项A: ORB-SLAM3（推荐用于实时建图）

**特点:**
- ✅ 支持双目+IMU
- ✅ 闭环检测
- ✅ 地图重用
- ⚠️ 编译较复杂

**安装:**
```bash
cd /home/plusai/workspace/DataRecording
./install_orbslam3.sh
```

安装时间约20-40分钟，依赖：Pangolin、Eigen、OpenCV、g2o等。

**配置ORB-SLAM3:**

编辑配置文件 `~/workspace/ORB_SLAM3/Examples/Stereo-Inertial/H120_IMU.yaml`，填入标定结果：

```yaml
# 相机内参（从标定结果获取）
Camera1.fx: 1205.6
Camera1.fy: 1204.8
Camera1.cx: 1298.3
Camera1.cy: 975.2
Camera1.k1: -0.1234
Camera1.k2: 0.0567
Camera1.p1: -0.0012
Camera1.p2: 0.0008

# IMU参数（从IMU数据手册和标定结果获取）
IMU.NoiseGyro: 1.6e-4
IMU.NoiseAcc: 2.0e-3
IMU.GyroWalk: 1.9e-5
IMU.AccWalk: 3.0e-3

# IMU到相机的变换（从标定结果获取）
IMU.T_b_c1: !!opencv-matrix
   rows: 4
   cols: 4
   dt: f
   data: [0.9999, -0.0050, 0.0087, 0.025,
          0.0051,  0.9999, -0.0089, -0.015,
         -0.0087,  0.0089,  0.9999, 0.003,
          0.0,     0.0,     0.0,    1.0]
```

### 选项B: VINS-Fusion（推荐用于实时定位）

**特点:**
- ✅ 轻量级、速度快
- ✅ 支持多传感器融合
- ✅ ROS集成好
- ⚠️ 相对ORB-SLAM3建图精度略低

**安装:**
```bash
cd ~/workspace
git clone https://github.com/HKUST-Aerial-Robotics/VINS-Fusion.git
cd VINS-Fusion
catkin_make
source devel/setup.bash
```

**配置VINS-Fusion:**

创建配置文件 `config/h120_imu/h120_imu.yaml`，参数与ORB-SLAM3类似。

### 选项C: OpenVINS（开源VIO）

**特点:**
- ✅ 纯VIO，无建图
- ✅ 代码清晰，适合学习
- ✅ 高精度定位
- ⚠️ 无闭环，长时间会漂移

---

## 步骤5: 运行VIO系统

### 5.1 使用ORB-SLAM3

**从ROS bag运行:**
```bash
cd ~/workspace/ORB_SLAM3

# 运行双目+IMU模式
./Examples/Stereo-Inertial/stereo_inertial_euroc \
    ./Vocabulary/ORBvoc.txt \
    ./Examples/Stereo-Inertial/H120_IMU.yaml \
    /path/to/your/rosbag
```

**实时运行（ROS 2节点）:**

需要创建ROS 2包装节点（TODO：待实现）。

### 5.2 使用VINS-Fusion

```bash
source ~/workspace/VINS-Fusion/devel/setup.bash

# 启动VINS节点
roslaunch vins vins_rviz.launch

# 在另一个终端播放rosbag
rosbag play your_data.bag
```

---

## 步骤6: 性能评估和优化

### 6.1 评估指标

**定位精度:**
- 绝对轨迹误差（ATE）
- 相对位姿误差（RPE）
- 与地面真值对比（如果有）

**实时性能:**
- CPU使用率
- 帧率（FPS）
- 延迟时间

**鲁棒性:**
- 快速运动时是否丢失跟踪
- 低纹理场景表现
- 长时间运行漂移

### 6.2 常见问题和优化

| 问题 | 可能原因 | 解决方案 |
|------|----------|----------|
| 频繁跟踪丢失 | 特征点不足 | 增加ORB特征数量、降低分辨率 |
| 轨迹漂移严重 | IMU标定不准 | 重新标定、检查时间同步 |
| CPU占用过高 | 分辨率太高 | 降低到1280x960或更低 |
| 初始化失败 | 运动不足 | 增加初始运动幅度 |
| 地图质量差 | 光照变化大 | 自动曝光、HDR |

### 6.3 参数调优

**ORB-SLAM3关键参数:**
```yaml
# 特征点数量（越多越精确但越慢）
ORBextractor.nFeatures: 1000-3000

# 快速角点阈值（越低特征越多）
ORBextractor.iniThFAST: 10-30
ORBextractor.minThFAST: 5-15

# IMU初始化所需关键帧数
IMU.InsertKFsWhenLost: 1  # 快速重初始化
```

---

## 应用场景

### 1. 室内定位和导航
- 移动机器人、AGV
- 无人机室内飞行
- AR/VR设备定位

### 2. 3D建图和重建
- 室内环境三维建模
- 虚拟现实场景构建
- 文物数字化保存

### 3. 手势交互增强
- 结合手部检测，实现空间手势识别
- 计算手在世界坐标系中的位置
- 手势轨迹记录和分析

### 4. 数据集采集
- 为机器学习算法收集训练数据
- 包含视觉、惯性、语音的多模态数据集

---

## 进阶功能

### 1. 实时语义建图
在SLAM基础上添加物体识别（YOLO等），构建语义地图。

### 2. 多机器人协同SLAM
多个设备共享地图，实现协同定位。

### 3. 长时间运行和地图保存
保存地图文件，下次启动时加载，实现重定位。

### 4. 融合GPS（室外场景）
在室外添加GPS数据融合，消除长期漂移。

---

## 参考资源

### 论文和教程
- [ORB-SLAM3 Paper](https://arxiv.org/abs/2007.11898)
- [VINS-Fusion Paper](https://ieeexplore.ieee.org/document/8593603)
- [视觉SLAM十四讲](https://github.com/gaoxiang12/slambook2)

### 代码仓库
- [ORB-SLAM3](https://github.com/UZ-SLAMLab/ORB_SLAM3)
- [VINS-Fusion](https://github.com/HKUST-Aerial-Robotics/VINS-Fusion)
- [OpenVINS](https://github.com/rpng/open_vins)
- [Kalibr](https://github.com/ethz-asl/kalibr)

### 数据集
- [EuRoC MAV Dataset](https://projects.asl.ethz.ch/datasets/doku.php?id=kmavvisualinertialdatasets)
- [TUM VI Benchmark](https://vision.in.tum.de/data/datasets/visual-inertial-dataset)

---

## 故障排除

### IMU数据无法读取
```bash
# 检查串口权限
sudo chmod 666 /dev/ttyUSB0

# 或添加用户到dialout组
sudo usermod -a -G dialout $USER
# 注销后重新登录
```

### 编译ORB-SLAM3失败
常见问题：
- Eigen版本冲突 → 使用系统Eigen 3.4+
- Pangolin找不到 → 检查安装路径和CMake
- OpenCV版本 → 确保4.x版本

### Kalibr标定失败
- 确保标定板打印无变形
- 增加录制时间和不同角度
- 检查话题名称和时间戳

---

## 下一步

完成VIO系统搭建后，可以：

1. **集成到现有系统**: 在 `main.py` 中显示SLAM轨迹
2. **手势空间定位**: 结合手部检测和VIO，计算手在世界坐标系的位置
3. **多模态数据集**: 同时记录图像、IMU、手势、语音
4. **在线演示**: 实时显示3D地图和定位结果

需要帮助实现任何功能，请随时提问！
