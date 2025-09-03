#!/usr/bin/env python3
"""
配置向导 - 帮助用户设置环境变量和API密钥
"""

import os
from pathlib import Path

def create_env_file():
    """创建 .env 配置文件"""
    env_content = """# Flask 配置
SECRET_KEY=wechat-summary-secret-key-2025
FLASK_DEBUG=True

# Chatlog 服务配置
CHATLOG_BASE_URL=http://localhost:5030

# Deepseek API 配置
DEEPSEEK_API_KEY=
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1

# 应用配置
APP_HOST=127.0.0.1
APP_PORT=5000
"""
    
    env_file = Path('.env')
    if env_file.exists():
        print("⚠️  .env 文件已存在")
        choice = input("是否覆盖现有文件？(y/N): ").lower().strip()
        if choice != 'y':
            print("取消操作")
            return False
    
    with open(env_file, 'w', encoding='utf-8') as f:
        f.write(env_content)
    
    print("✅ .env 文件已创建")
    return True

def setup_deepseek_api():
    """设置 Deepseek API 密钥"""
    print("\n🔑 Deepseek API 配置")
    print("=" * 40)
    print("请访问 https://platform.deepseek.com/ 获取 API 密钥")
    print("1. 注册/登录 Deepseek 账号")
    print("2. 在控制台创建 API 密钥")
    print("3. 复制 API 密钥")
    print()
    
    api_key = input("请输入您的 Deepseek API 密钥 (留空跳过): ").strip()
    
    if not api_key:
        print("⚠️  跳过 API 密钥配置")
        print("   您可以稍后编辑 .env 文件添加 DEEPSEEK_API_KEY")
        return False
    
    # 更新 .env 文件
    env_file = Path('.env')
    if env_file.exists():
        with open(env_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 替换 API 密钥
        updated_content = content.replace('DEEPSEEK_API_KEY=', f'DEEPSEEK_API_KEY={api_key}')
        
        with open(env_file, 'w', encoding='utf-8') as f:
            f.write(updated_content)
        
        print("✅ Deepseek API 密钥已保存到 .env 文件")
        return True
    else:
        print("❌ .env 文件不存在，请先运行配置向导")
        return False

def check_chatlog_installation():
    """检查 chatlog 是否已安装"""
    print("\n📦 Chatlog 安装检查")
    print("=" * 40)
    
    try:
        import subprocess
        # 首先尝试当前目录下的chatlog.exe
        chatlog_paths = ['./chatlog.exe', 'chatlog.exe', 'chatlog']
        
        for chatlog_path in chatlog_paths:
            try:
                result = subprocess.run([chatlog_path, '--version'], 
                                      capture_output=True, text=True, timeout=10)
                if result.returncode == 0:
                    print(f"✅ Chatlog 已正确安装 ({chatlog_path})")
                    return True
            except:
                continue
        
        print("❌ Chatlog 未正确安装")
    except:
        print("❌ 未找到 chatlog 命令")
    
    print("\n安装 Chatlog:")
    print("方法1: 从 https://github.com/sjzar/chatlog/releases 下载")
    print("方法2: 使用 go install github.com/sjzar/chatlog@latest")
    return False

def check_python_deps():
    """检查 Python 依赖"""
    print("\n🐍 Python 依赖检查")
    print("=" * 40)
    
    required_packages = [
        ('flask', 'flask'),
        ('requests', 'requests'), 
        ('python-dotenv', 'dotenv'),
        ('urllib3', 'urllib3')
    ]
    missing_packages = []
    
    for package_name, import_name in required_packages:
        try:
            __import__(import_name)
            print(f"✅ {package_name}")
        except ImportError:
            print(f"❌ {package_name}")
            missing_packages.append(package_name)
    
    if missing_packages:
        print(f"\n请安装缺失的依赖: pip install {' '.join(missing_packages)}")
        return False
    
    print("✅ 所有依赖已安装")
    return True

def main():
    """主配置向导"""
    print("🎯 微信聊天记录总结工具 - 配置向导")
    print("=" * 50)
    
    # 1. 检查 Python 依赖
    if not check_python_deps():
        print("\n请先安装 Python 依赖: pip install -r requirements.txt")
        return
    
    # 2. 检查 Chatlog 安装
    chatlog_ok = check_chatlog_installation()
    
    # 3. 创建配置文件
    print("\n⚙️  创建配置文件")
    print("=" * 40)
    if create_env_file():
        setup_deepseek_api()
    
    # 4. 显示下一步
    print("\n🚀 下一步操作")
    print("=" * 40)
    
    if not chatlog_ok:
        print("1. 安装 Chatlog 工具")
        print("2. 解密微信数据: chatlog decrypt")
    else:
        print("1. 解密微信数据: chatlog decrypt")
    
    print("2. 启动应用: python deploy/start_services.py")
    print("3. 访问网站: http://localhost:5000")
    
    if not os.getenv('DEEPSEEK_API_KEY'):
        print("4. 编辑 .env 文件添加 Deepseek API 密钥")
    
    print("\n💡 需要帮助？查看 PROJECT_README.md")

if __name__ == '__main__':
    main() 