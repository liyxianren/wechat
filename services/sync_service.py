#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
微信数据同步服务
定时重新解密微信数据以保持数据同步
"""

import subprocess
import os
import time
import requests
import threading
from pathlib import Path
from datetime import datetime
import logging
from config import AccountManager

class WeChatSyncService:
    def __init__(self):
        self.running = False
        self.sync_thread = None
        self.sync_interval = 600  # 10分钟 = 600秒
        self.last_sync_time = None
        self.sync_count = 0
        self.errors = []
        
        # 设置日志
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
        
    def get_account_config(self):
        """获取当前账号配置"""
        account_config = AccountManager.get_current_account()
        if not account_config:
            error_msg = "未找到可用的微信账号配置"
            self.logger.error(error_msg)
            self.errors.append(error_msg)
            return None
        
        self.logger.info(f"使用已配置账号: {account_config['name']}")
        self.logger.info(f"数据目录: {account_config['data_dir']}")
        self.logger.info(f"工作目录: {account_config['work_dir']}")
        self.logger.info(f"密钥: {account_config['key'][:20]}...")
        
        return account_config

    def decrypt_data(self, data_dir, work_dir, key):
        """解密微信数据"""
        self.logger.info("开始解密数据...")
        
        # 删除旧的工作目录，避免0KB文件干扰
        if os.path.exists(work_dir):
            import shutil
            shutil.rmtree(work_dir)
            self.logger.info(f"已清理旧工作目录: {work_dir}")
        
        # 重新创建工作目录
        Path(work_dir).mkdir(parents=True, exist_ok=True)
        
        try:
            result = subprocess.run([
                './chatlog.exe', 'decrypt',
                '-k', key,
                '-d', data_dir,
                '-w', work_dir,
                '-v', '4',
                '-p', 'windows',
                '--debug'
            ], capture_output=True, text=True, timeout=120)
            
            if result.returncode == 0:
                # 验证解密结果 - 检查关键文件是否有内容
                db_storage_dir = os.path.join(work_dir, 'db_storage')
                message_dir = os.path.join(db_storage_dir, 'message')
                
                if os.path.exists(message_dir):
                    message_files = [f for f in os.listdir(message_dir) if f.endswith('.db')]
                    valid_files = []
                    
                    for file in message_files:
                        file_path = os.path.join(message_dir, file)
                        if os.path.getsize(file_path) > 0:
                            valid_files.append(f"{file}({os.path.getsize(file_path)}bytes)")
                    
                    if valid_files:
                        self.logger.info(f"数据解密完成 - 验证通过: {len(valid_files)}个有效文件")
                        self.logger.info(f"有效文件: {', '.join(valid_files[:3])}...")
                        return True
                    else:
                        error_msg = "解密失败: 解密文件都是0KB"
                        self.logger.error(error_msg)
                        self.errors.append(error_msg)
                        return False
                else:
                    error_msg = "解密失败: 未找到message目录"
                    self.logger.error(error_msg)
                    self.errors.append(error_msg)
                    return False
            else:
                error_msg = f"解密失败: {result.stderr}"
                self.logger.error(error_msg)
                self.logger.info(f"解密输出: {result.stdout}")
                self.errors.append(error_msg)
                return False
        except Exception as e:
            error_msg = f"解密异常: {e}"
            self.logger.error(error_msg)
            self.errors.append(error_msg)
            return False

    def check_chatlog_service(self):
        """检查Chatlog服务是否运行"""
        try:
            response = requests.get('http://localhost:5030/api/v1/contact', timeout=5)
            return response.status_code == 200
        except Exception:
            return False

    def perform_sync(self):
        """执行一次同步操作"""
        sync_start_time = datetime.now()
        self.logger.info(f"开始第 {self.sync_count + 1} 次数据同步...")
        
        try:
            # 1. 获取账号配置（包含数据目录、工作目录和密钥）
            account_config = self.get_account_config()
            if not account_config:
                error_msg = "无法获取账号配置"
                self.logger.error(error_msg)
                self.errors.append(error_msg)
                return False
            
            # 2. 解密数据
            if not self.decrypt_data(
                account_config['data_dir'], 
                account_config['work_dir'], 
                account_config['key']
            ):
                error_msg = "数据解密失败"
                self.logger.error(error_msg)
                self.errors.append(error_msg)
                return False
            
            # 4. 检查服务状态
            if not self.check_chatlog_service():
                self.logger.warning("Chatlog服务未运行，数据已更新但服务需要重启")
            
            self.sync_count += 1
            self.last_sync_time = sync_start_time
            
            duration = (datetime.now() - sync_start_time).total_seconds()
            self.logger.info(f"第 {self.sync_count} 次同步完成，耗时: {duration:.2f}秒")
            
            return True
            
        except Exception as e:
            error_msg = f"同步过程出错: {e}"
            self.logger.error(error_msg)
            self.errors.append(error_msg)
            return False

    def _sync_loop(self):
        """同步循环（在后台线程中运行）"""
        self.logger.info(f"启动微信数据同步服务，同步间隔: {self.sync_interval}秒")
        
        # 立即执行一次同步
        self.perform_sync()
        
        while self.running:
            try:
                # 等待指定时间间隔
                for _ in range(self.sync_interval):
                    if not self.running:
                        break
                    time.sleep(1)
                
                if self.running:
                    self.perform_sync()
                    
            except Exception as e:
                self.logger.error(f"同步循环异常: {e}")
                time.sleep(60)  # 出错后等待1分钟再继续

    def start(self):
        """启动同步服务"""
        if self.running:
            self.logger.warning("同步服务已在运行")
            return False
        
        self.running = True
        self.sync_thread = threading.Thread(target=self._sync_loop, daemon=True)
        self.sync_thread.start()
        
        self.logger.info("微信数据同步服务已启动")
        return True

    def stop(self):
        """停止同步服务"""
        if not self.running:
            self.logger.warning("同步服务未在运行")
            return False
        
        self.running = False
        if self.sync_thread and self.sync_thread.is_alive():
            self.sync_thread.join(timeout=10)
        
        self.logger.info("微信数据同步服务已停止")
        return True

    def get_status(self):
        """获取服务状态"""
        return {
            'running': self.running,
            'sync_count': self.sync_count,
            'last_sync_time': self.last_sync_time.isoformat() if self.last_sync_time else None,
            'next_sync_time': (datetime.now().timestamp() + self.sync_interval) if self.running else None,
            'sync_interval': self.sync_interval,
            'errors': self.errors[-10:],  # 只保留最近10个错误
            'chatlog_service_status': self.check_chatlog_service()
        }

    def set_sync_interval(self, minutes):
        """设置同步间隔（分钟）"""
        if minutes < 1:
            self.logger.error("同步间隔不能小于1分钟")
            return False
        
        self.sync_interval = minutes * 60
        self.logger.info(f"同步间隔已设置为: {minutes}分钟")
        return True

# 全局同步服务实例
sync_service = WeChatSyncService()