#!/bin/bash
# ORB-SLAM3 安装脚本 (支持双目+IMU模式)

set -e  # 遇到错误立即退出

echo "================================"
echo "ORB-SLAM3 安装脚本"
echo "支持: 双目 + IMU 模式"
echo "================================"

# 安装路径
INSTALL_DIR=~/workspace/ORB_SLAM3
DEPENDENCIES_DIR=~/workspace/slam_dependencies

echo ""
echo "步骤 1/6: 安装系统依赖..."
echo "================================"

sudo apt-get update
sudo apt-get install -y \
    build-essential \
    cmake \
    git \
    libgtk-3-dev \
    libglew-dev \
    pkg-config \
    libeigen3-dev \
    libboost-all-dev \
    libssl-dev

echo ""
echo "步骤 2/6: 安装Pangolin (可视化库)..."
echo "================================"

if [ ! -d "$DEPENDENCIES_DIR/Pangolin" ]; then
    mkdir -p $DEPENDENCIES_DIR
    cd $DEPENDENCIES_DIR
    git clone --recursive https://github.com/stevenlovegrove/Pangolin.git
    cd Pangolin
    
    mkdir -p build && cd build
    cmake .. \
        -DCMAKE_BUILD_TYPE=Release \
        -DBUILD_EXAMPLES=OFF \
        -DBUILD_PANGOLIN_PYTHON=OFF
    make -j$(nproc)
    sudo make install
    echo "✅ Pangolin 安装完成"
else
    echo "⏭️  Pangolin 已存在，跳过"
fi

echo ""
echo "步骤 3/6: 安装OpenCV (如果需要)..."
echo "================================"

# 检查OpenCV版本
OPENCV_VERSION=$(python3 -c "import cv2; print(cv2.__version__)" 2>/dev/null || echo "未安装")
echo "当前OpenCV版本: $OPENCV_VERSION"

if [[ "$OPENCV_VERSION" == "未安装" ]] || [[ "${OPENCV_VERSION:0:1}" < "4" ]]; then
    echo "需要安装OpenCV 4.x..."
    sudo apt-get install -y \
        libopencv-dev \
        python3-opencv
else
    echo "✅ OpenCV版本满足要求，跳过安装"
fi

echo ""
echo "步骤 4/6: 克隆ORB-SLAM3仓库..."
echo "================================"

if [ ! -d "$INSTALL_DIR" ]; then
    cd ~/workspace
    git clone https://github.com/UZ-SLAMLab/ORB_SLAM3.git
    echo "✅ 仓库克隆完成"
else
    echo "⏭️  ORB_SLAM3 目录已存在，跳过克隆"
fi

cd $INSTALL_DIR

echo ""
echo "步骤 5/6: 编译第三方库..."
echo "================================"

cd Thirdparty

# 编译DBoW2
echo "编译 DBoW2..."
cd DBoW2
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j$(nproc)
cd ../..

# 编译g2o
echo "编译 g2o..."
cd g2o
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j$(nproc)
cd ../..

# 编译Sophus
echo "编译 Sophus..."
cd Sophus
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j$(nproc)
cd ../..

echo "✅ 第三方库编译完成"

echo ""
echo "步骤 6/6: 编译ORB-SLAM3..."
echo "================================"

cd $INSTALL_DIR

# 创建vocabulary软链接（如果需要）
if [ ! -f "Vocabulary/ORBvoc.txt" ]; then
    echo "解压词汇表..."
    cd Vocabulary
    tar -xf ORBvoc.txt.tar.gz
    cd ..
fi

# 编译ORB-SLAM3
mkdir -p build && cd build
cmake .. \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_C_FLAGS="${CMAKE_C_FLAGS} -O3 -march=native" \
    -DCMAKE_CXX_FLAGS="${CMAKE_CXX_FLAGS} -O3 -march=native"

make -j$(nproc)

echo ""
echo "================================"
echo "✅ ORB-SLAM3 安装完成！"
echo "================================"
echo ""
echo "安装路径: $INSTALL_DIR"
echo ""
echo "可执行文件:"
echo "  - 双目: $INSTALL_DIR/Examples/Stereo/stereo_euroc"
echo "  - 双目+IMU: $INSTALL_DIR/Examples/Stereo-Inertial/stereo_inertial_euroc"
echo ""
echo "下一步:"
echo "  1. 准备相机-IMU标定文件 (参考 CALIBRATION_GUIDE.md)"
echo "  2. 创建ORB-SLAM3配置文件 (参考下面的示例)"
echo "  3. 运行SLAM系统"
echo ""

