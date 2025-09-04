#!/usr/bin/env python3
"""
测试API联系人加载功能
"""
import requests

def test_api_contacts():
    """测试API联系人获取"""
    print("=== 测试API联系人获取 ===")

    try:
        response = requests.get(
            'http://localhost:5030/api/v1/contact',
            params={'format': 'json', 'limit': 10000},
            timeout=30
        )

        print(f"📊 响应状态码: {response.status_code}")
        print(f"📄 响应长度: {len(response.text)} 字符")

        if response.status_code == 200:
            data = response.json()
            print(f"🔧 数据类型: {type(data)}")

            if isinstance(data, dict) and 'items' in data:
                contacts = data['items']
                print(f"✅ 成功获取 {len(contacts)} 个联系人")

                # 统计不同类型
                chatroom_count = sum(1 for c in contacts if '@chatroom' in c.get('userName', ''))
                openim_count = sum(1 for c in contacts if '@openim' in c.get('userName', ''))
                friend_count = sum(1 for c in contacts if c.get('userName', '').startswith('wxid_'))

                print("📊 联系人类型统计:")
                print(f"  群聊: {chatroom_count} 个")
                print(f"  公众号: {openim_count} 个")
                print(f"  好友: {friend_count} 个")
                print(f"  其他: {len(contacts) - chatroom_count - openim_count - friend_count} 个")

                # 显示前3个示例
                print("\n前3个联系人:")
                for i, contact in enumerate(contacts[:3], 1):
                    print(f"  {i}. {contact.get('nickName', 'N/A')} ({contact.get('userName', 'N/A')})")

                return True
            else:
                print("❌ 数据格式错误")
                return False
        else:
            print(f"❌ 请求失败: {response.status_code}")
            return False

    except Exception as e:
        print(f"❌ 测试失败: {e}")
        return False

if __name__ == "__main__":
    success = test_api_contacts()
    if success:
        print("\n✅ API联系人获取测试通过！")
    else:
        print("\n❌ API联系人获取测试失败！")
