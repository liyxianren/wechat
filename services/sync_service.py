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

        # 优化：只清理db_storage目录而不是整个工作目录
        db_storage_dir = os.path.join(work_dir, 'db_storage')
        if os.path.exists(db_storage_dir):
            import shutil
            shutil.rmtree(db_storage_dir)
            self.logger.info("已清理旧的db_storage目录")
        elif os.path.exists(work_dir):
            # 如果只有工作目录，保留配置文件
            self.logger.info("工作目录已存在，保留现有配置")
        else:
            # 创建新目录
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
                # 优化验证过程 - 快速检查关键文件
                db_storage_dir = os.path.join(work_dir, 'db_storage')
                message_dir = os.path.join(db_storage_dir, 'message')

                if os.path.exists(message_dir):
                    # 使用更高效的文件检查方式
                    message_files = []
                    total_files = 0
                    valid_files = 0

                    try:
                        for entry in os.scandir(message_dir):
                            if entry.is_file() and entry.name.endswith('.db'):
                                total_files += 1
                                if entry.stat().st_size > 0:  # 使用stat避免重复打开文件
                                    valid_files += 1
                                    message_files.append(entry.name)
                    except OSError as e:
                        self.logger.warning(f"扫描目录时出错: {e}")

                    if valid_files > 0:
                        self.logger.info(f"数据解密完成 - 验证通过: {valid_files}/{total_files}个有效文件")
                        if message_files:
                            self.logger.info(f"示例文件: {', '.join(message_files[:3])}")
                        return True
                    else:
                        error_msg = f"解密失败: {total_files}个文件中没有有效的数据库文件"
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

    def stop_http_service(self):
        """停止Chatlog HTTP服务"""
        try:
            # 导入Flask应用的停止函数
            from app import stop_chatlog_service
            self.logger.info("正在停止Chatlog HTTP服务...")
            stop_chatlog_service()
            self.logger.info("Chatlog HTTP服务已停止")
            return True
        except Exception as e:
            self.logger.error(f"停止HTTP服务失败: {e}")
            return False

    def start_http_service(self, account_config, skip_decrypt=False):
        """启动Chatlog HTTP服务"""
        try:
            # 导入Flask应用的启动函数
            from app import start_chatlog_service
            self.logger.info("正在启动Chatlog HTTP服务...")
            result = start_chatlog_service(account_config, skip_decrypt=skip_decrypt)
            if result:
                self.logger.info("Chatlog HTTP服务启动成功")
                return True
            else:
                self.logger.error("Chatlog HTTP服务启动失败")
                return False
        except Exception as e:
            self.logger.error(f"启动HTTP服务失败: {e}")
            return False

    def perform_sync(self):
        """执行一次同步操作"""
        sync_start_time = datetime.now()
        self.logger.info(f"开始第 {self.sync_count + 1} 次数据同步...")

        # 性能监控变量
        step_times = {}

        try:
            step_start = datetime.now()
            # 1. 获取账号配置（包含数据目录、工作目录和密钥）
            account_config = self.get_account_config()
            if not account_config:
                error_msg = "无法获取账号配置"
                self.logger.error(error_msg)
                self.errors.append(error_msg)
                return False
            step_times['获取配置'] = (datetime.now() - step_start).total_seconds()

            step_start = datetime.now()
            # 2. 记录当前HTTP服务状态
            service_was_running = self.check_chatlog_service()
            self.logger.info(f"同步前Chatlog服务状态: {'运行中' if service_was_running else '未运行'}")
            step_times['检查服务状态'] = (datetime.now() - step_start).total_seconds()

            # 3. 如果服务正在运行，先停止它
            if service_was_running:
                step_start = datetime.now()
                if not self.stop_http_service():
                    self.logger.warning("停止HTTP服务失败，但继续执行数据同步")
                step_times['停止HTTP服务'] = (datetime.now() - step_start).total_seconds()

                        # 4. 解密数据（会更新数据库文件）
            step_start = datetime.now()
            if not self.decrypt_data(
                account_config['data_dir'],
                account_config['work_dir'],
                account_config['key']
            ):
                error_msg = "数据解密失败"
                self.logger.error(error_msg)
                self.errors.append(error_msg)
                return False
            step_times['解密数据'] = (datetime.now() - step_start).total_seconds()

            # 5. 重新启动HTTP服务使用新的数据
            if service_was_running:
                self.logger.info("数据已更新，正在重启HTTP服务...")

                step_start = datetime.now()
                # 使用skip_decrypt=True避免重复解密，提高性能
                if not self.start_http_service(account_config, skip_decrypt=True):
                    error_msg = "HTTP服务重启失败"
                    self.logger.error(error_msg)
                    self.errors.append(error_msg)
                    return False
                step_times['启动HTTP服务'] = (datetime.now() - step_start).total_seconds()

                # 6. 验证服务重启成功 (优化等待时间)
                step_start = datetime.now()
                self.logger.info("验证HTTP服务重启状态...")
                # 由于跳过了解密，服务启动更快，只需要等待更短的时间
                for attempt in range(5):  # 最多等待5次，每次0.5秒
                    time.sleep(0.5)
                    if self.check_chatlog_service():
                        self.logger.info(f"HTTP服务重启成功 (第{attempt + 1}次检查，耗时{(attempt + 1) * 0.5:.1f}秒)")
                        break
                else:
                    error_msg = "HTTP服务重启后验证失败"
                    self.logger.error(error_msg)
                    self.errors.append(error_msg)
                    return False
                step_times['验证服务'] = (datetime.now() - step_start).total_seconds()

            self.sync_count += 1
            self.last_sync_time = sync_start_time

            duration = (datetime.now() - sync_start_time).total_seconds()

            # 输出详细的性能统计
            self.logger.info(f"第 {self.sync_count} 次同步完成，总耗时: {duration:.2f}秒")
            if step_times:
                self.logger.info("各步骤耗时详情:")
                for step_name, step_time in step_times.items():
                    self.logger.info(f"  - {step_name}: {step_time:.2f}秒")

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
        # 计算下次同步时间：最后同步时间 + 同步间隔
        next_sync_time = None
        if self.running and self.last_sync_time:
            next_sync_time = (self.last_sync_time.timestamp() + self.sync_interval)
        elif self.running:
            # 如果还没有同步过，使用当前时间
            next_sync_time = datetime.now().timestamp() + self.sync_interval

        return {
            'running': self.running,
            'sync_count': self.sync_count,
            'last_sync_time': self.last_sync_time.isoformat() if self.last_sync_time else None,
            'next_sync_time': next_sync_time,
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