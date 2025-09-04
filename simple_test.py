#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单的每日总结功能测试
"""

import requests
import json

def test_basic_connection():
    """测试基本连接"""
    print("测试Flask应用连接...")
    try:
        response = requests.get('http://localhost:5000/api/status', timeout=10)
        if response.status_code == 200:
            print("✅ Flask应用启动成功")
            return True
        else:
            print(f"❌ Flask应用连接失败: HTTP {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 连接异常: {e}")
        return False

def test_daily_summary():
    """测试每日总结功能"""
    print("\n测试每日总结功能...")
    try:
        response = requests.post(
            'http://localhost:5000/api/daily-summary',
            json={'date': '2025-09-03'},
            timeout=60
        )

        print(f"API响应状态码: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            print(f"API调用结果: {'成功' if result.get('success', False) else '失败'}")

            if result.get('success'):
                print("🎉 每日总结功能正常工作！")
                print(f"日期: {result.get('date')}")
                print(f"生成者: {result.get('generated_by', 'Unknown')}")
                print(f"消息: {result.get('message', '')}")

                summary = result.get('summary', '')
                if summary:
                    print(f"\n总结长度: {len(summary)} 字符")
                    print("总结预览:")
                    print(summary[:300] + "..." if len(summary) > 300 else summary)
                else:
                    print("⚠️ 总结内容为空")
            else:
                print(f"❌ 生成失败: {result.get('message', 'Unknown error')}")
        else:
            print(f"❌ API调用失败: HTTP {response.status_code}")
            print(f"响应内容: {response.text[:200]}")

    except Exception as e:
        print(f"❌ 测试异常: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("=" * 60)
    print("简单测试新的每日总结功能")
    print("=" * 60)

    # 测试基本连接
    if test_basic_connection():
        # 测试每日总结功能
        test_daily_summary()
    else:
        print("❌ 无法连接到Flask应用，请检查应用是否正常启动")

    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)
