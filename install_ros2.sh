#!/bin/bash

# ROS 2 Jazzy 安装脚本 (Ubuntu 24.04)

echo "开始安装 ROS 2 Jazzy..."

# 设置locale
sudo apt update && sudo apt install -y locales
sudo locale-gen en_US en_US.UTF-8
sudo update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
export LANG=en_US.UTF-8

# 添加ROS 2 apt仓库
sudo apt install -y software-properties-common
sudo add-apt-repository universe
sudo apt update && sudo apt install -y curl
sudo curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key -o /usr/share/keyrings/ros-archive-keyring.gpg

echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu $(. /etc/os-release && echo $UBUNTU_CODENAME) main" | sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null

# 安装ROS 2 Jazzy
sudo apt update
sudo apt upgrade -y
sudo apt install -y ros-jazzy-desktop

# 安装必要的工具
sudo apt install -y \
    ros-jazzy-cv-bridge \
    ros-jazzy-vision-opencv \
    python3-pip \
    python3-rosdep

# 初始化rosdep
sudo rosdep init
rosdep update

# 安装Python依赖
pip3 install opencv-python numpy

echo ""
echo "ROS 2 Jazzy 安装完成！"
echo ""
echo "请在新的终端中运行以下命令来source ROS 2："
echo "source /opt/ros/jazzy/setup.bash"
echo ""
echo "或者将以下内容添加到 ~/.bashrc："
echo "echo 'source /opt/ros/jazzy/setup.bash' >> ~/.bashrc"
