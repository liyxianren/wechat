#!/usr/bin/env python3
"""
简单启动 Chatlog HTTP 服务
严格按照 README.md 的步骤
"""

import subprocess
import time
import requests

def run_command(cmd, description):
    """运行命令并显示结果"""
    print(f"🔄 {description}...")
    print(f"   命令: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        
        if result.stdout:
            print(f"   输出: {result.stdout.strip()}")
        if result.stderr:
            print(f"   错误: {result.stderr.strip()}")
            
        print(f"   返回码: {result.returncode}")
        return result.returncode == 0
        
    except subprocess.TimeoutExpired:
        print("   ❌ 命令超时")
        return False
    except Exception as e:
        print(f"   ❌ 异常: {e}")
        return False

def check_service():
    """检查HTTP服务是否可用"""
    try:
        response = requests.get('http://localhost:5030/api/v1/contact', timeout=5)
        return response.status_code == 200
    except:
        return False

def main():
    """主函数 - 严格按照README步骤"""
    print("🎯 Chatlog HTTP 服务启动")
    print("按照 README.md 的步骤执行")
    print("=" * 40)
    
    # 步骤1: 获取密钥
    print("\n📝 步骤1: 获取微信数据密钥")
    if not run_command(['./chatlog.exe', 'key'], "获取密钥"):
        print("❌ 获取密钥失败")
        return False
    
    # 步骤2: 解密数据
    print("\n📝 步骤2: 解密数据库文件")
    if not run_command(['./chatlog.exe', 'decrypt'], "解密数据"):
        print("❌ 解密数据失败，但继续尝试启动服务")
    
    # 步骤3: 启动HTTP服务
    print("\n📝 步骤3: 启动 HTTP 服务")
    print("🚀 启动服务（后台运行）...")
    
    try:
        # 启动服务进程
        process = subprocess.Popen(['./chatlog.exe', 'server'], 
                                 stdout=subprocess.PIPE, 
                                 stderr=subprocess.PIPE)
        
        # 等待服务启动
        print("⏳ 等待服务启动...")
        for i in range(15):
            if check_service():
                print("✅ HTTP 服务启动成功！")
                print("🌐 服务地址: http://localhost:5030")
                return process
            time.sleep(1)
            print(f"   检查中... ({i+1}/15)")
        
        # 检查进程状态
        if process.poll() is None:
            print("⚠️  进程运行中，但服务可能未就绪")
            stdout, stderr = process.communicate(timeout=5)
            if stdout:
                print(f"输出: {stdout.decode()}")
            if stderr:
                print(f"错误: {stderr.decode()}")
        else:
            print("❌ 服务进程已退出")
            
        return None
        
    except Exception as e:
        print(f"❌ 启动服务异常: {e}")
        return None

if __name__ == '__main__':
    result = main()
    if result:
        print("\n🎉 成功！现在可以使用 HTTP API 了")
        print("💡 建议：在另一个终端运行 python app.py 启动 Flask 应用")
    else:
        print("\n❌ 启动失败")
        print("💡 尝试手动运行: ./chatlog.exe") 