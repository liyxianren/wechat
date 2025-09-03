#!/usr/bin/env python3
"""
微信账号自动检测和配置工具
用于自动发现微信数据目录、获取解密密钥并配置账号
"""

import os
import re
import subprocess
import json
import sys
from pathlib import Path
from typing import List, Dict, Optional, Tuple

class WeChatAccountDetector:
    """微信账号检测器"""
    
    def __init__(self):
        self.chatlog_exe = "./chatlog.exe"
        
        # 常见的微信数据存储路径
        self.wechat_paths = [
            os.path.expanduser("~/Documents/WeChat Files"),
            "C:\\Users\\{username}\\Documents\\WeChat Files",
            "C:\\Users\\{username}\\AppData\\Roaming\\Tencent\\WeChat\\WeChat Files",
            "C:\\Users\\{username}\\xwechat_files",
            "D:\\WeChat Files",
            "E:\\WeChat Files",
        ]
    
    def get_current_username(self) -> str:
        """获取当前Windows用户名"""
        return os.getenv('USERNAME', 'Administrator')
    
    def find_wechat_directories(self) -> List[str]:
        """查找所有可能的微信数据目录"""
        username = self.get_current_username()
        found_paths = []
        
        for path_template in self.wechat_paths:
            path = path_template.format(username=username)
            if os.path.exists(path):
                found_paths.append(path)
        
        return found_paths
    
    def scan_wxid_directories(self, base_path: str) -> List[Dict[str, str]]:
        """扫描基础路径下的所有wxid目录"""
        wxid_dirs = []
        
        try:
            for item in os.listdir(base_path):
                item_path = os.path.join(base_path, item)
                
                if os.path.isdir(item_path):
                    # 检查是否为wxid格式的目录
                    if (item.startswith('wxid_') or 
                        re.match(r'^[a-zA-Z0-9_]+$', item) and len(item) > 10):
                        
                        # 检查是否包含微信数据文件
                        if self.contains_wechat_data(item_path):
                            wxid_dirs.append({
                                'wxid': item,
                                'path': item_path,
                                'size': self.get_directory_size(item_path)
                            })
        
        except PermissionError:
            print(f"权限不足，无法访问 {base_path}")
        except Exception as e:
            print(f"扫描目录时出错: {e}")
        
        return wxid_dirs
    
    def contains_wechat_data(self, path: str) -> bool:
        """检查目录是否包含微信数据文件"""
        required_files = ['Msg', 'MediaMSG', 'Contact']
        
        try:
            for file_name in required_files:
                for root, dirs, files in os.walk(path):
                    if file_name in dirs:
                        return True
                    # 也检查是否有以此为前缀的.db文件
                    for f in files:
                        if f.startswith(file_name) and f.endswith('.db'):
                            return True
        except:
            pass
        
        return False
    
    def get_directory_size(self, path: str) -> int:
        """获取目录大小（MB）"""
        total_size = 0
        try:
            for root, dirs, files in os.walk(path):
                for file in files:
                    file_path = os.path.join(root, file)
                    if os.path.exists(file_path):
                        total_size += os.path.getsize(file_path)
        except:
            pass
        
        return total_size // (1024 * 1024)  # 转换为MB
    
    def get_wechat_key(self, wxid: str = None) -> Optional[str]:
        """获取微信解密密钥"""
        print("正在获取微信解密密钥...")
        print("请确保微信客户端正在运行")
        
        try:
            # 执行chatlog key命令
            cmd = [self.chatlog_exe, "key"]
            if wxid:
                # 如果需要指定特定进程ID，可以在这里添加逻辑
                pass
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
                cwd=os.path.dirname(os.path.abspath(__file__))
            )
            
            if result.returncode == 0:
                # 解析输出以获取密钥
                output = result.stdout.strip()
                # 查找类似这样的密钥格式：64位十六进制字符串
                key_match = re.search(r'([a-fA-F0-9]{64})', output)
                if key_match:
                    return key_match.group(1)
                
                print("命令执行成功，但未找到密钥格式")
                print("输出内容：", output)
                
            else:
                print("获取密钥失败：", result.stderr)
                
        except subprocess.TimeoutExpired:
            print("获取密钥超时，请确保微信正在运行")
        except Exception as e:
            print(f"获取密钥时发生错误：{e}")
        
        return None
    
    def decrypt_account_data(self, data_dir: str, work_dir: str, key: str) -> bool:
        """解密账号数据"""
        print(f"正在解密账号数据...")
        print(f"数据目录: {data_dir}")
        print(f"工作目录: {work_dir}")
        
        # 确保工作目录存在
        os.makedirs(work_dir, exist_ok=True)
        
        try:
            cmd = [
                self.chatlog_exe, "decrypt",
                "--data-dir", data_dir,
                "--work-dir", work_dir,
                "--key", key,
                "--version", "4",
                "--platform", "windows"
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60,
                cwd=os.path.dirname(os.path.abspath(__file__))
            )
            
            if result.returncode == 0:
                print("✅ 数据解密成功")
                return True
            else:
                print("❌ 数据解密失败：", result.stderr)
                return False
                
        except subprocess.TimeoutExpired:
            print("解密过程超时")
            return False
        except Exception as e:
            print(f"解密过程中发生错误：{e}")
            return False
    
    def test_account_setup(self, data_dir: str, work_dir: str) -> bool:
        """测试账号配置是否正确"""
        print("正在测试账号配置...")
        
        try:
            # 使用临时端口启动HTTP服务进行测试
            cmd = [
                self.chatlog_exe, "server",
                "--addr", "127.0.0.1:5032",
                "--data-dir", data_dir,
                "--work-dir", work_dir,
                "--version", "4",
                "--platform", "windows"
            ]
            
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=os.path.dirname(os.path.abspath(__file__))
            )
            
            # 等待服务启动
            import time
            time.sleep(3)
            
            # 测试API
            try:
                import requests
                response = requests.get("http://127.0.0.1:5032/api/v1/contact", timeout=5)
                success = response.status_code == 200
            except:
                success = False
            
            # 停止测试服务
            process.terminate()
            
            if success:
                print("✅ 账号配置测试成功")
            else:
                print("❌ 账号配置测试失败")
            
            return success
            
        except Exception as e:
            print(f"测试过程中发生错误：{e}")
            return False

