import os
import subprocess
import json
import re
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from config import Config

class FirstTimeSetupService:
    """首次配置服务"""
    
    def __init__(self):
        self.chatlog_exe = "./chatlog.exe"
        self.setup_complete_file = "setup_complete.flag"
    
    def is_setup_required(self) -> bool:
        """检查是否需要首次配置"""
        # 如果没有配置标记文件，肯定需要配置
        if not os.path.exists(self.setup_complete_file):
            return True
        
        # 如果有配置标记文件，但是没有任何账号，也需要重新配置
        try:
            from config import AccountManager
            return not AccountManager.has_accounts()
        except:
            # 如果导入失败，返回需要配置
            return True
    
    def get_common_wechat_paths(self) -> List[str]:
        """获取常见的微信数据路径"""
        username = os.getenv('USERNAME', 'Administrator')
        
        # 常见的微信数据路径
        paths = [
            # C盘常见路径
            f"C:\\Users\\{username}\\Documents\\WeChat Files",
            f"C:\\Users\\{username}\\AppData\\Roaming\\Tencent\\WeChat\\WeChat Files", 
            f"C:\\Users\\{username}\\xwechat_files",
            
            # 其他盘符的常见路径
            "D:\\WeChat Files",
            "E:\\WeChat Files",
            "F:\\WeChat Files",
            f"D:\\Users\\{username}\\Documents\\WeChat Files",
            f"E:\\Users\\{username}\\Documents\\WeChat Files",
            f"D:\\微信数据\\WeChat Files",
            f"E:\\微信数据\\WeChat Files",
            f"D:\\{username}\\WeChat Files",
            f"E:\\{username}\\WeChat Files",
            
            # xwechat_files在其他盘符
            f"D:\\Users\\{username}\\xwechat_files",
            f"E:\\Users\\{username}\\xwechat_files",
            "D:\\xwechat_files",
            "E:\\xwechat_files",
        ]
        
        # 只返回存在的路径
        return [p for p in paths if os.path.exists(p)]
    
    def scan_directory_for_accounts(self, directory: str) -> List[Dict[str, any]]:
        """扫描指定目录下的微信账号"""
        accounts = []
        
        try:
            if not os.path.exists(directory):
                return accounts
                
            for item in os.listdir(directory):
                item_path = os.path.join(directory, item)
                
                if os.path.isdir(item_path):
                    # 简化逻辑：显示所有子目录，让用户自己选择
                    # 只过滤明显不是微信账号的目录
                    if not item.startswith('.') and item not in ['Backup', 'all_users', 'WMPF']:
                        account_info = self._analyze_account_dir(item, item_path)
                        if account_info:
                            accounts.append(account_info)
        
        except PermissionError:
            print(f"无权限访问目录: {directory}")
        except Exception as e:
            print(f"扫描目录时出错: {e}")
        
        return accounts
    
    def _is_wechat_account_dir(self, name: str, path: str) -> bool:
        """判断是否为微信账号目录"""
        # 简化检查：只要不是明显的系统目录就允许
        excluded_dirs = {'.', '..', 'Backup', 'all_users', 'WMPF', 'config', 'cache', 'temp'}
        
        if name in excluded_dirs or name.startswith('.'):
            return False
            
        # 如果是目录就认为是候选账号目录
        return os.path.isdir(path)
    
    def _analyze_account_dir(self, name: str, path: str) -> Optional[Dict[str, any]]:
        """分析账号目录信息"""
        try:
            # 计算目录大小
            size_mb = self._get_directory_size_mb(path)
            
            # 获取最后修改时间
            mtime = os.path.getmtime(path)
            
            # 检查数据库文件数量
            db_count = 0
            for root, dirs, files in os.walk(path):
                db_count += len([f for f in files if f.endswith('.db')])
                if db_count > 10:  # 限制搜索深度
                    break
            
            return {
                'wxid': name,
                'name': name,
                'path': path,
                'size_mb': size_mb,
                'db_count': db_count,
                'last_modified': mtime,
                'display_name': f"{name} ({size_mb}MB, {db_count}个数据库)"
            }
        
        except Exception as e:
            print(f"分析账号目录出错: {e}")
            return None
    
    def _get_directory_size_mb(self, path: str) -> int:
        """获取目录大小（MB）"""
        total_size = 0
        try:
            for root, dirs, files in os.walk(path):
                for file in files:
                    try:
                        file_path = os.path.join(root, file)
                        if os.path.exists(file_path):
                            total_size += os.path.getsize(file_path)
                    except:
                        continue
                        
                # 限制大目录的扫描深度
                if total_size > 10 * 1024 * 1024 * 1024:  # 10GB
                    break
        except:
            pass
        
        return total_size // (1024 * 1024)
    
    def extract_wechat_key(self) -> Tuple[bool, str]:
        """提取微信解密密钥"""
        try:
            print("正在提取微信解密密钥...")
            
            result = subprocess.run(
                [self.chatlog_exe, "key"],
                capture_output=True,
                text=True,
                timeout=600,  # 增加到10分钟（600秒）
                cwd=os.path.dirname(os.path.abspath(__file__ + "/../"))
            )
            
            if result.returncode == 0:
                # 解析输出获取密钥
                output = result.stdout + result.stderr
                
                # 查找64位十六进制密钥
                key_pattern = r'([a-fA-F0-9]{64})'
                matches = re.findall(key_pattern, output)
                
                if matches:
                    key = matches[0]
                    return True, key
                else:
                    return False, "未在输出中找到有效密钥格式"
            else:
                error_msg = result.stderr or "未知错误"
                return False, f"密钥提取失败: {error_msg}"
                
        except subprocess.TimeoutExpired:
            return False, "密钥提取超时，请确保微信正在运行"
        except FileNotFoundError:
            return False, f"找不到chatlog.exe文件"
        except Exception as e:
            return False, f"密钥提取过程出错: {str(e)}"
    
    def test_decrypt_and_server(self, data_dir: str, work_dir: str, key: str) -> Tuple[bool, str]:
        """测试解密和服务启动"""
        try:
            # 创建工作目录
            os.makedirs(work_dir, exist_ok=True)
            
            print(f"测试解密: {data_dir} -> {work_dir}")
            
            # 1. 测试解密
            decrypt_result = subprocess.run([
                self.chatlog_exe, "decrypt",
                "--data-dir", data_dir,
                "--work-dir", work_dir,
                "--key", key,
                "--version", "4",
                "--platform", "windows"
            ], capture_output=True, text=True, timeout=600,  # 增加到10分钟
               cwd=os.path.dirname(os.path.abspath(__file__ + "/../")))
            
            if decrypt_result.returncode != 0:
                return False, f"解密失败: {decrypt_result.stderr}"
            
            # 2. 测试服务启动（使用临时端口）
            print("测试HTTP服务启动...")
            server_process = subprocess.Popen([
                self.chatlog_exe, "server",
                "--addr", "127.0.0.1:5033",  # 使用临时端口
                "--data-dir", data_dir,
                "--work-dir", work_dir,
                "--version", "4",
                "--platform", "windows"
            ], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
               cwd=os.path.dirname(os.path.abspath(__file__ + "/../")))
            
            # 等待服务启动并测试
            import time
            import requests
            
            api_success = False
            error_msg = "未知错误"
            
            # 最多等待30秒，每5秒测试一次
            for attempt in range(6):  # 6次尝试，共30秒
                time.sleep(5)
                try:
                    response = requests.get("http://127.0.0.1:5033/api/v1/contact", timeout=3)
                    if response.status_code == 200:
                        api_success = True
                        break
                except requests.exceptions.ConnectionError:
                    error_msg = "服务连接失败"
                    continue
                except requests.exceptions.Timeout:
                    error_msg = "服务响应超时"
                    continue
                except Exception as e:
                    error_msg = f"API调用异常: {str(e)}"
                    continue
            
            # 获取服务进程输出（用于调试）
            try:
                stdout, stderr = server_process.communicate(timeout=1)
                if stderr:
                    error_msg += f" 服务错误: {stderr.decode('utf-8', errors='ignore')}"
            except:
                pass
            
            # 停止测试服务
            try:
                server_process.terminate()
                server_process.wait(timeout=5)
            except:
                try:
                    server_process.kill()
                except:
                    pass
            
            if api_success:
                return True, "配置测试成功"
            else:
                return False, f"HTTP服务测试失败: {error_msg}"
                
        except subprocess.TimeoutExpired:
            return False, "解密过程超时"
        except Exception as e:
            return False, f"测试过程出错: {str(e)}"
    
    def save_account_config(self, wxid: str, name: str, data_dir: str, key: str) -> Tuple[bool, str]:
        """保存账号配置到config.py"""
        try:
            # 生成工作目录路径
            work_dir = os.path.join(os.path.dirname(os.path.abspath(__file__ + "/../")), "data", wxid)
            
            # 生成配置键
            config_key = wxid.replace('wxid_', '').replace('@', '_')
            
            # 使用AccountManager添加账号到内存
            from config import AccountManager
            AccountManager.add_account(config_key, name, data_dir, work_dir, key)
            
            # 重新生成完整的config.py文件内容
            config_content = f'''import os

class Config:
    SECRET_KEY = 'your-secret-key-here'
    DEEPSEEK_API_KEY = os.getenv('DEEPSEEK_API_KEY', 'sk-d6f1e21b9c14466f916839ccff593d42')
    DEEPSEEK_BASE_URL = 'https://api.deepseek.com/v1'
    CHATLOG_API_V1 = 'http://localhost:5030/api/v1'
    
    # Flask应用配置
    APP_HOST = '127.0.0.1'
    APP_PORT = 5000
    DEBUG = True

# 支持多个微信账号
ACCOUNTS = {{'''
            
            # 添加所有账号配置
            from config import Config
            for account_key, account_data in Config.ACCOUNTS.items():
                config_content += f'''
    '{account_key}': {{
        'name': '{account_data['name']}',
        'data_dir': r'{account_data['data_dir']}',
        'work_dir': r'{account_data['work_dir']}',
        'key': '{account_data['key']}'
    }},'''
            
            config_content += '''
}

# 当前激活的账号
Config.CURRENT_ACCOUNT = None
Config.ACCOUNTS = ACCOUNTS

# 动态账号管理器
class AccountManager:
    @staticmethod
    def get_current_account():
        """获取当前激活的账号，如果没有则返回第一个可用账号"""
        if Config.CURRENT_ACCOUNT:
            return Config.CURRENT_ACCOUNT
        
        # 如果没有当前账号，尝试使用第一个可用账号
        if Config.ACCOUNTS:
            first_account_key = list(Config.ACCOUNTS.keys())[0]
            Config.CURRENT_ACCOUNT = Config.ACCOUNTS[first_account_key]
            return Config.CURRENT_ACCOUNT
        
        return None
    
    @staticmethod
    def has_accounts():
        """检查是否有配置的账号"""
        return len(Config.ACCOUNTS) > 0
    
    @staticmethod
    def switch_account(account_key):
        if account_key in Config.ACCOUNTS:
            Config.CURRENT_ACCOUNT = Config.ACCOUNTS[account_key]
            return True
        return False
    
    @staticmethod
    def get_all_accounts():
        return Config.ACCOUNTS
    
    @staticmethod
    def add_account(account_key, name, data_dir, work_dir, key):
        """添加新账号，如果是第一个账号则自动设为当前账号"""
        Config.ACCOUNTS[account_key] = {
            'name': name,
            'data_dir': data_dir,
            'work_dir': work_dir,
            'key': key
        }
        
        # 如果是第一个账号，自动设为当前账号
        if Config.CURRENT_ACCOUNT is None:
            Config.CURRENT_ACCOUNT = Config.ACCOUNTS[account_key]
        
        return True'''
            
            # 写入文件
            with open("config.py", 'w', encoding='utf-8') as f:
                f.write(config_content)
                
            return True, f"配置已保存，账号键: {config_key}"
                
        except Exception as e:
            return False, f"保存配置时出错: {str(e)}"
    
    def complete_setup(self) -> bool:
        """标记配置完成"""
        try:
            import datetime
            with open(self.setup_complete_file, 'w') as f:
                f.write(f"Setup completed at: {datetime.datetime.now()}")
            return True
        except:
            return False
    
    def get_setup_status(self) -> Dict[str, any]:
        """获取配置状态信息"""
        return {
            'setup_required': self.is_setup_required(),
            'chatlog_exe_exists': os.path.exists(self.chatlog_exe),
            'common_paths': self.get_common_wechat_paths()
        }