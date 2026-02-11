#!/bin/bash
# 系统安装脚本

echo "========================================"
echo "双目相机系统安装脚本"
echo "========================================"
echo ""

# 检查是否为Ubuntu系统
if [ ! -f /etc/lsb-release ]; then
    echo "警告: 此脚本为Ubuntu系统设计"
    read -p "是否继续? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

echo "步骤 1/5: 更新系统包..."
sudo apt-get update

echo ""
echo "步骤 2/5: 安装系统依赖..."
sudo apt-get install -y \
    python3-dev \
    python3-pip \
    python3-venv \
    portaudio19-dev \
    libasound-dev \
    ffmpeg \
    v4l-utils

echo ""
echo "步骤 3/5: 创建Python虚拟环境..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "虚拟环境创建成功"
else
    echo "虚拟环境已存在"
fi

echo ""
echo "步骤 4/5: 激活虚拟环境并安装Python依赖..."
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo ""
echo "步骤 5/5: 设置相机权限..."
sudo usermod -a -G video $USER
echo "已将用户 $USER 添加到 video 组"

echo ""
echo "========================================"
echo "安装完成!"
echo "========================================"
echo ""
echo "下一步:"
echo "1. 连接两颗H120相机"
echo "2. 运行 ./test_camera.py 检测相机"
echo "3. 修改 config.py 设置相机ID"
echo "4. 运行 ./run.sh 启动系统"
echo ""
echo "注意: 可能需要注销并重新登录以使video组权限生效"
echo ""