class AccountConfigManager:
    """账号配置管理器"""
    
    def __init__(self, config_file: str = "config.py"):
        self.config_file = config_file
    
    def add_account_to_config(self, account_key: str, account_name: str, 
                            data_dir: str, work_dir: str, key: str) -> bool:
        """将新账号添加到配置文件"""
        print(f"正在添加账号到配置文件: {account_name}")
        
        try:
            # 读取当前配置文件
            with open(self.config_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 构建新账号配置
            new_account_config = f'''
        '{account_key}': {{
            'name': '{account_name}',
            'data_dir': r'{data_dir}',
            'work_dir': r'{work_dir}',
            'key': '{key}'
        }},'''
            
            # 查找ACCOUNTS字典的位置并插入新配置
            accounts_pattern = r'(ACCOUNTS\s*=\s*\{[^}]*)(})'
            match = re.search(accounts_pattern, content, re.DOTALL)
            
            if match:
                # 在ACCOUNTS字典中添加新账号
                before_closing = match.group(1)
                after_closing = content[match.end():]
                
                # 检查是否已有该账号
                if f"'{account_key}'" in before_closing:
                    print(f"账号 {account_key} 已存在，将更新配置")
                    # 移除现有配置
                    existing_pattern = rf"'{account_key}':\s*\{{[^}}]*}},?"
                    before_closing = re.sub(existing_pattern, '', before_closing, flags=re.DOTALL)
                
                new_content = before_closing + new_account_config + '\n    }' + after_closing[1:]
                
                # 写入更新后的配置文件
                with open(self.config_file, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                
                print(f"✅ 账号 {account_name} 已添加到配置文件")
                return True
            else:
                print("❌ 无法找到ACCOUNTS配置块")
                return False
                
        except Exception as e:
            print(f"添加账号配置时发生错误：{e}")
            return False

def main():
    """主函数"""
    print("=== 微信账号自动检测和配置工具 ===\n")
    
    detector = WeChatAccountDetector()
    config_manager = AccountConfigManager()
    
    # 1. 查找微信数据目录
    print("1. 正在查找微信数据目录...")
    wechat_dirs = detector.find_wechat_directories()
    
    if not wechat_dirs:
        print("❌ 未找到微信数据目录")
        print("请确保微信已安装并运行过")
        return
    
    print(f"找到 {len(wechat_dirs)} 个可能的微信数据目录：")
    for i, dir_path in enumerate(wechat_dirs, 1):
        print(f"  {i}. {dir_path}")
    
    # 2. 扫描所有wxid目录
    all_accounts = []
    for base_dir in wechat_dirs:
        print(f"\n2. 正在扫描 {base_dir} 中的账号...")
        wxid_dirs = detector.scan_wxid_directories(base_dir)
        
        for wxid_info in wxid_dirs:
            wxid_info['base_dir'] = base_dir
            all_accounts.append(wxid_info)
            print(f"  找到账号: {wxid_info['wxid']} (大小: {wxid_info['size']}MB)")
    
    if not all_accounts:
        print("❌ 未找到任何微信账号数据")
        return
    
    print(f"\n总共找到 {len(all_accounts)} 个微信账号")
    
    # 3. 让用户选择要配置的账号
    print("\n请选择要配置的账号:")
    for i, account in enumerate(all_accounts, 1):
        print(f"  {i}. {account['wxid']} (大小: {account['size']}MB)")
    
    try:
        choice = int(input("\n请输入账号编号: ")) - 1
        if choice < 0 or choice >= len(all_accounts):
            print("❌ 无效选择")
            return
    except ValueError:
        print("❌ 请输入有效数字")
        return
    
    selected_account = all_accounts[choice]
    print(f"\n已选择账号: {selected_account['wxid']}")
    
    # 4. 获取解密密钥
    print("\n3. 正在获取解密密钥...")
    key = detector.get_wechat_key(selected_account['wxid'])
    
    if not key:
        print("❌ 无法获取解密密钥")
        print("请确保:")
        print("  1. 微信客户端正在运行")
        print("  2. 已登录目标账号")
        print("  3. chatlog.exe 文件存在且可执行")
        return
    
    print(f"✅ 成功获取解密密钥: {key}")
    
    # 5. 设置工作目录
    work_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", selected_account['wxid'])
    print(f"\n4. 设置工作目录: {work_dir}")
    
    # 6. 解密数据
    print("\n5. 正在解密数据...")
    if not detector.decrypt_account_data(selected_account['path'], work_dir, key):
        print("❌ 数据解密失败")
        return
    
    # 7. 测试配置
    print("\n6. 正在测试配置...")
    if not detector.test_account_setup(selected_account['path'], work_dir):
        print("❌ 配置测试失败")
        return
    
    # 8. 添加到配置文件
    print("\n7. 正在添加到配置文件...")
    account_name = input(f"请输入账号显示名称 (默认: {selected_account['wxid']}): ").strip()
    if not account_name:
        account_name = selected_account['wxid']
    
    account_key = selected_account['wxid'].replace('wxid_', '').replace('@', '_')
    
    if config_manager.add_account_to_config(
        account_key, account_name, 
        selected_account['path'], work_dir, key
    ):
        print(f"\n🎉 账号配置完成！")
        print(f"账号名称: {account_name}")
        print(f"账号标识: {account_key}")
        print(f"数据目录: {selected_account['path']}")
        print(f"工作目录: {work_dir}")
        print("\n你现在可以在web界面中切换到这个账号了！")
    else:
        print("❌ 添加账号配置失败")

if __name__ == "__main__":
    main()