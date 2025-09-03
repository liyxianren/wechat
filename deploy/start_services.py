#!/usr/bin/env python3
"""
微信聊天记录总结工具 - 服务启动脚本
自动启动 chatlog 服务和 Flask 应用
"""

import subprocess
import time
import sys
import os
import signal
import requests
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

class ServiceManager:
    def __init__(self):
        self.chatlog_process = None
        self.flask_process = None
        self.chatlog_port = 5030
        self.flask_port = 5000
        self.chatlog_command = None  # 存储chatlog命令路径
        
    def check_chatlog_installed(self):
        """检查chatlog是否已安装"""
        try:
            # 检查多个可能的chatlog路径
            chatlog_paths = ['./chatlog.exe', 'chatlog.exe', 'chatlog']
            
            for path in chatlog_paths:
                try:
                    result = subprocess.run([path, '--version'], 
                                          capture_output=True, text=True, timeout=10)
                    if result.returncode == 0:
                        self.chatlog_command = path  # 保存有效的命令路径
                        return True
                except:
                    continue
            return False
        except:
            return False
    
    def check_port_available(self, port):
        """检查端口是否可用"""
        try:
            response = requests.get(f'http://localhost:{port}', timeout=5)
            return False  # 端口被占用
        except:
            return True  # 端口可用
    
    def start_chatlog_service(self):
        """启动chatlog服务"""
        print("🚀 启动 Chatlog 服务...")
        
        if not self.check_chatlog_installed():
            print("❌ 错误: 未找到 chatlog 程序")
            print("请先安装 chatlog:")
            print("  方法1: 从 https://github.com/sjzar/chatlog/releases 下载")
            print("  方法2: 使用 go install github.com/sjzar/chatlog@latest")
            return False
        
        if not self.check_port_available(self.chatlog_port):
            print(f"⚠️  端口 {self.chatlog_port} 已被占用，可能 chatlog 服务已在运行")
            return True
        
        try:
            # 启动chatlog服务
            chatlog_cmd = self.chatlog_command or './chatlog.exe'
            self.chatlog_process = subprocess.Popen(
                [chatlog_cmd, 'server'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # 等待服务启动
            print("⏳ 等待 Chatlog 服务启动...")
            for i in range(30):  # 最多等待30秒
                try:
                    response = requests.get(f'http://localhost:{self.chatlog_port}/api/v1/contact', timeout=2)
                    if response.status_code == 200:
                        print("✅ Chatlog 服务启动成功")
                        return True
                except:
                    pass
                time.sleep(1)
                print(f"   等待中... ({i+1}/30)")
            
            print("❌ Chatlog 服务启动超时")
            return False
            
        except Exception as e:
            print(f"❌ 启动 Chatlog 服务失败: {e}")
            return False
    
    def start_flask_app(self):
        """启动Flask应用"""
        print("🚀 启动 Flask 应用...")
        
        if not self.check_port_available(self.flask_port):
            print(f"❌ 端口 {self.flask_port} 已被占用")
            return False
        
        try:
            # 切换到项目根目录
            os.chdir(project_root)
            
            # 启动Flask应用
            self.flask_process = subprocess.Popen(
                [sys.executable, 'app.py'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # 等待Flask应用启动
            print("⏳ 等待 Flask 应用启动...")
            for i in range(15):  # 最多等待15秒
                try:
                    response = requests.get(f'http://localhost:{self.flask_port}', timeout=2)
                    if response.status_code == 200:
                        print("✅ Flask 应用启动成功")
                        return True
                except:
                    pass
                time.sleep(1)
                print(f"   等待中... ({i+1}/15)")
            
            print("❌ Flask 应用启动超时")
            return False
            
        except Exception as e:
            print(f"❌ 启动 Flask 应用失败: {e}")
            return False
    
    def stop_services(self):
        """停止所有服务"""
        print("\n🛑 停止服务...")
        
        if self.flask_process:
            print("停止 Flask 应用...")
            self.flask_process.terminate()
            try:
                self.flask_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.flask_process.kill()
        
        if self.chatlog_process:
            print("停止 Chatlog 服务...")
            self.chatlog_process.terminate()
            try:
                self.chatlog_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.chatlog_process.kill()
        
        print("✅ 所有服务已停止")
    
    def run(self):
        """运行服务管理器"""
        def signal_handler(signum, frame):
            print("\n接收到退出信号...")
            self.stop_services()
            sys.exit(0)
        
        # 注册信号处理器
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        print("=" * 60)
        print("🎯 微信聊天记录总结工具 - 服务启动器")
        print("=" * 60)
        
        # 检查环境
        print("\n📋 环境检查:")
        print(f"Python 版本: {sys.version}")
        print(f"项目路径: {project_root}")
        
        # 启动服务
        success = True
        
        if not self.start_chatlog_service():
            success = False
        
        if success and not self.start_flask_app():
            success = False
        
        if success:
            print("\n" + "=" * 60)
            print("🎉 所有服务启动成功!")
            print("=" * 60)
            print(f"📱 网站地址: http://localhost:{self.flask_port}")
            print(f"🔗 Chatlog API: http://localhost:{self.chatlog_port}")
            print("\n💡 使用提示:")
            print("1. 确保已解密微信数据 (运行 'chatlog decrypt')")
            print("2. 配置 Deepseek API 密钥 (编辑 .env 文件)")
            print("3. 在浏览器中访问网站开始使用")
            print("\n按 Ctrl+C 停止所有服务")
            print("=" * 60)
            
            # 保持运行
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                pass
        else:
            print("\n❌ 服务启动失败")
            self.stop_services()
            return 1
        
        return 0

def main():
    manager = ServiceManager()
    return manager.run()

if __name__ == '__main__':
    sys.exit(main()) 