#!/usr/bin/env python3
"""
测试联系人过滤功能
"""
import requests

def test_filtered_contacts():
    """测试过滤后的联系人"""
    print("=== 测试联系人过滤功能 ===")

    try:
        response = requests.get(
            'http://localhost:5030/api/v1/contact',
            params={'format': 'json', 'limit': 10000},
            timeout=30
        )

        if response.status_code == 200:
            data = response.json()

            if isinstance(data, dict) and 'items' in data:
                all_contacts = data['items']
                print(f"📊 API返回总联系人: {len(all_contacts)} 个")

                # 只保留群聊和真正好友（有alias或remark），排除公众号、群成员和其他
                friends = []
                chatrooms = []
                openim_contacts = []
                group_members = []  # 群成员（没有alias和remark的wxid_联系人）
                others = []

                for contact in all_contacts:
                    user_name = contact.get('userName', '')
                    if '@chatroom' in user_name and '@openim' not in user_name:
                        chatrooms.append(contact)
                    elif user_name.startswith('wxid_') and '@openim' not in user_name:
                        if contact.get('alias') or contact.get('remark'):
                            friends.append(contact)
                        else:
                            group_members.append(contact)
                    elif '@openim' in user_name:
                        openim_contacts.append(contact)
                    else:
                        others.append(contact)

                print("\n📊 过滤结果:")
                print(f"✅ 保留的群聊: {len(chatrooms)} 个")
                print(f"✅ 保留的好友: {len(friends)} 个")
                print(f"❌ 排除的群成员: {len(group_members)} 个")
                print(f"❌ 排除的公众号: {len(openim_contacts)} 个")
                print(f"❌ 排除的其他: {len(others)} 个")
                print(f"🎯 总计保留: {len(chatrooms) + len(friends)} 个")

                # 显示保留的联系人示例
                if chatrooms:
                    print("\n📝 保留的群聊示例:")
                    for i, contact in enumerate(chatrooms[:3], 1):
                        user_name = contact.get('userName', '')
                        nick_name = contact.get('nickName', '')
                        print(f"  {i}. [群聊] {nick_name} ({user_name})")

                if friends:
                    print("\n📝 保留的好友示例:")
                    for i, contact in enumerate(friends[:3], 1):
                        user_name = contact.get('userName', '')
                        nick_name = contact.get('nickName', '')
                        print(f"  {i}. [好友] {nick_name} ({user_name})")

                # 显示被排除的类型示例
                if group_members:
                    print("\n🚫 被排除的群成员示例:")
                    for i, contact in enumerate(group_members[:3], 1):
                        print(f"  {i}. {contact.get('nickName', '')} ({contact.get('userName', '')})")

                if openim_contacts:
                    print("\n🚫 被排除的公众号示例:")
                    for i, contact in enumerate(openim_contacts[:2], 1):
                        print(f"  {i}. {contact.get('nickName', '')} ({contact.get('userName', '')})")

                if others:
                    print("\n🚫 被排除的其他类型示例:")
                    for i, contact in enumerate(others[:2], 1):
                        print(f"  {i}. {contact.get('nickName', '')} ({contact.get('userName', '')})")

                return len(chatrooms) + len(friends)

    except Exception as e:
        print(f"❌ 测试失败: {e}")
        return 0

if __name__ == "__main__":
    filtered_count = test_filtered_contacts()
    if filtered_count > 0:
        print("\n✅ 过滤测试成功！")
        print(f"🎯 脚本将处理 {filtered_count} 个联系人（群聊和真正好友）")
    else:
        print("\n❌ 过滤测试失败！")
