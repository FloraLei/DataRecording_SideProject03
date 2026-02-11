#!/bin/bash

# 启动ROS 2数据采集并录制rosbag

# Source ROS 2环境
if [ -f /opt/ros/jazzy/setup.bash ]; then
    source /opt/ros/jazzy/setup.bash
elif [ -f /opt/ros/humble/setup.bash ]; then
    source /opt/ros/humble/setup.bash
else
    echo "错误: 未找到ROS 2安装"
    echo "请先运行: ./install_ros2.sh"
    exit 1
fi

# 激活虚拟环境
source venv/bin/activate

# 设置Python路径
export PYTHONPATH=$PYTHONPATH:$(pwd)

echo "启动ROS 2数据采集节点..."
echo ""
echo "可用话题:"
echo "  - /camera/left/image_raw/compressed  (左相机压缩图像)"
echo "  - /camera/right/image_raw/compressed (右相机压缩图像)"
echo "  - /speech/text                        (语音识别文字)"
echo ""

# 在后台启动节点
python3 ros2_recorder.py &
NODE_PID=$!

sleep 3

echo ""
echo "节点已启动 (PID: $NODE_PID)"
echo ""
echo "开始录制rosbag..."
echo "文件将保存到: rosbag2_$(date +%Y%m%d_%H%M%S)"
echo ""
echo "按 Ctrl+C 停止录制"
echo ""

# 录制rosbag
ros2 bag record -a -o rosbag2_$(date +%Y%m%d_%H%M%S)

# 清理
kill $NODE_PID 2>/dev/null
echo ""
echo "录制已停止"
