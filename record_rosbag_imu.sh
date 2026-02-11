#!/bin/bash
# 带IMU支持的ROS 2数据录制启动脚本

# 源ROS 2环境
source /opt/ros/jazzy/setup.bash

# 激活Python虚拟环境
source venv/bin/activate

# 检查IMU参数
IMU_PORT="${IMU_PORT:-/dev/ttyUSB0}"
IMU_BAUDRATE="${IMU_BAUDRATE:-115200}"
ENABLE_IMU="${ENABLE_IMU:-false}"

echo "================================"
echo "ROS 2 数据录制 (带IMU支持)"
echo "================================"
echo "IMU启用: $ENABLE_IMU"
if [ "$ENABLE_IMU" = "true" ]; then
    echo "IMU端口: $IMU_PORT"
    echo "IMU波特率: $IMU_BAUDRATE"
fi
echo ""

# 生成时间戳文件名
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
ROSBAG_NAME="rosbag2_imu_${TIMESTAMP}"

echo "启动ROS 2数据采集节点..."

# 启动节点（后台运行）
python3 ros2_recorder.py --ros-args \
    -p enable_imu:=$ENABLE_IMU \
    -p imu_port:=$IMU_PORT \
    -p imu_baudrate:=$IMU_BAUDRATE &

NODE_PID=$!
echo "节点PID: $NODE_PID"

# 等待节点启动
sleep 3

# 开始录制rosbag
echo ""
echo "开始录制rosbag: $ROSBAG_NAME"
echo "话题列表:"
echo "  - /camera/left/image_raw/compressed"
echo "  - /camera/right/image_raw/compressed"
echo "  - /speech/text"
if [ "$ENABLE_IMU" = "true" ]; then
    echo "  - /imu/data"
fi
echo ""
echo "按 Ctrl+C 停止录制"
echo ""

# 录制话题
if [ "$ENABLE_IMU" = "true" ]; then
    ros2 bag record -o $ROSBAG_NAME \
        /camera/left/image_raw/compressed \
        /camera/right/image_raw/compressed \
        /speech/text \
        /imu/data
else
    ros2 bag record -o $ROSBAG_NAME \
        /camera/left/image_raw/compressed \
        /camera/right/image_raw/compressed \
        /speech/text
fi

# 清理
echo ""
echo "停止节点..."
kill $NODE_PID 2>/dev/null
wait $NODE_PID 2>/dev/null

echo "录制完成！"
echo "rosbag文件: $ROSBAG_NAME/"
