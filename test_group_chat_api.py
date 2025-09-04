import requests
from urllib.parse import quote

def test_group_chat_api():
    """测试群聊API调用"""
    print("=== 测试群聊API调用 ===")

    # 从之前的输出中选择几个群聊进行测试
    test_groups = [
        "闲时聚 (10577028167@chatroom)",
        "21级辩协咨询群 (17299943343@chatroom)",
        "21物联网2班 (18648863374@chatroom)"
    ]

    target_date = "2025-09-02"

    for group_info in test_groups:
        print(f"\n🔍 测试: {group_info}")
        # 提取userName
        user_name = group_info.split('(')[1].rstrip(')')

        try:
            # URL编码
            encoded_talker = quote(user_name)

            # 构建API请求
            url = f'http://localhost:5030/api/v1/chatlog'
            params = {
                'time': f'{target_date}~{target_date}',
                'talker': encoded_talker,
                'format': 'text'
            }

            print(f"  📡 请求URL: {url}")
            print(f"  📝 参数: {params}")

            response = requests.get(url, params=params, timeout=30)

            print(f"  📊 响应状态: HTTP {response.status_code}")

            if response.status_code == 200:
                content = response.text.strip()
                if content and content != "null" and content != "":
                    print(f"  ✅ 成功获取记录 ({len(content)} 字符)")
                    print(f"  📄 内容预览: {content[:200]}...")
                else:
                    print("  ❌ 无聊天记录或返回为空")
                    print(f"  📄 原始响应: '{content}'")
            else:
                print(f"  ❌ 请求失败: {response.status_code}")
                print(f"  📄 错误响应: {response.text}")

        except Exception as e:
            print(f"  ❌ 请求异常: {e}")

def test_different_date_formats():
    """测试不同的日期格式"""
    print("\n=== 测试不同日期格式 ===")

    user_name = "10577028167@chatroom"  # 闲时聚
    encoded_talker = quote(user_name)

    date_formats = [
        "2025-09-02~2025-09-02",
        "2025-09-02",
        "2025/09/02~2025/09/02",
        "2025/09/02"
    ]

    for date_format in date_formats:
        print(f"\n📅 测试日期格式: {date_format}")

        try:
            url = f'http://localhost:5030/api/v1/chatlog'
            params = {
                'time': date_format,
                'talker': encoded_talker,
                'format': 'text'
            }

            response = requests.get(url, params=params, timeout=10)

            if response.status_code == 200:
                content = response.text.strip()
                if content and content != "null":
                    print(f"  ✅ 成功 ({len(content)} 字符)")
                else:
                    print("  ❌ 无记录")
            else:
                print(f"  ❌ 失败: {response.status_code}")

        except Exception as e:
            print(f"  ❌ 异常: {e}")

def test_without_format():
    """测试不指定format参数"""
    print("\n=== 测试不指定format参数 ===")

    user_name = "10577028167@chatroom"
    encoded_talker = quote(user_name)
    target_date = "2025-09-02"

    try:
        url = f'http://localhost:5030/api/v1/chatlog'
        params = {
            'time': f'{target_date}~{target_date}',
            'talker': encoded_talker
            # 不指定format参数
        }

        print(f"  📡 请求: {url}?{requests.Request('GET', url, params=params).prepare().url.split('?', 1)[1]}")

        response = requests.get(url, params=params, timeout=30)

        print(f"  📊 响应状态: HTTP {response.status_code}")
        print(f"  📄 响应类型: {response.headers.get('content-type', 'unknown')}")

        if response.status_code == 200:
            content = response.text.strip()
            if content:
                print(f"  📄 内容长度: {len(content)}")
                print(f"  📄 内容预览: {content[:300]}...")
            else:
                print("  ❌ 响应为空")
        else:
            print(f"  ❌ 请求失败: {response.text}")

    except Exception as e:
        print(f"  ❌ 异常: {e}")

if __name__ == "__main__":
    print("开始测试群聊API调用...")
    test_group_chat_api()
    test_different_date_formats()
    test_without_format()
    print("\n测试完成！")
