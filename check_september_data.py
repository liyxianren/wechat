import json
import requests
from urllib.parse import quote

def analyze_existing_data():
    """分析已有的9月3日数据"""
    print("=== 分析9月3日聊天记录数据 ===")

    try:
        with open('chatlog_all_2025-09-03.json', 'r', encoding='utf-8') as f:
            data = json.load(f)

        print(f"📊 数据日期: {data['date']}")
        print(f"📊 总消息数: {data['total_messages']}")
        print(f"📊 总联系人数: {data['total_contacts']}")

        # 统计群聊vs好友消息
        chatroom_messages = 0
        friend_messages = 0
        chatroom_contacts = set()
        friend_contacts = set()

        for msg in data['messages']:
            talker = msg.get('talker', '')
            is_chatroom = msg.get('isChatRoom', False)

            if is_chatroom:
                chatroom_messages += 1
                chatroom_contacts.add(talker)
            else:
                friend_messages += 1
                friend_contacts.add(talker)

        print("\n📈 消息统计:")
        print(f"  群聊消息: {chatroom_messages}")
        print(f"  好友消息: {friend_messages}")
        print(f"  群聊数量: {len(chatroom_contacts)}")
        print(f"  好友数量: {len(friend_contacts)}")

        if chatroom_contacts:
            print("\n👥 有消息的群聊:")
            for i, contact in enumerate(list(chatroom_contacts)[:5], 1):
                print(f"  {i}. {contact}")

        if friend_contacts:
            print("\n👤 有消息的好友:")
            for i, contact in enumerate(list(friend_contacts)[:5], 1):
                print(f"  {i}. {contact}")

        return len(chatroom_contacts) > 0

    except FileNotFoundError:
        print("❌ 未找到 chatlog_all_2025-09-03.json 文件")
        return False
    except Exception as e:
        print(f"❌ 读取文件失败: {e}")
        return False

def test_september_3_api():
    """测试9月3日的API调用"""
    print("\n=== 测试9月3日API调用 ===")

    target_date = "2025-09-03"

    # 测试一些群聊
    test_groups = [
        "10577028167@chatroom",  # 闲时聚
        "17299943343@chatroom",  # 21级辩协咨询群
    ]

    for user_name in test_groups:
        print(f"\n🔍 测试群聊: {user_name}")

        try:
            encoded_talker = quote(user_name)
            url = f'http://localhost:5030/api/v1/chatlog'
            params = {
                'time': f'{target_date}~{target_date}',
                'talker': encoded_talker,
                'format': 'text'
            }

            response = requests.get(url, params=params, timeout=30)

            if response.status_code == 200:
                content = response.text.strip()
                if content and content != "null":
                    print(f"  ✅ 找到记录 ({len(content)} 字符)")
                    print(f"  📄 内容预览: {content[:150]}...")
                    return True
                else:
                    print("  ❌ API返回空内容")
            else:
                print(f"  ❌ API请求失败: {response.status_code}")

        except Exception as e:
            print(f"  ❌ 请求异常: {e}")

    return False

def test_friend_september_3():
    """测试9月3日的好友记录"""
    print("\n=== 测试9月3日好友记录 ===")

    # 从9月3日数据中找到的有消息的好友
    test_friends = [
        "wxid_6lwmzwfforyg22",  # 要超级超级爱的欣欣
    ]

    target_date = "2025-09-03"

    for user_name in test_friends:
        print(f"\n🔍 测试好友: {user_name}")

        try:
            encoded_talker = quote(user_name)
            url = f'http://localhost:5030/api/v1/chatlog'
            params = {
                'time': f'{target_date}~{target_date}',
                'talker': encoded_talker,
                'format': 'text'
            }

            response = requests.get(url, params=params, timeout=30)

            if response.status_code == 200:
                content = response.text.strip()
                if content and content != "null":
                    print(f"  ✅ 找到记录 ({len(content)} 字符)")
                    print(f"  📄 内容预览: {content[:200]}...")
                    return True
                else:
                    print("  ❌ API返回空内容")
            else:
                print(f"  ❌ API请求失败: {response.status_code}")

        except Exception as e:
            print(f"  ❌ 请求异常: {e}")

    return False

def check_chatlog_service_status():
    """检查chatlog服务状态"""
    print("\n=== 检查Chatlog服务状态 ===")

    try:
        response = requests.get('http://localhost:5030/api/v1/contact?format=json&limit=10', timeout=10)
        if response.status_code == 200:
            data = response.json()
            if 'items' in data:
                print(f"✅ 服务正常，当前有 {len(data['items'])} 个联系人")
                return True
            else:
                print("❌ 服务响应格式异常")
                return False
        else:
            print(f"❌ 服务异常: HTTP {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 连接服务失败: {e}")
        return False

if __name__ == "__main__":
    print("开始分析9月数据情况...")

    # 1. 检查服务状态
    service_ok = check_chatlog_service_status()

    if service_ok:
        # 2. 分析现有数据
        has_chatroom_data = analyze_existing_data()

        # 3. 测试9月3日的API
        api_works = test_september_3_api()

        # 4. 测试9月3日的好友
        friend_works = test_friend_september_3()

        print("\n" + "="*60)
        print("📊 分析结果:")
        print(f"  服务状态: {'✅ 正常' if service_ok else '❌ 异常'}")
        print(f"  9月3日数据: {'✅ 有群聊数据' if has_chatroom_data else '❌ 无群聊数据'}")
        print(f"  群聊API: {'✅ 工作正常' if api_works else '❌ 无法获取'}")
        print(f"  好友API: {'✅ 工作正常' if friend_works else '❌ 无法获取'}")

        if not api_works and has_chatroom_data:
            print("\n💡 问题诊断:")
            print("  • 9月3日有群聊数据，但API无法获取")
            print("  • 可能是chatlog工具的数据访问问题")
            print("  • 建议检查chatlog工具的数据库连接")

        if not has_chatroom_data:
            print("\n💡 结论:")
            print("  • 9月2日和9月3日的群聊确实没有聊天记录")
            print("  • 这是正常现象，不是技术问题")

    else:
        print("❌ Chatlog服务不可用，请先启动服务")

    print("\n分析完成！")
