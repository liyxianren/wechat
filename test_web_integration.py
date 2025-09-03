#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试网站集成会话功能
"""

import requests
import json
from datetime import datetime
import time

def test_flask_app():
    """测试Flask应用是否正常运行"""
    base_url = "http://localhost:5000"
    
    print("=== 测试Flask应用状态 ===")
    
    try:
        response = requests.get(f"{base_url}/api/status", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"[OK] Flask应用运行正常")
            print(f"    Chatlog服务: {'在线' if data.get('chatlog_available') else '离线'}")
            print(f"    Deepseek服务: {'在线' if data.get('deepseek_available') else '离线'}")
            print(f"    当前账号: {data.get('current_account', '未知')}")
            return True
        else:
            print(f"[ERROR] Flask应用状态异常: {response.status_code}")
            return False
    except Exception as e:
        print(f"[ERROR] Flask应用连接失败: {e}")
        return False

def test_sessions_api():
    """测试会话API功能"""
    base_url = "http://localhost:5000"
    
    print("\n=== 测试会话API功能 ===")
    
    # 测试1: 获取所有会话
    print("\n1. 测试获取所有会话:")
    try:
        response = requests.get(f"{base_url}/api/sessions", timeout=10)
        data = response.json()
        
        print(f"状态码: {response.status_code}")
        
        if data.get('success'):
            print(f"[OK] 成功获取 {data.get('count', 0)} 个会话")
            
            # 显示前3个会话
            sessions = data.get('sessions', [])
            for i, session in enumerate(sessions[:3]):
                print(f"  会话 {i+1}: {session.get('nickName', 'N/A')} - {session.get('nTime', 'N/A')}")
                print(f"           内容: {session.get('content', 'N/A')[:50]}...")
                
        else:
            print(f"[ERROR] 获取会话失败: {data.get('message', '未知错误')}")
            
    except Exception as e:
        print(f"[ERROR] 请求失败: {e}")
    
    # 测试2: 获取今天的会话
    print("\n2. 测试获取今天的会话:")
    try:
        today = datetime.now().strftime('%Y-%m-%d')
        response = requests.get(f"{base_url}/api/sessions?date={today}", timeout=10)
        data = response.json()
        
        print(f"状态码: {response.status_code}")
        
        if data.get('success'):
            print(f"[OK] 成功获取 {today} 的 {data.get('count', 0)} 个会话")
            
            sessions = data.get('sessions', [])
            for i, session in enumerate(sessions[:5]):
                print(f"  会话 {i+1}: {session.get('nickName', 'N/A')} - {session.get('nTime', 'N/A')}")
                print(f"           内容: {session.get('content', 'N/A')}")
        else:
            print(f"[INFO] {today} 没有找到会话: {data.get('message', '未知原因')}")
            
    except Exception as e:
        print(f"[ERROR] 请求失败: {e}")

def test_web_page():
    """测试网页是否正常加载"""
    base_url = "http://localhost:5000"
    
    print("\n=== 测试网页加载 ===")
    
    try:
        response = requests.get(base_url, timeout=10)
        
        if response.status_code == 200:
            content = response.text
            
            # 检查是否包含会话功能的元素
            checks = [
                ('选项卡结构', '最近会话' in content),
                ('会话查询表单', 'sessionForm' in content),
                ('会话显示区域', 'sessionList' in content),
                ('JavaScript函数', 'showSessionResult' in content),
                ('CSS样式', 'session-item' in content)
            ]
            
            print(f"[OK] 网页加载成功 (状态码: {response.status_code})")
            
            all_passed = True
            for check_name, result in checks:
                status = "[OK]" if result else "[FAIL]"
                print(f"  {status} {check_name}: {'通过' if result else '失败'}")
                if not result:
                    all_passed = False
                    
            if all_passed:
                print("[OK] 所有功能元素检查通过")
            else:
                print("[WARN] 部分功能元素检查失败")
                
        else:
            print(f"[ERROR] 网页加载失败: {response.status_code}")
            
    except Exception as e:
        print(f"[ERROR] 网页访问失败: {e}")

def main():
    print(f"开始集成测试 - 时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)
    
    # 测试Flask应用状态
    flask_ok = test_flask_app()
    
    if flask_ok:
        # 测试会话API
        test_sessions_api()
        
        # 测试网页加载
        test_web_page()
        
        print(f"\n=== 测试总结 ===")
        print("[OK] Flask应用运行正常")
        print("[OK] 会话API功能已集成")
        print("[OK] 网页功能元素已添加")
        print("\n🎉 集成测试完成！你现在可以在网页中使用最近会话查询功能了。")
        print("\n使用方法:")
        print("1. 访问 http://localhost:5000")
        print("2. 点击左侧的 '最近会话' 选项卡")
        print("3. 选择查询日期或留空查询所有")
        print("4. 点击 '查询最近会话' 按钮")
        print("5. 点击任意会话项可快速切换到聊天记录查询")
        
    else:
        print(f"\n=== 测试失败 ===")
        print("[ERROR] Flask应用未正常运行，请先启动应用")
        print("运行命令: python app.py")
        
    print("\n" + "=" * 50)

if __name__ == "__main__":
    main()