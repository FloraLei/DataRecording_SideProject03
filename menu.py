#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
双目相机系统 - 启动菜单
"""

import os
import sys
import subprocess


def print_banner():
    """打印横幅"""
    print("\n" + "="*60)
    print("          双目相机手部检测与录音系统")
    print("         Stereo Camera Hand Detection System")
    print("="*60)


def print_menu():
    """打印主菜单"""
    print("\n请选择要执行的操作：\n")
    print("  1. 🚀 启动完整系统 (Start Full System)")
    print("  2. 🔍 测试系统状态 (Test System)")
    print("  3. 📷 检测相机设备 (Detect Cameras)")
    print("  4. 👋 测试手部检测 (Test Hand Detection)")
    print("  5. 🎤 测试音频录制 (Test Audio)")
    print("  6. ⚙️ 查看配置说明 (View Configuration)")
    print("  7. 📚 查看文档 (View Documentation)")
    print("  8. ❌ 退出 (Exit)")
    print()


def run_script(script_name, description):
    """运行脚本"""
    print(f"\n{'='*60}")
    print(f"{description}")
    print(f"{'='*60}\n")
    
    script_path = os.path.join(os.path.dirname(__file__), script_name)
    
    if not os.path.exists(script_path):
        print(f"错误: 脚本 {script_name} 不存在")
        return False
    
    try:
        # 检查是否在虚拟环境中
        if not hasattr(sys, 'real_prefix') and not (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
            # 不在虚拟环境中，尝试激活
            venv_path = os.path.join(os.path.dirname(__file__), 'venv', 'bin', 'python')
            if os.path.exists(venv_path):
                subprocess.run([venv_path, script_path])
            else:
                subprocess.run(['python3', script_path])
        else:
            subprocess.run(['python3', script_path])
        
        return True
    except KeyboardInterrupt:
        print("\n\n用户中断")
        return False
    except Exception as e:
        print(f"错误: {e}")
        return False


def view_config():
    """查看配置说明"""
    print("\n" + "="*60)
    print("配置说明")
    print("="*60)
    print("\n配置文件: config.py")
    print("\n主要配置项：")
    print("\n1. 相机设备ID")
    print("   LEFT_CAMERA_ID = 0")
    print("   RIGHT_CAMERA_ID = 2")
    print("   提示: 运行 ./test_camera.py 来查找相机ID")
    print("\n2. 相机分辨率")
    print("   CAMERA_WIDTH = 1920")
    print("   CAMERA_HEIGHT = 1080")
    print("   提示: 降低分辨率可以提升性能")
    print("\n3. 双目参数")
    print("   BASELINE = 10.0          # H120基线距离（cm）")
    print("   FOCAL_LENGTH = 800       # 焦距（需标定）")
    print("\n4. 手部检测")
    print("   DETECTION_CONFIDENCE = 0.5")
    print("   MAX_NUM_HANDS = 2")
    print("\n5. 音频设置")
    print("   ENABLE_AUDIO = True")
    print("   AUDIO_LANGUAGE = 'zh-CN'")
    print("\n详细配置说明请查看: config.example.py")
    print("="*60)


def view_docs():
    """查看文档列表"""
    print("\n" + "="*60)
    print("文档列表")
    print("="*60)
    
    docs = {
        'README_CN.md': '中文完整说明',
        'README.md': '英文完整说明',
        'QUICKSTART.md': '快速入门指南',
        'PROJECT_OVERVIEW.md': '项目技术概览',
        'config.example.py': '配置文件详解'
    }
    
    print("\n可用文档：\n")
    for doc, desc in docs.items():
        if os.path.exists(doc):
            print(f"  ✓ {doc:25s} - {desc}")
        else:
            print(f"  ✗ {doc:25s} - (文件不存在)")
    
    print("\n查看方式:")
    print("  在终端中: cat README_CN.md")
    print("  在编辑器中: code README_CN.md")
    print("  或直接在文件管理器中打开")
    print("="*60)


def check_installation():
    """检查安装状态"""
    print("\n检查安装状态...")
    
    checks = []
    
    # 检查虚拟环境
    venv_path = os.path.join(os.path.dirname(__file__), 'venv')
    if os.path.exists(venv_path):
        checks.append(("虚拟环境", True))
    else:
        checks.append(("虚拟环境", False))
    
    # 检查配置文件
    config_path = os.path.join(os.path.dirname(__file__), 'config.py')
    if os.path.exists(config_path):
        checks.append(("配置文件", True))
    else:
        checks.append(("配置文件", False))
    
    # 检查数据目录
    data_path = os.path.join(os.path.dirname(__file__), 'data')
    if os.path.exists(data_path):
        checks.append(("数据目录", True))
    else:
        checks.append(("数据目录", False))
    
    print("\n安装状态:")
    for name, status in checks:
        symbol = "✓" if status else "✗"
        print(f"  {symbol} {name}")
    
    if not all(status for _, status in checks):
        print("\n⚠ 系统未完全安装")
        print("建议运行: ./install.sh")
    else:
        print("\n✓ 系统已安装")
    
    return all(status for _, status in checks)


def main():
    """主函数"""
    print_banner()
    
    # 检查安装
    installed = check_installation()
    
    while True:
        print_menu()
        
        try:
            choice = input("请输入选项 (1-8): ").strip()
            
            if choice == '1':
                if not installed:
                    print("\n⚠ 系统未安装，请先运行: ./install.sh")
                    input("\n按Enter继续...")
                    continue
                run_script('main.py', '启动完整系统')
                
            elif choice == '2':
                run_script('test_system.py', '测试系统状态')
                
            elif choice == '3':
                run_script('test_camera.py', '检测相机设备')
                
            elif choice == '4':
                run_script('test_hand.py', '测试手部检测')
                
            elif choice == '5':
                run_script('test_audio.py', '测试音频录制')
                
            elif choice == '6':
                view_config()
                
            elif choice == '7':
                view_docs()
                
            elif choice == '8':
                print("\n再见！\n")
                sys.exit(0)
                
            else:
                print("\n⚠ 无效选项，请输入1-8")
            
            input("\n按Enter继续...")
            
        except KeyboardInterrupt:
            print("\n\n再见！\n")
            sys.exit(0)
        except Exception as e:
            print(f"\n错误: {e}")
            input("\n按Enter继续...")


if __name__ == "__main__":
    main()
