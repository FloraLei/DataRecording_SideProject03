#!/bin/bash
# VIO系统环境检查脚本

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo "=========================================="
echo "  VIO系统环境检查"
echo "=========================================="
echo ""

# 检查虚拟环境
echo -n "检查虚拟环境... "
if [ -d "venv" ]; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${RED}✗ 未找到venv目录${NC}"
    exit 1
fi

# 激活虚拟环境
source venv/bin/activate

# 检查Python模块
echo -n "检查pyserial模块... "
python3 -c "import serial" 2>/dev/null && echo -e "${GREEN}✓${NC}" || echo -e "${RED}✗${NC}"

echo -n "检查opencv模块... "
python3 -c "import cv2" 2>/dev/null && echo -e "${GREEN}✓${NC}" || echo -e "${RED}✗${NC}"

echo -n "检查numpy模块... "
python3 -c "import numpy" 2>/dev/null && echo -e "${GREEN}✓${NC}" || echo -e "${RED}✗${NC}"

echo -n "检查matplotlib模块... "
python3 -c "import matplotlib" 2>/dev/null && echo -e "${GREEN}✓${NC}" || echo -e "${RED}✗${NC}"

# 检查IMU模块
echo -n "检查IMU读取器模块... "
python3 -c "from imu_reader import IMUReader, IMUData" 2>/dev/null && echo -e "${GREEN}✓${NC}" || echo -e "${RED}✗${NC}"

# 检查相机模块
echo -n "检查双目相机模块... "
python3 -c "from stereo_camera import StereoCamera" 2>/dev/null && echo -e "${GREEN}✓${NC}" || echo -e "${RED}✗${NC}"

# 检查配置文件
echo ""
echo "检查配置文件:"
echo -n "  config.py... "
[ -f "config.py" ] && echo -e "${GREEN}✓${NC}" || echo -e "${RED}✗${NC}"

echo -n "  config/stereo_imu.yaml... "
[ -f "config/stereo_imu.yaml" ] && echo -e "${GREEN}✓${NC}" || echo -e "${RED}✗${NC}"

# 检查词汇表
echo -n "  ORBvoc.txt... "
if [ -f "ORBvoc.txt" ]; then
    size=$(du -h ORBvoc.txt | cut -f1)
    echo -e "${GREEN}✓${NC} (${size})"
else
    echo -e "${YELLOW}⚠ 未找到${NC}"
fi

# 检查硬件
echo ""
echo "检查硬件设备:"

# IMU
echo -n "  IMU (/dev/ttyUSB0)... "
if [ -e "/dev/ttyUSB0" ]; then
    if [ -r "/dev/ttyUSB0" ] && [ -w "/dev/ttyUSB0" ]; then
        echo -e "${GREEN}✓ (可读写)${NC}"
    else
        echo -e "${YELLOW}⚠ (权限不足)${NC}"
        echo "    运行: sudo chmod 666 /dev/ttyUSB0"
    fi
else
    echo -e "${YELLOW}⚠ 未找到${NC}"
    echo "    可用设备: $(ls /dev/ttyUSB* 2>/dev/null || echo '无')"
fi

# 相机
echo -n "  相机设备... "
camera_count=$(ls /dev/video* 2>/dev/null | wc -l)
if [ $camera_count -ge 2 ]; then
    echo -e "${GREEN}✓ (找到 ${camera_count} 个)${NC}"
    ls /dev/video* | head -4
else
    echo -e "${YELLOW}⚠ 找到 ${camera_count} 个 (需要至少2个)${NC}"
fi

echo ""
echo "=========================================="
echo "环境检查完成"
echo "=========================================="
echo ""
echo "准备就绪！运行: ./run_vio.sh"