# 创建配置文件模板
CONFIG_DIR="$INSTALL_DIR/Examples/Stereo-Inertial"
cat > "$CONFIG_DIR/H120_IMU.yaml" <<'EOF'
%YAML:1.0

#--------------------------------------------------------------------------------------------
# Camera Parameters (需要根据标定结果修改)
#--------------------------------------------------------------------------------------------

# 相机类型: "PinHole" 或 "KannalaBrandt8"
Camera.type: "PinHole"

# 左相机内参 [fx fy cx cy]
Camera1.fx: 1205.6
Camera1.fy: 1204.8
Camera1.cx: 1298.3
Camera1.cy: 975.2

# 左相机畸变参数 [k1 k2 p1 p2]
Camera1.k1: -0.1234
Camera1.k2: 0.0567
Camera1.p1: -0.0012
Camera1.p2: 0.0008

# 右相机内参
Camera2.fx: 1203.2
Camera2.fy: 1202.5
Camera2.cx: 1295.8
Camera2.cy: 973.5

# 右相机畸变参数
Camera2.k1: -0.1198
Camera2.k2: 0.0543
Camera2.p1: -0.0010
Camera2.p2: 0.0007

# 图像分辨率
Camera.width: 2592
Camera.height: 1944

# 相机帧率
Camera.fps: 15.0

# 是否为RGB (1) 或BGR (0)
Camera.RGB: 0

# 双目基线 * fx (米)
Stereo.ThDepth: 120.56  # baseline(0.1m) * fx(1205.6)

# 双目基线 (米)
Stereo.b: 0.1

#--------------------------------------------------------------------------------------------
# ORB特征提取参数
#--------------------------------------------------------------------------------------------

# ORB特征点数量
ORBextractor.nFeatures: 2000

# 图像金字塔尺度因子
ORBextractor.scaleFactor: 1.2

# 图像金字塔层数
ORBextractor.nLevels: 8

# 快速角点检测阈值
ORBextractor.iniThFAST: 20
ORBextractor.minThFAST: 7

#--------------------------------------------------------------------------------------------
# IMU参数 (需要根据标定结果和IMU数据手册修改)
#--------------------------------------------------------------------------------------------

# IMU噪声参数
IMU.NoiseGyro: 1.6e-4     # rad/s/sqrt(Hz)
IMU.NoiseAcc: 2.0e-3      # m/s^2/sqrt(Hz)
IMU.GyroWalk: 1.9e-5      # rad/s^2/sqrt(Hz)
IMU.AccWalk: 3.0e-3       # m/s^3/sqrt(Hz)

# IMU采样频率
IMU.Frequency: 200

# 从IMU到左相机的变换矩阵 Tbc (4x4)
# 需要从标定结果的 T_cam_imu 获取
IMU.T_b_c1: !!opencv-matrix
   rows: 4
   cols: 4
   dt: f
   data: [0.9999, -0.0050, 0.0087, 0.025,
          0.0051,  0.9999, -0.0089, -0.015,
         -0.0087,  0.0089,  0.9999, 0.003,
          0.0,     0.0,     0.0,    1.0]

# 是否在线估计IMU偏置 (1: 是, 0: 否)
IMU.InsertKFsWhenLost: 1

#--------------------------------------------------------------------------------------------
# Viewer参数
#--------------------------------------------------------------------------------------------

Viewer.KeyFrameSize: 0.05
Viewer.KeyFrameLineWidth: 1.0
Viewer.GraphLineWidth: 0.9
Viewer.PointSize: 2.0
Viewer.CameraSize: 0.08
Viewer.CameraLineWidth: 3.0
Viewer.ViewpointX: 0.0
Viewer.ViewpointY: -0.7
Viewer.ViewpointZ: -1.8
Viewer.ViewpointF: 500.0
EOF

echo "✅ 配置文件模板已创建: $CONFIG_DIR/H120_IMU.yaml"
echo ""
echo "注意: 需要根据标定结果修改配置文件中的相机内参、IMU参数和外参！"
