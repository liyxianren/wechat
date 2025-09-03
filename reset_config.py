#!/usr/bin/env python3
"""
配置重置脚本
用于清理所有用户配置，重新进入首次配置模式
"""

import os
import shutil
import re

def reset_configuration():
    """重置所有配置"""
    print("=== 微信聊天记录分析工具 - 配置重置 ===\n")
    
    # 1. 删除setup完成标记
    setup_flag = "setup_complete.flag"
    if os.path.exists(setup_flag):
        os.remove(setup_flag)
        print("✅ 已删除配置完成标记")
    
    # 2. 清理config.py中的账号配置
    config_file = "config.py"
    if os.path.exists(config_file):
        with open(config_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 使用正则表达式移除ACCOUNTS字典中的用户配置
        # 保留default账号，移除其他自定义账号
        pattern = r"(\s+)('[^']+'):\s*\{[^}]*'key':[^}]*\},"
        
        # 查找所有非default的账号配置
        matches = re.findall(pattern, content)
        user_accounts_found = False
        
        for indent, account_key in matches:
            if account_key != "'default'":
                user_accounts_found = True
                # 移除这个账号配置
                account_pattern = rf"{re.escape(indent)}{re.escape(account_key)}:\s*\{{[^}}]*\}},"
                content = re.sub(account_pattern, '', content, flags=re.DOTALL)
        
        if user_accounts_found:
            with open(config_file, 'w', encoding='utf-8') as f:
                f.write(content)
            print("✅ 已清理config.py中的用户账号配置")
        else:
            print("ℹ️  config.py中没有找到用户账号配置")
    
    # 3. 清理数据目录
    data_dir = "data"
    if os.path.exists(data_dir):
        try:
            shutil.rmtree(data_dir)
            print("✅ 已清理数据目录")
        except Exception as e:
            print(f"⚠️  清理数据目录时出错: {e}")
    
    # 4. 清理解密数据目录
    decrypted_dir = "decrypted_data"
    if os.path.exists(decrypted_dir):
        try:
            shutil.rmtree(decrypted_dir)
            print("✅ 已清理解密数据目录")
        except Exception as e:
            print(f"⚠️  清理解密数据目录时出错: {e}")
    
    print(f"\n🎉 配置重置完成！")
    print(f"现在重新启动应用将进入首次配置模式。")
    print(f"运行: python app.py")

if __name__ == "__main__":
    try:
        confirm = input("确定要重置所有配置吗？这将删除所有账号设置和数据。(y/N): ")
        if confirm.lower() in ['y', 'yes', '是']:
            reset_configuration()
        else:
            print("操作已取消")
    except KeyboardInterrupt:
        print("\n操作已取消") 