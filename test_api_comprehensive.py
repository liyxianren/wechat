import requests
from urllib.parse import quote

def test_friend_api():
    """测试好友API调用"""
    print("=== 测试好友API调用 ===")

    # 从之前的成功结果中选择一个好友
    friend = "油猫饼ᐝ (wxid_6lwof2u1u46j22)"
    user_name = "wxid_6lwof2u1u46j22"
    target_date = "2025-09-02"

    print(f"🔍 测试好友: {friend}")

    try:
        encoded_talker = quote(user_name)
        url = f'http://localhost:5030/api/v1/chatlog'
        params = {
            'time': f'{target_date}~{target_date}',
            'talker': encoded_talker,
            'format': 'text'
        }

        print(f"  📡 请求: {url}")
        print(f"  📝 参数: talker={encoded_talker}")

        response = requests.get(url, params=params, timeout=30)

        print(f"  📊 响应状态: HTTP {response.status_code}")

        if response.status_code == 200:
            content = response.text.strip()
            if content and content != "null" and content != "":
                print(f"  ✅ 成功获取记录 ({len(content)} 字符)")
                print(f"  📄 内容预览: {content[:200]}...")
                return True
            else:
                print("  ❌ 无聊天记录")
                print(f"  📄 原始响应: '{content}'")
                return False
        else:
            print(f"  ❌ 请求失败: {response.status_code}")
            print(f"  📄 错误信息: {response.text}")
            return False

    except Exception as e:
        print(f"  ❌ 请求异常: {e}")
        return False

def test_group_with_different_dates():
    """测试群聊在不同日期是否有记录"""
    print("\n=== 测试群聊在不同日期 ===")

    user_name = "10577028167@chatroom"
    dates_to_test = [
        "2025-09-01~2025-09-01",  # 昨天
        "2025-09-03~2025-09-03",  # 明天
        "2025-08-01~2025-09-02",  # 更长范围
        "2025-09-01~2025-09-03"   # 3天范围
    ]

    for date_range in dates_to_test:
        print(f"\n📅 测试日期范围: {date_range}")

        try:
            encoded_talker = quote(user_name)
            url = f'http://localhost:5030/api/v1/chatlog'
            params = {
                'time': date_range,
                'talker': encoded_talker,
                'format': 'text'
            }

            response = requests.get(url, params=params, timeout=30)

            if response.status_code == 200:
                content = response.text.strip()
                if content and content != "null" and content != "":
                    print(f"  ✅ 找到记录 ({len(content)} 字符)")
                    print(f"  📄 内容预览: {content[:150]}...")
                    return True
                else:
                    print("  ❌ 无记录")
            else:
                print(f"  ❌ 请求失败: {response.status_code}")

        except Exception as e:
            print(f"  ❌ 异常: {e}")

    return False

def test_api_status():
    """测试API服务状态"""
    print("\n=== 测试API服务状态 ===")

    try:
        # 测试基础API
        response = requests.get('http://localhost:5030/api/v1/contact?format=json&limit=5', timeout=10)
        print(f"📊 Contact API状态: HTTP {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            if 'items' in data:
                print(f"✅ Contact API正常，返回 {len(data['items'])} 个联系人")

                # 显示前几个联系人
                for i, contact in enumerate(data['items'][:3]):
                    user_name = contact.get('userName', '')
                    nick_name = contact.get('nickName', '')
                    print(f"  {i+1}. {nick_name} ({user_name})")
            else:
                print("❌ Contact API响应格式异常")
        else:
            print(f"❌ Contact API异常: {response.status_code}")

    except Exception as e:
        print(f"❌ API连接异常: {e}")

def check_chatlog_date_range():
    """检查chatlog工具支持的日期范围"""
    print("\n=== 检查日期范围 ===")

    # 测试一些可能的日期
    test_dates = [
        "2024-09-02~2024-09-02",  # 去年
        "2023-09-02~2023-09-02",  # 前年
        "2025-08-02~2025-08-02",  # 上个月
        "2025-10-02~2025-10-02",  # 下个月
    ]

    user_name = "10577028167@chatroom"
    encoded_talker = quote(user_name)

    for date_range in test_dates:
        print(f"📅 测试: {date_range}")

        try:
            url = f'http://localhost:5030/api/v1/chatlog'
            params = {
                'time': date_range,
                'talker': encoded_talker,
                'format': 'text'
            }

            response = requests.get(url, params=params, timeout=15)

            if response.status_code == 200:
                content = response.text.strip()
                if content and content != "null":
                    print(f"  ✅ 有记录 ({len(content)} 字符)")
                    return date_range
                else:
                    print("  ❌ 无记录")
            else:
                print(f"  ❌ 失败: {response.status_code}")

        except Exception as e:
            print(f"  ❌ 异常: {e}")

    return None

if __name__ == "__main__":
    print("开始全面测试API调用...")

    # 1. 测试API服务状态
    test_api_status()

    # 2. 测试好友API
    friend_success = test_friend_api()

    # 3. 测试群聊在不同日期
    group_success = test_group_with_different_dates()

    # 4. 检查支持的日期范围
    working_date = check_chatlog_date_range()

    print("\n" + "="*50)
    print("📊 测试结果总结:")
    print(f"  好友API: {'✅ 正常' if friend_success else '❌ 异常'}")
    print(f"  群聊API: {'✅ 有记录' if group_success else '❌ 无记录'}")
    if working_date:
        print(f"  有效日期: {working_date}")
    else:
        print("  有效日期: 未找到")

    if not group_success:
        print("\n💡 建议:")
        print("  1. 群聊在指定日期可能确实没有聊天记录")
        print("  2. 尝试更换日期范围测试")
        print("  3. 检查chatlog工具的数据完整性")

    print("\n测试完成！")
