#!/usr/bin/env python3

"""
自动启动 Chatlog HTTP 服务
使用进程通信模拟Terminal UI操作
"""

import subprocess
import time
import requests
import os
import signal

def kill_existing_chatlog():
    """杀死现有的chatlog进程"""
    try:
        subprocess.run(['taskkill', '/f', '/im', 'chatlog.exe'], 
                      capture_output=True, check=False)
        time.sleep(2)
        print("🔄 清理现有进程完成")
    except:
        pass

def check_service():
    """检查服务是否可用"""
    try:
        response = requests.get('http://localhost:5030/api/v1/contact', timeout=3)
        return response.status_code == 200
    except:
        return False

def start_chatlog_ui():
    """启动chatlog UI并尝试自动操作"""
    print("🎯 启动 Chatlog 并尝试自动开启HTTP服务...")
    
    try:
        # 方法1: 尝试直接启动server（如果数据已经解密）
        print("📝 方法1: 尝试直接启动server...")
        
        # 查找可能的工作目录
        username = os.getenv('USERNAME')
        possible_dirs = [
            f"C:\\Users\\{username}\\Documents\\chatlog",
            "C:\\Users\\Administrator\\Documents\\chatlog",
            "."
        ]
        
        for base_dir in possible_dirs:
            if os.path.exists(base_dir):
                # 查找wxid目录
                try:
                    for item in os.listdir(base_dir):
                        if item.startswith('wxid_') and os.path.isdir(os.path.join(base_dir, item)):
                            work_dir = os.path.join(base_dir, item)
                            print(f"   尝试工作目录: {work_dir}")
                            
                            # 尝试启动服务
                            process = subprocess.Popen([
                                './chatlog.exe', 'server',
                                '-w', work_dir,
                                '-a', '127.0.0.1:5030'
                            ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                            
                            # 等待服务启动
                            for i in range(10):
                                if check_service():
                                    print("✅ HTTP 服务启动成功！")
                                    return process
                                time.sleep(1)
                            
                            # 如果失败，终止进程继续尝试
                            process.terminate()
                            break
                except:
                    continue
        
        # 方法2: 启动UI模式，期望用户已经配置过
        print("📝 方法2: 启动Terminal UI模式...")
        
        # 启动chatlog UI
        process = subprocess.Popen(['./chatlog.exe'], 
                                 stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, 
                                 stderr=subprocess.PIPE,
                                 text=True)
        
        # 给UI一些时间启动
        time.sleep(3)
        
        # 检查服务是否已经自动启动
        if check_service():
            print("✅ HTTP 服务已自动启动！")
            return process
        
        # 尝试发送按键启动HTTP服务
        # 发送下箭头和回车来选择"开启HTTP服务"
        try:
            process.stdin.write('\n')  # 可能需要先按回车
            process.stdin.flush()
            time.sleep(1)
            
            process.stdin.write('\x1b[B')  # 下箭头
            process.stdin.flush()
            time.sleep(0.5)
            
            process.stdin.write('\n')  # 回车选择
            process.stdin.flush()
            time.sleep(2)
        except:
            pass
        
        # 再次检查服务
        for i in range(15):
            if check_service():
                print("✅ HTTP 服务启动成功！")
                return process
            time.sleep(1)
            print(f"   检查服务状态... ({i+1}/15)")
        
        print("❌ 无法自动启动HTTP服务")
        return None
        
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        return None

def main():
    """主函数"""
    print("🚀 Chatlog HTTP 服务自动启动工具")
    print("=" * 40)
    
    # 先检查服务是否已经在运行
    if check_service():
        print("✅ HTTP 服务已在运行！")
        print("🌐 服务地址: http://localhost:5030")
        return True
    
    # 清理现有进程
    kill_existing_chatlog()
    
    # 启动服务
    process = start_chatlog_ui()
    
    if process and check_service():
        print("\n🎉 Chatlog HTTP 服务启动成功！")
        print("🌐 服务地址: http://localhost:5030")
        print("📋 可用接口:")
        print("   - 联系人: http://localhost:5030/api/v1/contact")
        print("   - 聊天记录: http://localhost:5030/api/v1/chatlog")
        print("\n💡 提示: 现在可以启动Flask应用了")
        print("   运行: python app.py")
        print("\n按 Ctrl+C 停止服务")
        
        try:
            # 保持脚本运行
            while True:
                if not check_service():
                    print("⚠️  服务似乎已停止")
                    break
                time.sleep(5)
        except KeyboardInterrupt:
            print("\n🛑 停止服务...")
            if process:
                process.terminate()
            print("✅ 服务已停止")
        
        return True
    else:
        print("\n❌ 自动启动失败")
        print("💡 建议手动启动:")
        print("1. 运行 ./chatlog.exe")
        print("2. 在界面中选择 '解密数据'")
        print("3. 然后选择 '开启 HTTP 服务'")
        return False

if __name__ == '__main__':
    main() 