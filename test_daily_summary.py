#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试每日总结功能
"""

import requests
import json
from datetime import datetime

def test_daily_summary():
    """测试每日总结功能"""
    base_url = "http://localhost:5000"
    
    print("=== 每日总结功能测试 ===")
    print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 测试今天的总结
    try:
        print("\n1. 测试生成今天的每日总结:")
        response = requests.post(f"{base_url}/api/daily-summary", 
                                json={"date": "2025-09-02"}, 
                                timeout=30)  # 增加超时时间，因为需要AI处理
        data = response.json()
        
        print(f"状态码: {response.status_code}")
        
        if data.get('success'):
            print(f"[OK] 成功生成每日总结")
            print(f"    日期: {data.get('date')}")
            print(f"    总消息数: {data.get('total_messages')} 条")
            print(f"    活跃联系人: {data.get('active_contacts')} 人")
            print(f"    AI总结预览: {data.get('summary', '')[:100]}...")
            
            # 显示活跃联系人详情
            if data.get('contact_details'):
                print(f"    前3个活跃联系人:")
                for i, contact in enumerate(data['contact_details'][:3]):
                    print(f"      {i+1}. {contact['name']}: {contact['message_count']}条消息")
                    
        else:
            print(f"[ERROR] 生成失败: {data.get('message', '未知错误')}")
            
    except Exception as e:
        print(f"[ERROR] 请求异常: {e}")
    
    # 测试一个可能没有数据的日期
    try:
        print(f"\n2. 测试没有数据的日期 (2025-01-01):")
        response = requests.post(f"{base_url}/api/daily-summary", 
                                json={"date": "2025-01-01"}, 
                                timeout=15)
        data = response.json()
        
        print(f"状态码: {response.status_code}")
        
        if data.get('success'):
            print(f"[OK] 成功生成总结")
        else:
            print(f"[INFO] 预期结果 - {data.get('message', '无数据')}")
            
    except Exception as e:
        print(f"[ERROR] 请求异常: {e}")
    
    # 测试网页功能
    try:
        print(f"\n3. 测试网页功能更新:")
        response = requests.get(base_url, timeout=10)
        
        if response.status_code == 200:
            content = response.text
            features = {
                '每日总结选项卡': 'daily-tab' in content,
                '每日总结表单': 'dailyForm' in content,
                '总结显示区域': 'dailyResultSection' in content,
                'AI总结显示': 'summaryContent' in content,
                'JavaScript支持': 'showDailyResult' in content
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
    print(f"新功能使用方法:")
    print(f"1. 访问 http://localhost:5000")
    print(f"2. 点击左侧 '每日总结' 选项卡")  
    print(f"3. 选择日期（默认今天）")
    print(f"4. 点击 '生成每日总结' 按钮")
    print(f"5. 等待AI分析并生成智能总结")
    print(f"6. 查看详细的聊天活动分析报告")

if __name__ == "__main__":
    test_daily_summary()