#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
最终功能测试
"""

import requests
import json
from datetime import datetime

def test_sessions():
    """测试会话功能"""
    base_url = "http://localhost:5000"
    
    print("=== 最终功能测试 ===")
    print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 测试获取所有会话
    try:
        print("\n1. 测试获取所有最近会话:")
        response = requests.get(f"{base_url}/api/sessions", timeout=10)
        data = response.json()
        
        if data.get('success'):
            count = data.get('count', 0)
            print(f"   [OK] 成功获取 {count} 个会话")
            
            if count > 0:
                sessions = data.get('sessions', [])
                print(f"   前3个会话预览:")
                for i, session in enumerate(sessions[:3]):
                    nick_name = session.get('nickName', '未知') or '未知'
                    content = (session.get('content', '') or '')[:30]
                    time_str = session.get('nTime', '')
                    print(f"     {i+1}. {nick_name} ({time_str[:19]}) - {content}...")
        else:
            print(f"   [ERROR] 失败: {data.get('message', '未知错误')}")
            
    except Exception as e:
        print(f"   [ERROR] 请求异常: {e}")
    
    # 测试特定日期
    try:
        print(f"\n2. 测试获取今天的会话 (2025-09-02):")
        response = requests.get(f"{base_url}/api/sessions?date=2025-09-02", timeout=10)
        data = response.json()
        
        if data.get('success'):
            count = data.get('count', 0)
            print(f"   [OK] 成功获取今天的 {count} 个会话")
        else:
            print(f"   [INFO] 今天没有会话数据: {data.get('message', '无消息')}")
            
    except Exception as e:
        print(f"   [ERROR] 请求异常: {e}")
    
    # 测试网页
    try:
        print(f"\n3. 测试网页功能:")
        response = requests.get(base_url, timeout=10)
        
        if response.status_code == 200:
            content = response.text
            features = {
                '会话选项卡': 'session-tab' in content,
                '会话查询表单': 'sessionForm' in content,
                '会话列表显示': 'sessionList' in content,
                'JavaScript支持': 'showSessionResult' in content
            }
            
            all_ok = True
            for feature, status in features.items():
                result = "[OK]" if status else "[FAIL]"
                print(f"   {result} {feature}: {'正常' if status else '异常'}")
                if not status:
                    all_ok = False
            
            if all_ok:
                print(f"   [OK] 网页所有功能组件正常")
            else:
                print(f"   [WARN] 部分功能组件异常")
                
        else:
            print(f"   [ERROR] 网页访问失败: {response.status_code}")
            
    except Exception as e:
        print(f"   [ERROR] 网页测试异常: {e}")
    
    print(f"\n=== 测试完成 ===")
    print(f"现在你可以:")
    print(f"1. 访问 http://localhost:5000")
    print(f"2. 点击左侧 '最近会话' 选项卡")  
    print(f"3. 选择日期或留空查询所有会话")
    print(f"4. 点击会话项快速切换到聊天记录查询")
    print(f"5. 享受新功能！")

if __name__ == "__main__":
    test_sessions()