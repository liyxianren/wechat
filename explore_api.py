#!/usr/bin/env python3
"""
探索Chatlog API的所有可用端点和数据
"""
import requests
import json

def test_api_endpoint(endpoint, params=None, description=""):
    """测试API端点"""
    print(f"\n🔍 测试端点: {endpoint}")
    if description:
        print(f"📋 描述: {description}")

    try:
        url = f"http://localhost:5030{endpoint}"
        response = requests.get(url, params=params, timeout=10)

        print(f"📊 状态码: {response.status_code}")
        print(f"📄 响应长度: {len(response.text)} 字符")
        print(f"📋 Content-Type: {response.headers.get('content-type', 'unknown')}")

        if response.status_code == 200:
            # 尝试解析JSON
            try:
                data = response.json()
                print(f"✅ JSON解析成功")

                if isinstance(data, dict):
                    print(f"🔧 字典键: {list(data.keys())}")

                    # 显示前几个键的值
                    for key, value in list(data.items())[:3]:
                        if isinstance(value, list):
                            print(f"  {key}: 数组，长度 {len(value)}")
                            if len(value) > 0:
                                print(f"    示例: {value[0]}")
                        else:
                            print(f"  {key}: {value}")

                elif isinstance(data, list):
                    print(f"🔧 数组长度: {len(data)}")
                    if len(data) > 0:
                        print(f"🔧 第一个元素: {data[0]}")

            except json.JSONDecodeError:
                print("📄 纯文本响应")
                print(f"📄 前200字符: {response.text[:200]}")

        return response

    except Exception as e:
        print(f"❌ 请求失败: {e}")
        return None

def explore_chatlog_api():
    """探索Chatlog API的所有功能"""
    print("=== 探索Chatlog API功能 ===")
    print("🔗 API基础URL: http://localhost:5030")
    print("-" * 50)

    # 1. 测试基础端点
    print("\n🎯 1. 基础端点测试")

    endpoints = [
        ("/api/v1/contact", {"format": "json", "limit": 5}, "获取联系人列表"),
        ("/api/v1/session", {"format": "json", "limit": 5}, "获取会话列表"),
        ("/api/v1/chatlog", {"time": "2025-09-02", "talker": "test", "format": "json", "limit": 5}, "获取聊天记录"),
    ]

    for endpoint, params, desc in endpoints:
        test_api_endpoint(endpoint, params, desc)

    # 2. 测试不同格式
    print("\n🎯 2. 格式测试")

    formats = ["json", "text", "csv"]
    for fmt in formats:
        print(f"\n📋 测试 {fmt} 格式:")
        try:
            response = requests.get(
                "http://localhost:5030/api/v1/contact",
                params={"format": fmt, "limit": 3},
                timeout=10
            )
            print(f"  状态码: {response.status_code}")
            print(f"  长度: {len(response.text)} 字符")
            print(f"  前100字符: {response.text[:100]}")
        except Exception as e:
            print(f"  失败: {e}")

    # 3. 测试不同参数
    print("\n🎯 3. 参数测试")

    # 时间范围测试
    time_tests = [
        "2025-09-02",
        "2025-09-01~2025-09-02",
        "2025-09-01~2025-09-03"
    ]

    for time_range in time_tests:
        print(f"\n📅 测试时间范围: {time_range}")
        try:
            response = requests.get(
                "http://localhost:5030/api/v1/chatlog",
                params={"time": time_range, "talker": "test", "format": "json", "limit": 1},
                timeout=10
            )
            print(f"  状态码: {response.status_code}")
        except Exception as e:
            print(f"  失败: {e}")

    # 4. 探索其他可能的端点
    print("\n🎯 4. 探索其他端点")

    other_endpoints = [
        "/api/v1/status",
        "/api/v1/version",
        "/api/v1/config",
        "/api/v1/health",
        "/api/v1/info",
        "/api/v1/stats"
    ]

    for endpoint in other_endpoints:
        print(f"\n🔍 尝试端点: {endpoint}")
        try:
            response = requests.get(f"http://localhost:5030{endpoint}", timeout=5)
            print(f"  状态码: {response.status_code}")
            if response.status_code == 200:
                print(f"  响应: {response.text[:100]}")
        except Exception as e:
            print(f"  失败: {e}")

    print("\n" + "=" * 50)
    print("🎉 API探索完成！")
    print("💡 你想深入了解哪个端点或功能？")

if __name__ == "__main__":
    explore_chatlog_api()
