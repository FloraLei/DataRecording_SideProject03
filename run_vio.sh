#!/bin/bash
# VIO测试系统启动脚本

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}  双目视觉惯性里程计 (VIO) 测试系统  ${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo -e "${RED}✗ 虚拟环境不存在${NC}"
    echo "  请先运行 ./install.sh 安装依赖"
    exit 1
fi

# 激活虚拟环境
echo -e "${GREEN}→ 激活虚拟环境...${NC}"
source venv/bin/activate

# 检查IMU设备
echo -e "${GREEN}→ 检查IMU设备...${NC}"
if [ ! -e "/dev/ttyUSB0" ]; then
    echo -e "${YELLOW}⚠ 警告: /dev/ttyUSB0 不存在${NC}"
    echo "  可用串口设备:"
    ls -l /dev/ttyUSB* 2>/dev/null || echo "  未找到USB串口设备"
    echo ""
    echo "  如果IMU已连接，可能需要:"
    echo "  1. 添加当前用户到dialout组:"
    echo "     sudo usermod -aG dialout \$USER"
    echo "     (需要重新登录后生效)"
    echo "  2. 设置串口权限:"
    echo "     sudo chmod 666 /dev/ttyUSB0"
    echo ""
else
    echo -e "${GREEN}✓ IMU设备 /dev/ttyUSB0 已找到${NC}"
fi

# 检查相机设备
echo -e "${GREEN}→ 检查相机设备...${NC}"
camera_found=0
available_cameras=""
for i in 0 1 2 3 4 5 6 7; do
    if [ -e "/dev/video$i" ]; then
        # 尝试获取相机信息
        card_type=$(v4l2-ctl --device=/dev/video$i --info 2>/dev/null | grep "Card type" | cut -d: -f2 | xargs)
        if [ ! -z "$card_type" ]; then
            echo -e "${GREEN}  ✓ 找到相机: /dev/video$i - $card_type${NC}"
            available_cameras="$available_cameras $i"
            camera_found=$((camera_found + 1))
        fi
    fi
done

if [ $camera_found -lt 2 ]; then
    echo -e "${YELLOW}⚠ 警告: 只找到 ${camera_found} 个相机设备 (VIO需要2个)${NC}"
    echo "  可用设备: $available_cameras"
    echo "  请连接双目相机或更新 config.py 中的相机ID"
    echo ""
    echo "  当前配置 (config.py):"
    echo "    LEFT_CAMERA_ID = 0"
    echo "    RIGHT_CAMERA_ID = 2"
    echo ""
fi

echo ""
echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}  选择运行模式${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""
echo "  1) VIO演示 (简化版 - 推荐先测试)"
echo "  2) 🗺️  实时建图可视化 (看到地图生成过程)"
echo "  3) VIO测试 (简化模式 - 无需ORB-SLAM3)"
echo "  4) VIO测试 (完整SLAM - 需要ORB-SLAM3)"
echo "  5) VIO + 手部姿态追踪 (双目+IMU+手部检测)"
echo "  6) IMU噪声标定"
echo "  7) 测试IMU连接"
echo "  8) 测试相机"
echo "  q) 退出"
echo ""
read -p "请选择 [1-8/q]: " choice

case $choice in
    1)
        echo -e "${GREEN}→ 启动VIO演示 (简化版)...${NC}"
        echo "  自动检测可用相机，无需修改配置"
        python3 vio_demo_simple.py
        ;;
    2)
        echo -e "${GREEN}→ 启动实时建图可视化...${NC}"
        echo "  实时显示2D地图、轨迹和点云"
        python3 realtime_mapping.py
        ;;
    3)
        echo -e "${GREEN}→ 启动VIO测试 (简化模式)...${NC}"
        python3 vio_test.py
        ;;
    4)
        echo -e "${GREEN}→ 启动VIO测试 (完整SLAM)...${NC}"
        
        # 检查ORB-SLAM3
        if [ ! -f "ORBvoc.txt" ]; then
            echo -e "${YELLOW}⚠ 未找到 ORBvoc.txt${NC}"
            echo "  请从ORB-SLAM3项目中复制词汇表文件"
            echo "  或下载: https://github.com/UZ-SLAMLab/ORB_SLAM3/tree/master/Vocabulary"
        fi
        
        if [ ! -f "config/stereo_imu.yaml" ]; then
            echo -e "${RED}✗ 配置文件不存在: config/stereo_imu.yaml${NC}"
            exit 1
        fi
        
        python3 vio_test.py
        ;;
    5)
        echo -e "${GREEN}→ 启动VIO + 手部姿态追踪...${NC}"
        echo "  结合双目视觉、IMU和手部检测"
        python3 vio_hand_tracking.py
        ;;
    6)
        echo -e "${GREEN}→ 启动IMU噪声标定...${NC}"
        python3 camera_imu_calibration.py
        ;;
    7)
        echo -e "${GREEN}→ 测试IMU连接...${NC}"
        python3 test_imu.py
        ;;
    8)
        echo -e "${GREEN}→ 测试相机...${NC}"
        python3 test_camera.py
        ;;
    q|Q)
        echo "退出"
        exit 0
        ;;
    *)
        echo -e "${RED}无效选择${NC}"
        exit 1
        ;;
esac

echo ""
echo -e "${GREEN}完成${NC}"
