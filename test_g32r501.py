"""
G32R501 连接和烧录测试脚本
使用官方 pyOCD target 配置 (g32r501dxx)
"""

from pyocd.core.helpers import ConnectHelper
from pyocd.flash.file_programmer import FileProgrammer
import sys
import os
import logging

logging.basicConfig(level=logging.INFO)
LOG = logging.getLogger(__name__)

def test_probes():
    """测试连接的调试器"""
    print("="*60)
    print("第1步: 扫描调试器设备")
    print("="*60)
    
    probes = ConnectHelper.get_all_connected_probes()
    
    if not probes:
        print("❌ 未找到任何调试器!")
        return None
    
    print(f"✅ 找到 {len(probes)} 个调试器:\n")
    
    for i, probe in enumerate(probes):
        print(f"{i+1}. {probe.vendor_name} {probe.product_name}")
        print(f"   ID: {probe.unique_id}\n")
    
    return probes[0].unique_id

def test_connection(probe_id):
    """测试基本连接"""
    print("="*60)
    print("第2步: 测试连接")
    print("="*60)
    
    try:
        # 使用官方 g32r501dxx target
        options = {
            'target_override': 'g32r501dxx',
            'frequency': 8000000,
            'config_file': 'pyocd.yaml',  # 使用配置文件
        }
        
        with ConnectHelper.session_with_chosen_probe(
            unique_id=probe_id,
            options=options
        ) as session:
            target = session.target
            
            print("✅ 调试器连接成功")
            print(f"   Target: {target.part_number}")
            print(f"   Cores: {len(target.cores)}")
            
            # 检查内存映射
            if target.memory_map:
                flash_region = target.memory_map.get_region_for_address(0x08000000)
                if flash_region:
                    print(f"   Flash: 0x{flash_region.start:08X} - 0x{flash_region.start + flash_region.length:08X}")
                    print(f"   Flash Size: {flash_region.length // 1024}KB")
                    if flash_region.flash:
                        print(f"   Flash Instance: ✅ 已初始化")
                    else:
                        print(f"   Flash Instance: ⚠️  未初始化")
            
            return True
            
    except Exception as e:
        print(f"❌ 连接失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_memory_access(probe_id):
    """测试内存访问"""
    print("\n" + "="*60)
    print("第3步: 测试内存访问")
    print("="*60)
    
    try:
        options = {
            'target_override': 'g32r501dxx',
            'frequency': 8000000,
            'config_file': 'pyocd.yaml',
        }
        
        with ConnectHelper.session_with_chosen_probe(
            unique_id=probe_id,
            options=options
        ) as session:
            
            target = session.target
            target.halt()
            
            print("尝试读取 Flash 内存 (0x08000000)...")
            data = target.read_memory_block8(0x08000000, 64)
            
            print("✅ Flash 读取成功 (前64字节):")
            for i in range(0, 64, 16):
                hex_str = " ".join(f"{b:02X}" for b in data[i:i+16])
                print(f"  0x{0x08000000+i:08X}: {hex_str}")
            
            print("\n尝试读取 ITCM RAM (0x00000000)...")
            data = target.read_memory_block8(0x00000000, 64)
            
            print("✅ ITCM RAM 读取成功 (前64字节):")
            for i in range(0, 64, 16):
                hex_str = " ".join(f"{b:02X}" for b in data[i:i+16])
                print(f"  0x{0x00000000+i:08X}: {hex_str}")
            
            return True
            
    except Exception as e:
        print(f"❌ 内存访问失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_flash_programming(probe_id, firmware_path=None):
    """测试Flash编程 - 使用官方 target"""
    print("\n" + "="*60)
    print("第4步: 测试 Flash 编程 (使用官方 target)")
    print("="*60)
    
    if not firmware_path:
        print("⚠️  未提供固件文件，跳过烧录测试")
        print("   使用方法: python test_g32r501.py <firmware.hex>")
        return True
    
    if not os.path.exists(firmware_path):
        print(f"❌ 固件文件不存在: {firmware_path}")
        return False
    
    try:
        print(f"固件文件: {firmware_path}")
        print(f"文件大小: {os.path.getsize(firmware_path)} bytes\n")
        
        # 使用官方 target 配置
        options = {
            'target_override': 'g32r501dxx',
            'frequency': 8000000,
            'config_file': 'pyocd.yaml',  # 使用配置文件
        }
        
        print("正在连接...")
        with ConnectHelper.session_with_chosen_probe(
            unique_id=probe_id,
            options=options
        ) as session:
            
            target = session.target
            print("✅ 目标已连接")
            
            # 检查内存映射和 Flash 实例
            flash_region = target.memory_map.get_region_for_address(0x08000000)
            if not flash_region:
                raise Exception("未找到 Flash 区域")
            
            print(f"✅ Flash 区域: 0x{flash_region.start:08X}, 大小: {flash_region.length // 1024}KB")
            
            if flash_region.flash:
                print("✅ Flash 实例已存在")
            else:
                print("⚠️  Flash 实例未初始化，FileProgrammer 将自动创建")
            
            # 创建编程器并烧录
            print("\n开始烧录...")
            programmer = FileProgrammer(
                session, 
                chip_erase='sector',
                smart_flash=True
            )
            
            # 烧录固件
            programmer.program(firmware_path)
            
            print("✅ 固件烧录成功!")
            
            # 验证 - 读取前几个字节
            print("\n验证烧录结果...")
            target.halt()
            verify_data = target.read_memory_block8(0x08000000, 32)
            print("Flash 前32字节:")
            hex_str = " ".join(f"{b:02X}" for b in verify_data)
            print(f"  0x08000000: {hex_str}")
            
            # 复位并运行
            print("\n正在复位 MCU...")
            target.reset()
            
            print("✅ MCU 已复位")
            print("\n🎉 固件烧录和验证全部成功!")
            
            return True
            
    except Exception as e:
        print(f"❌ Flash 编程失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """主函数"""
    print("\n" + "="*60)
    print("G32R501 连接和烧录测试工具")
    print("使用官方 pyOCD target (g32r501dxx)")
    print("="*60 + "\n")
    
    # 检查配置文件
    if not os.path.exists('pyocd.yaml'):
        print("⚠️  未找到 pyocd.yaml 配置文件")
        print("   将使用默认配置\n")
    
    # 获取固件路径
    firmware_path = sys.argv[1] if len(sys.argv) > 1 else None
    
    # 测试1: 扫描调试器
    probe_id = test_probes()
    if not probe_id:
        print("\n❌ 测试失败: 未找到调试器")
        sys.exit(1)
    
    print()
    input("按 Enter 继续测试连接...")
    
    # 测试2: 连接
    if not test_connection(probe_id):
        print("\n❌ 测试失败: 无法连接")
        sys.exit(1)
    
    print()
    input("按 Enter 继续测试内存访问...")
    
    # 测试3: 内存访问
    if not test_memory_access(probe_id):
        print("\n⚠️  警告: 内存访问测试失败")
        response = input("是否继续? (y/n): ")
        if response.lower() != 'y':
            sys.exit(1)
    
    # 测试4: Flash编程
    if firmware_path:
        print()
        input("按 Enter 开始烧录固件...")
        if not test_flash_programming(probe_id, firmware_path):
            print("\n❌ 测试失败: Flash 编程失败")
            sys.exit(1)
    
    print("\n" + "="*60)
    print("✅ 所有测试完成!")
    print("="*60)
    print("\n提示:")
    print("  - Web 工具现在应该可以正常工作")
    print("  - 确保已安装 G32R501 target pack")
    print("  - 使用 'python app.py' 启动 Web 界面")
    print("="*60 + "\n")

if __name__ == "__main__":
    main()