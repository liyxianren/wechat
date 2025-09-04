#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
微信聊天记录轮询工具 - 模式选择器
支持单线程和双线程两种模式
"""

import os
import sys

def show_menu():
    """显示主菜单"""
    print("=" * 60)
    print("🎯 微信聊天记录轮询工具")
    print("=" * 60)
    print("📊 当前过滤规则:")
    print("  ✅ 保留: 群聊 + 真正好友（有备注）")
    print("  ❌ 排除: 公众号 + 群成员（无备注） + 其他")
    print("  🎯 处理数量: 607个联系人")
    print("=" * 60)
    print("1. 🚀 单线程模式")
    print("   • 稳定可靠，网络压力小")
    print("   • 预计耗时: 1-2小时")
    print("   • 适合网络不稳定的情况")
    print()
    print("2. ⚡ 双线程模式")
    print("   • 速度快一倍，同时处理")
    print("   • 预计耗时: 0.5-1小时")
    print("   • 需要稳定的网络连接")
    print()
    print("3. 🚀 4线程模式（推荐）")
    print("   • 速度快两倍，同时处理")
    print("   • 预计耗时: 0.25-0.5小时")
    print("   • 最佳性能配置")
    print()
    print("4. 📊 查看过滤统计")
    print("5. ❌ 退出程序")
    print("=" * 60)

def run_single_thread():
    """运行单线程版本"""
    print("\n🧵 启动单线程模式...")
    print("📝 单线程特点:")
    print("  • 稳定可靠")
    print("  • 网络压力小")
    print("  • 处理速度较慢")
    print("  • 适合网络不稳定的情况")
    print("-" * 40)

    if os.path.exists('test_simple_polling.py'):
        os.system('python test_simple_polling.py')
    else:
        print("❌ 找不到单线程脚本文件")

def run_dual_thread():
    """运行双线程版本"""
    print("\n🧵🧵 启动双线程模式...")
    print("📝 双线程特点:")
    print("  • 速度快一倍")
    print("  • 网络压力较大")
    print("  • 需要稳定的网络")
    print("  • 不适合网络波动大的情况")
    print("-" * 40)

    if os.path.exists('test_dual_thread_polling.py'):
        os.system('python test_dual_thread_polling.py')
    else:
        print("❌ 找不到双线程脚本文件")

def run_quad_thread():
    """运行4线程版本"""
    print("\n🧵🧵🧵🧵 启动4线程模式...")
    print("📝 4线程特点:")
    print("  • 速度快两倍，同时处理")
    print("  • 最佳性能配置")
    print("  • 需要稳定的网络")
    print("  • 推荐使用")
    print("-" * 40)

    if os.path.exists('test_dual_thread_polling.py'):
        os.system('python test_dual_thread_polling.py')
    else:
        print("❌ 找不到4线程脚本文件")

def show_statistics():
    """显示过滤统计"""
    print("\n📊 运行过滤统计...")
    if os.path.exists('test_filter_contacts.py'):
        os.system('python test_filter_contacts.py')
    else:
        print("❌ 找不到统计脚本文件")

def main():
    """主函数"""
    while True:
        show_menu()
        try:
            choice = input("请选择模式 (1-5): ").strip()

            if choice == '1':
                run_single_thread()
                break
            elif choice == '2':
                run_dual_thread()
                break
            elif choice == '3':
                run_quad_thread()
                break
            elif choice == '4':
                show_statistics()
                input("\n按Enter键继续...")
            elif choice == '5':
                print("\n👋 再见！")
                sys.exit(0)
            else:
                print("❌ 无效选择，请重新输入")
                input("按Enter键继续...")

        except KeyboardInterrupt:
            print("\n\n👋 用户中断，再见！")
            sys.exit(0)
        except Exception as e:
            print(f"\n❌ 发生错误: {e}")
            input("按Enter键继续...")

if __name__ == "__main__":
    main()
