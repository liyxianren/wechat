#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试会话API功能的脚本
"""

import requests
import json
from datetime import datetime

def test_sessions_api():
    """测试会话API"""
    base_url = "http://localhost:5000"
    
    print("=== 测试会话API功能 ===")
    
    # 测试1: 获取所有最近会话
    print("\n1. 测试获取所有最近会话:")
    try:
        response = requests.get(f"{base_url}/api/sessions")
        result = response.json()
        
        print(f"状态码: {response.status_code}")
        print(f"响应: {json.dumps(result, ensure_ascii=False, indent=2)}")
        
        if result.get('success'):
            print(f"[OK] 成功获取 {result.get('count', 0)} 个会话")
            
            # 显示前几个会话的详细信息
            sessions = result.get('sessions', [])
            for i, session in enumerate(sessions[:3]):
                print(f"  会话 {i+1}: {session.get('nickName', 'N/A')} - {session.get('nTime', 'N/A')}")
                print(f"           内容: {session.get('content', 'N/A')[:50]}...")
        else:
            print(f"[ERROR] 获取会话失败: {result.get('message', 'Unknown error')}")
            
    except Exception as e:
        print(f"[ERROR] 请求失败: {e}")
    
    # 测试2: 获取特定日期的会话 (2025-09-02)
    print("\n2. 测试获取特定日期的会话 (2025-09-02):")
    try:
        response = requests.get(f"{base_url}/api/sessions?date=2025-09-02")
        result = response.json()
        
        print(f"状态码: {response.status_code}")
        print(f"响应: {json.dumps(result, ensure_ascii=False, indent=2)}")
        
        if result.get('success'):
            print(f"[OK] 成功获取 2025-09-02 的 {result.get('count', 0)} 个会话")
            
            # 显示会话详细信息
            sessions = result.get('sessions', [])
            for i, session in enumerate(sessions):
                print(f"  会话 {i+1}: {session.get('nickName', 'N/A')} - {session.get('nTime', 'N/A')}")
                print(f"           内容: {session.get('content', 'N/A')}")
        else:
            print(f"[ERROR] 获取特定日期会话失败: {result.get('message', 'Unknown error')}")
            
    except Exception as e:
        print(f"[ERROR] 请求失败: {e}")
    
    # 测试3: 错误的日期格式
    print("\n3. 测试错误的日期格式:")
    try:
        response = requests.get(f"{base_url}/api/sessions?date=2025/09/02")
        result = response.json()
        
        print(f"状态码: {response.status_code}")
        print(f"响应: {json.dumps(result, ensure_ascii=False, indent=2)}")
        
        if not result.get('success'):
            print(f"[OK] 正确处理了错误的日期格式: {result.get('message', 'Unknown error')}")
        else:
            print(f"[ERROR] 应该拒绝错误的日期格式，但没有")
            
    except Exception as e:
        print(f"[ERROR] 请求失败: {e}")

def test_direct_chatlog_api():
    """直接测试chatlog API"""
    chatlog_url = "http://localhost:5030/api/v1/session?format=json"
    
    print("\n=== 直接测试Chatlog API ===")
    
    try:
        response = requests.get(chatlog_url)
        
        print(f"状态码: {response.status_code}")
        
        if response.status_code == 200:
            try:
                data = response.json()
                print(f"[OK] 成功获取JSON数据，包含 {len(data)} 个会话")
                
                # 显示前3个会话的详细信息
                for i, session in enumerate(data[:3]):
                    print(f"  会话 {i+1}:")
                    print(f"    userName: {session.get('userName', 'N/A')}")
                    print(f"    nickName: {session.get('nickName', 'N/A')}")
                    print(f"    nTime: {session.get('nTime', 'N/A')}")
                    print(f"    content: {session.get('content', 'N/A')[:50]}...")
                    
            except json.JSONDecodeError as e:
                print(f"[ERROR] JSON解析失败: {e}")
                print(f"响应内容前200字符: {response.text[:200]}")
        else:
            print(f"[ERROR] 请求失败，状态码: {response.status_code}")
            print(f"响应内容: {response.text[:200]}")
            
    except Exception as e:
        print(f"[ERROR] 请求失败: {e}")

if __name__ == "__main__":
    print(f"开始测试 - 时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 首先测试直接的chatlog API
    test_direct_chatlog_api()
    
    # 然后测试我们的Flask API
    test_sessions_api()
    
    print("\n=== 测试完成 ===")