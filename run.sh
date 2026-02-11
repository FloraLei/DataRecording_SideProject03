#!/bin/bash
# 启动脚本

echo "启动双目相机手部检测系统..."
echo ""

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "错误: 虚拟环境不存在"
    echo "请先运行 ./install.sh 进行安装"
    exit 1
fi

# 激活虚拟环境
source venv/bin/activate

# 创建数据目录
mkdir -p data

# 检查相机
echo "检查相机连接..."
camera_count=$(ls /dev/video* 2>/dev/null | wc -l)

if [ $camera_count -lt 2 ]; then
    echo "警告: 检测到 $camera_count 个视频设备"
    echo "双目系统需要至少2个相机"
    read -p "是否继续? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# 运行主程序
python main.py

# 退出虚拟环境
deactivate
