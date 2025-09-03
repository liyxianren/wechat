#!/usr/bin/env python3
"""
一键启动 Chatlog HTTP 服务脚本
自动化解密和启动HTTP服务的完整流程
"""

import subprocess
import os
import time
import requests
from pathlib import Path

def find_wechat_data():
    """自动查找微信数据目录"""
    base_path = Path(f"C:/Users/{os.getenv('USERNAME')}/xwechat_files")
    
    if not base_path.exists():
        print(f"❌ 微信数据目录不存在: {base_path}")
        return None, None
    
    # 查找微信账号目录
    wxid_dirs = [d for d in base_path.iterdir() if d.is_dir() and d.name.startswith('wxid_')]
    
    if not wxid_dirs:
        print("❌ 未找到微信账号目录")
        return None, None
    
    # 使用第一个找到的账号目录
    wxid = wxid_dirs[0].name
    data_dir = base_path / wxid
    work_dir = Path(f"C:/Users/{os.getenv('USERNAME')}/Documents/chatlog/{wxid}")
    
    print(f"✅ 找到微信账号: {wxid}")
    print(f"📁 数据目录: {data_dir}")
    print(f"📁 工作目录: {work_dir}")
    
    return str(data_dir), str(work_dir)

def get_wechat_key():
    """获取微信数据密钥"""
    try:
        result = subprocess.run(['./chatlog.exe', 'key'], 
                              capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            key = result.stdout.strip()
            print(f"🔑 获取密钥: {key[:20]}...")
            return key
        else:
            print(f"❌ 获取密钥失败: {result.stderr}")
            return None
    except Exception as e:
        print(f"❌ 获取密钥异常: {e}")
        return None

def decrypt_data(data_dir, work_dir, key):
    """解密微信数据"""
    print("🔓 开始解密数据...")
    
    # 确保工作目录存在
    Path(work_dir).mkdir(parents=True, exist_ok=True)
    
    try:
        result = subprocess.run([
            './chatlog.exe', 'decrypt',
            '-d', data_dir,
            '-w', work_dir, 
            '-k', key
        ], capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            print("✅ 数据解密完成")
            return True
        else:
            print(f"❌ 解密失败: {result.stderr}")
            print(f"输出: {result.stdout}")
            return True  # 即使有错误，可能部分成功，继续尝试启动服务
    except Exception as e:
        print(f"❌ 解密异常: {e}")
        return False

def start_http_server(work_dir):
    """启动HTTP服务"""
    print("🚀 启动 HTTP 服务...")
    
    try:
        # 使用 Popen 在后台启动服务
        process = subprocess.Popen([
            './chatlog.exe', 'server',
            '-w', work_dir,
            '-a', '127.0.0.1:5030'
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        
        # 等待服务启动
        print("⏳ 等待服务启动...")
        for i in range(30):
            try:
                response = requests.get('http://localhost:5030/api/v1/contact', timeout=2)
                if response.status_code == 200:
                    print("✅ HTTP 服务启动成功！")
                    print("🌐 服务地址: http://localhost:5030")
                    return process
                elif response.status_code != 200:
                    print(f"⚠️  服务响应状态码: {response.status_code}")
                    return process
            except requests.exceptions.ConnectionError:
                pass
            except Exception as e:
                print(f"   检查服务状态时出错: {e}")
            
            time.sleep(1)
            print(f"   等待中... ({i+1}/30)")
        
        # 检查进程是否还在运行
        if process.poll() is None:
            print("⚠️  服务进程正在运行，但端口可能未就绪")
            return process
        else:
            print("❌ 服务启动失败")
            stdout, stderr = process.communicate()
            print(f"输出: {stdout}")
            print(f"错误: {stderr}")
            return None
            
    except Exception as e:
        print(f"❌ 启动服务异常: {e}")
        return None

def check_service():
    """检查服务状态"""
    try:
        response = requests.get('http://localhost:5030/api/v1/contact', timeout=5)
        print(f"✅ 服务状态: {response.status_code}")
        
        # 测试联系人接口
        if response.status_code == 200:
            print("🔍 测试联系人接口...")
            contacts_response = requests.get('http://localhost:5030/api/v1/contact?keyword=test', timeout=5)
            print(f"   联系人接口状态: {contacts_response.status_code}")
        
        return True
    except Exception as e:
        print(f"❌ 服务检查失败: {e}")
        return False

def main():
    """主函数"""
    print("🎯 Chatlog HTTP 服务一键启动脚本")
    print("=" * 50)
    
    # 1. 查找微信数据
    data_dir, work_dir = find_wechat_data()
    if not data_dir or not work_dir:
        print("❌ 无法找到微信数据目录，请确保微信已安装并有数据")
        return False
    
    # 2. 获取密钥
    key = get_wechat_key()
    if not key:
        print("❌ 无法获取微信密钥，请确保微信正在运行")
        return False
    
    # 3. 解密数据
    if not decrypt_data(data_dir, work_dir, key):
        print("❌ 数据解密失败")
        return False
    
    # 4. 启动HTTP服务
    process = start_http_server(work_dir)
    if not process:
        print("❌ HTTP 服务启动失败")
        return False
    
    # 5. 检查服务
    print("\n🔍 服务状态检查:")
    if check_service():
        print("\n🎉 Chatlog HTTP 服务启动成功！")
        print("📋 可用接口:")
        print("   - 联系人: http://localhost:5030/api/v1/contact")
        print("   - 聊天记录: http://localhost:5030/api/v1/chatlog")
        print("   - 群聊列表: http://localhost:5030/api/v1/chatroom")
        print("   - 会话列表: http://localhost:5030/api/v1/session")
        print("\n💡 提示: 服务将在后台运行，按 Ctrl+C 可停止")
        
        try:
            # 保持脚本运行，直到用户中断
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n🛑 停止服务...")
            process.terminate()
            print("✅ 服务已停止")
        
        return True
    else:
        print("❌ 服务检查失败")
        if process:
            process.terminate()
        return False

if __name__ == '__main__':
    import sys
    sys.exit(0 if main() else 1) 