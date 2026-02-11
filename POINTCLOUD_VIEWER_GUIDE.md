# 3D点云可视化指南

## 📦 已安装工具

### 1. MeshLab（专业软件）
强大的3D网格和点云处理工具。

**启动方式**：
```bash
meshlab pointcloud_*.ply
```

**功能**：
- ✅ 高性能3D渲染
- ✅ 点云过滤和清理
- ✅ 网格重建
- ✅ 测量和标注
- ✅ 导出多种格式

**常用操作**：
- 鼠标左键拖拽：旋转
- 滚轮：缩放
- Shift + 左键：平移
- Filters菜单：点云处理

### 2. Python查看器（自定义）
基于matplotlib的轻量级查看器。

**启动方式**：
```bash
./view_pointcloud.py pointcloud_时间戳.ply [降采样率]
```

**示例**：
```bash
# 显示全部点（可能较慢）
./view_pointcloud.py pointcloud_20260117_123456.ply 1

# 每5个点显示1个（推荐）
./view_pointcloud.py pointcloud_20260117_123456.ply 5

# 快速预览（每10个点）
./view_pointcloud.py pointcloud_20260117_123456.ply 10
```

**功能**：
- ✅ 快速预览
- ✅ 彩色点云显示
- ✅ 交互式旋转缩放
- ✅ 自动居中和缩放

## 🎮 使用流程

### 方法1：边建图边查看（推荐）

1. **启动实时建图**：
   ```bash
   ./run_vio.sh
   # 选择 2) 实时建图可视化
   ```

2. **移动相机扫描房间**：
   - 缓慢平移相机
   - 观察左下角"3D Points"数量增长
   - 等待累积足够点云（建议>5000点）

3. **保存点云**：
   - 按 **'s'** 键保存
   - 会生成 `pointcloud_时间戳.ply` 文件

4. **查看3D重建**：
   ```bash
   # 用MeshLab查看
   meshlab pointcloud_*.ply
   
   # 或用Python查看器
   ./view_pointcloud.py pointcloud_*.ply 5
   ```

### 方法2：批量处理已有点云

```bash
# 列出所有点云文件
ls -lh pointcloud_*.ply

# 用MeshLab打开最新的
meshlab $(ls -t pointcloud_*.ply | head -1)

# 用Python查看器批量查看
for f in pointcloud_*.ply; do
    echo "查看: $f"
    ./view_pointcloud.py "$f" 5
done
```

## 📊 点云质量优化

### 提高重建质量：

1. **相机移动技巧**：
   - ✅ 缓慢移动（避免模糊）
   - ✅ 保持静止1秒后再移动（锁定位置）
   - ✅ 多角度覆盖房间
   - ❌ 避免快速旋转

2. **最佳扫描距离**：
   - 距离墙面：**0.5-3米**
   - 距离物体：**0.3-2米**
   - 太近或太远深度估计误差大

3. **累积足够数据**：
   - 小房间：**>5000点**
   - 中等房间：**>10000点**
   - 大房间：**>20000点**

### 点云后处理（MeshLab）：

1. **去除噪点**：
   - Filters → Point Set → Point Cloud Simplification
   - 设置保留90%点

2. **表面重建**：
   - Filters → Point Set → Surface Reconstruction: Poisson
   - 生成平滑网格表面

3. **导出模型**：
   - File → Export Mesh As...
   - 支持OBJ, STL, PLY等格式

## 🔧 故障排除

### 点云太少（<1000点）
- 检查相机是否正常工作
- 确认深度计算没有报错
- 增加扫描时间

### 点云很乱/有噪点
- 双目相机未校准
- 光线条件差
- 移动太快导致模糊

### MeshLab无法打开
- 检查文件是否存在
- 确认PLY格式正确
- 尝试用Python查看器

### Python查看器显示慢
- 增加降采样率：`./view_pointcloud.py file.ply 10`
- 关闭其他程序释放内存

## 🎯 应用场景

1. **室内测量**：
   - 房间尺寸估算
   - 家具布局规划

2. **3D建模**：
   - 导出到Blender/Maya
   - VR/AR内容创建

3. **机器人导航**：
   - 环境地图构建
   - 路径规划参考

4. **档案记录**：
   - 场景数字化保存
   - 虚拟游览

## 📚 进阶学习

- **CloudCompare**：更专业的点云处理（可选安装）
  ```bash
  sudo snap install cloudcompare
  ```

- **Open3D**：Python 3D库（可选）
  ```bash
  pip install open3d
  ```

- **Blender**：3D建模软件（导入点云）
  ```bash
  sudo snap install blender --classic
  ```

---

**提示**：第一次使用建议先用Python查看器快速预览，确认点云质量后再用MeshLab做精细处理。
