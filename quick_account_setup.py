#!/usr/bin/env python3
"""
快速微信账号配置工具 - 非交互模式
用于快速发现和配置微信账号
"""

import os
import sys
import subprocess
from account_setup import WeChatAccountDetector, AccountConfigManager

def quick_setup():
    """快速设置最大的微信账号"""
    print("=== 快速微信账号配置 ===\n")
    
    detector = WeChatAccountDetector()
    config_manager = AccountConfigManager()
    
    # 查找所有账号
    print("1. 扫描微信账号...")
    wechat_dirs = detector.find_wechat_directories()
    
    all_accounts = []
    for base_dir in wechat_dirs:
        wxid_dirs = detector.scan_wxid_directories(base_dir)
        for wxid_info in wxid_dirs:
            wxid_info['base_dir'] = base_dir
            all_accounts.append(wxid_info)
    
    if not all_accounts:
        print("❌ 未找到微信账号")
        return
    
    # 按大小排序，选择最大的账号
    all_accounts.sort(key=lambda x: x['size'], reverse=True)
    largest_account = all_accounts[0]
    
    print(f"发现 {len(all_accounts)} 个账号，自动选择最大的:")
    print(f"账号: {largest_account['wxid']} (大小: {largest_account['size']}MB)")
    print(f"路径: {largest_account['path']}")
    
    # 检查是否已在配置中
    config_key = largest_account['wxid'].replace('wxid_', '').replace('@', '_')
    
    # 设置工作目录
    work_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", largest_account['wxid'])
    
    print(f"\n2. 账号信息:")
    print(f"   WXID: {largest_account['wxid']}")
    print(f"   数据目录: {largest_account['path']}")
    print(f"   工作目录: {work_dir}")
    print(f"   配置键名: {config_key}")
    
    # 如果需要获取密钥（这部分需要微信运行）
    print(f"\n3. 如需获取密钥，请确保微信正在运行，然后执行:")
    print(f"   ./chatlog.exe key")
    
    # 提供完整的配置示例
    print(f"\n4. 配置示例 (添加到config.py的ACCOUNTS字典中):")
    print(f"   '{config_key}': {{")
    print(f"       'name': '{largest_account['wxid']}',")
    print(f"       'data_dir': r'{largest_account['path']}',")
    print(f"       'work_dir': r'{work_dir}',")
    print(f"       'key': 'YOUR_KEY_HERE'  # 需要运行 chatlog.exe key 获取")
    print(f"   }},")
    
    return {
        'wxid': largest_account['wxid'],
        'data_dir': largest_account['path'],
        'work_dir': work_dir,
        'config_key': config_key
    }

if __name__ == "__main__":
    result = quick_setup()
    if result:
        print(f"\n✅ 检测完成！")
        print(f"接下来:")
        print(f"1. 确保微信运行并登录到账号: {result['wxid']}")
        print(f"2. 运行: ./chatlog.exe key  # 获取解密密钥")
        print(f"3. 将获取到的密钥添加到config.py配置中")
        print(f"4. 重启Flask应用即可使用新账号")