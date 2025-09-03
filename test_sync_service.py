#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试微信数据同步服务功能
"""

import requests
import json
import time
from datetime import datetime

def test_sync_service():
    """测试同步服务功能"""
    base_url = "http://localhost:5000"
    
    print("=== 微信数据同步服务测试 ===")
    print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 1. 测试获取同步状态
    try:
        print("\n1. 测试获取同步状态:")
        response = requests.get(f"{base_url}/api/sync-status", timeout=10)
        data = response.json()
        
        print(f"状态码: {response.status_code}")
        
        if data.get('success'):
            status = data['data']
            print(f"[OK] 成功获取同步状态")
            print(f"    运行状态: {'运行中' if status['running'] else '已停止'}")
            print(f"    同步间隔: {status['sync_interval'] // 60} 分钟")
            print(f"    同步次数: {status['sync_count']} 次")
            print(f"    上次同步: {status.get('last_sync_time', '从未')}")
            print(f"    Chatlog服务: {'正常' if status['chatlog_service_status'] else '异常'}")
            print(f"    错误数量: {len(status.get('errors', []))}")
        else:
            print(f"[ERROR] 获取状态失败: {data.get('message', '未知错误')}")
            
    except Exception as e:
        print(f"[ERROR] 状态请求异常: {e}")
    
    # 2. 测试手动同步
    try:
        print(f"\n2. 测试手动同步:")
        print(f"   发起手动同步请求...")
        start_time = time.time()
        
        response = requests.post(f"{base_url}/api/sync-control", 
                               json={"action": "sync_now"}, 
                               timeout=60)  # 同步可能需要较长时间
        data = response.json()
        
        duration = time.time() - start_time
        print(f"状态码: {response.status_code}")
        print(f"耗时: {duration:.2f}秒")
        
        if data.get('success'):
            print(f"[OK] 手动同步成功")
            print(f"    结果: {data.get('message', '成功')}")
        else:
            print(f"[ERROR] 手动同步失败: {data.get('message', '未知错误')}")
            
    except Exception as e:
        print(f"[ERROR] 手动同步异常: {e}")
    
    # 3. 再次获取状态验证同步计数增加
    try:
        print(f"\n3. 验证同步计数更新:")
        time.sleep(1)  # 等待状态更新
        
        response = requests.get(f"{base_url}/api/sync-status", timeout=10)
        data = response.json()
        
        if data.get('success'):
            status = data['data']
            print(f"[OK] 状态更新成功")
            print(f"    当前同步次数: {status['sync_count']} 次")
            print(f"    最近同步时间: {status.get('last_sync_time', '未知')}")
        else:
            print(f"[ERROR] 状态获取失败: {data.get('message', '未知错误')}")
            
    except Exception as e:
        print(f"[ERROR] 状态验证异常: {e}")
    
    # 4. 测试设置同步间隔
    try:
        print(f"\n4. 测试设置同步间隔:")
        new_interval = 5  # 5分钟
        
        response = requests.post(f"{base_url}/api/sync-control", 
                               json={
                                   "action": "set_interval",
                                   "minutes": new_interval
                               }, 
                               timeout=10)
        data = response.json()
        
        print(f"状态码: {response.status_code}")
        
        if data.get('success'):
            print(f"[OK] 设置同步间隔成功")
            print(f"    新间隔: {new_interval} 分钟")
            print(f"    结果: {data.get('message', '成功')}")
            
            # 验证设置是否生效
            time.sleep(1)
            response = requests.get(f"{base_url}/api/sync-status", timeout=10)
            status_data = response.json()
            if status_data.get('success'):
                actual_interval = status_data['data']['sync_interval'] // 60
                if actual_interval == new_interval:
                    print(f"    [OK] 间隔设置生效: {actual_interval} 分钟")
                else:
                    print(f"    [WARN] 间隔设置异常: 期望{new_interval}分钟，实际{actual_interval}分钟")
            
        else:
            print(f"[ERROR] 设置间隔失败: {data.get('message', '未知错误')}")
            
    except Exception as e:
        print(f"[ERROR] 设置间隔异常: {e}")
    
    # 5. 测试网页功能集成
    try:
        print(f"\n5. 测试网页功能集成:")
        response = requests.get(base_url, timeout=10)
        
        if response.status_code == 200:
            content = response.text
            features = {
                '数据同步选项卡': 'sync-tab' in content,
                '同步状态显示': 'syncRunningStatus' in content,
                '同步控制按钮': 'controlSyncService' in content,
                '状态更新函数': 'updateSyncStatus' in content,
                '同步操作函数': 'setSyncInterval' in content
            }
            
            all_ok = True
            for feature, status in features.items():
                result = "[OK]" if status else "[FAIL]"
                print(f"   {result} {feature}: {'正常' if status else '异常'}")
                if not status:
                    all_ok = False
            
            if all_ok:
                print(f"   [OK] 网页所有同步功能组件正常")
            else:
                print(f"   [WARN] 部分同步功能组件异常")
                
        else:
            print(f"   [ERROR] 网页访问失败: {response.status_code}")
            
    except Exception as e:
        print(f"   [ERROR] 网页测试异常: {e}")
    
    print(f"\n=== 同步服务测试完成 ===")
    print(f"新功能使用方法:")
    print(f"1. 访问 http://localhost:5000")
    print(f"2. 点击左侧 '数据同步' 选项卡")  
    print(f"3. 查看同步服务运行状态和统计信息")
    print(f"4. 使用控制按钮管理同步服务:")
    print(f"   - 启动服务: 开始自动同步")
    print(f"   - 停止服务: 停止自动同步")
    print(f"   - 重启服务: 重新启动同步")
    print(f"   - 立即同步: 手动触发一次同步")
    print(f"5. 设置同步间隔（1-1440分钟）")
    print(f"6. 查看同步错误日志和服务状态")
    print(f"\n[INFO] 同步服务会每10分钟（或设定间隔）自动重新解密微信数据，保持数据最新")

if __name__ == "__main__":
    test_sync_service()