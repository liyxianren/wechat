#!/usr/bin/env python3
"""
简单的单线程聊天记录轮询测试
拉取前10个联系人在9月2号的聊天记录
"""
import requests
import json
import time
import urllib.parse
from datetime import datetime

def load_contacts():
    """从API加载所有联系人数据"""
    try:
        print("🔄 从API获取联系人数据...")

        # 使用API获取联系人数据
        response = requests.get(
            'http://localhost:5030/api/v1/contact',
            params={'format': 'json', 'limit': 10000},  # 设置较大的limit
            timeout=30
        )

        if response.status_code == 200:
            data = response.json()

            # 解析API返回的数据
            if isinstance(data, dict) and 'items' in data:
                contacts = data['items']
                print(f"📊 API返回 {len(contacts)} 个联系人")

                # 只保留群聊和好友，排除公众号和其他
                processed_contacts = []
                for contact in contacts:
                    user_name = contact.get('userName', '')

                    # 保留群聊和真正的好友（有alias或remark），排除公众号和群成员
                    if '@chatroom' in user_name and '@openim' not in user_name:
                        # 保留所有群聊
                        processed_contacts.append({
                            'userName': user_name,
                            'nickName': contact.get('nickName', ''),
                            'alias': contact.get('alias', ''),
                            'remark': contact.get('remark', ''),
                            'isFriend': contact.get('isFriend', False)
                        })
                    elif (user_name.startswith('wxid_') and '@openim' not in user_name and
                          (contact.get('alias') or contact.get('remark'))):
                        # 只保留有alias或remark的好友（真正的好友，排除群成员）
                        processed_contacts.append({
                            'userName': user_name,
                            'nickName': contact.get('nickName', ''),
                            'alias': contact.get('alias', ''),
                            'remark': contact.get('remark', ''),
                            'isFriend': contact.get('isFriend', False)
                        })

                print(f"✅ 成功处理 {len(processed_contacts)} 个联系人（群聊和真正好友）")
                return processed_contacts

            else:
                print(f"❌ API返回数据格式错误: {type(data)}")
                return []

        else:
            print(f"❌ API请求失败: {response.status_code}")
            return []

    except Exception as e:
        print(f"❌ 加载联系人数据失败: {e}")
        return []

def get_chatlog_for_contact(talker_name, user_name, target_date):
    """获取单个联系人的聊天记录"""
    try:
        # 构建API请求参数（使用format=json格式，更稳定）
        params = {
            'time': f'{target_date}~{target_date}',
            'talker': user_name,  # 不需要URL编码，requests会自动处理
            'format': 'json'
        }

        print(f"🔍 查询 {talker_name} ({user_name}) 在 {target_date} 的聊天记录...")

        response = requests.get('http://localhost:5030/api/v1/chatlog', params=params, timeout=10)

        if response.status_code == 200:
            # 处理JSON格式的响应
            content = response.text.strip()
            if content and content != "null" and content != "" and content != "[]" and len(content) > 10:
                try:
                    import json
                    messages = json.loads(content)
                    if isinstance(messages, list) and len(messages) > 0:
                        # 转换为可读的文本格式，带聊天对象标识
                        text_lines = []
                        text_lines.append("=" * 50)
                        text_lines.append(f"聊天对象：{talker_name} ({user_name})")
                        text_lines.append("=" * 50)
                        text_lines.append("")  # 空行

                        for msg in messages:
                            sender_name = msg.get('senderName', '未知')
                            time_str = msg.get('time', '')[:19]  # 只取日期时间部分
                            content_text = msg.get('content', '').strip()

                            if content_text:
                                text_lines.append(f"{sender_name} {time_str}")
                                text_lines.append(content_text)
                                text_lines.append("")  # 每条消息后加空行

                        text_content = "\n".join(text_lines)
                        print(f"✅ {talker_name}: 找到 {len(messages)} 条消息")
                        return text_content
                    else:
                        print(f"📭 {talker_name}: 没有消息")
                        return ""
                except json.JSONDecodeError:
                    print(f"❌ {talker_name}: JSON解析失败")
                    return ""
            else:
                print(f"📭 {talker_name}: 没有消息")
                return ""
        else:
            print(f"❌ {talker_name}: API请求失败 ({response.status_code})")
            return ""

    except requests.exceptions.Timeout:
        print(f"⏰ {talker_name}: 请求超时")
        return ""
    except Exception as e:
        print(f"❌ {talker_name}: 查询失败 - {e}")
        return ""

# format_message函数已不再需要，因为我们直接使用API返回的纯文本格式

def save_results(all_messages, target_date):
    """保存结果到文件"""
    filename = f"chatlog_{target_date.replace('-', '')}_all_contacts.txt"

    try:
        with open(filename, 'w', encoding='utf-8') as f:
            # 写入统计信息
            total_contacts = len(all_messages)
            total_chars = sum(len(msg['chatlog']) for msg in all_messages)

            f.write("=== 群聊和真正好友聊天记录轮询结果 (纯文本格式) ===\n")
            f.write(f"查询日期: {target_date}\n")
            f.write(f"查询联系人: 群聊和真正好友（有备注）\n")
            f.write(f"有记录联系人: {total_contacts} 个\n")
            f.write(f"总字符数: {total_chars} 个\n")

            f.write("=" * 60 + "\n\n")

            # 写入每个联系人的聊天记录
            for i, msg_data in enumerate(all_messages, 1):
                contact_name = msg_data['contact']
                user_name = msg_data['userName']
                chatlog_text = msg_data['chatlog']

                f.write(f"[{i:3d}] {contact_name} ({user_name})\n")
                f.write(chatlog_text)
                f.write("\n\n" + "="*80 + "\n\n")  # 用更长的分隔符

            f.write("查询完成\n")

        print(f"💾 结果已保存到: {filename}")
        return filename

    except Exception as e:
        print(f"❌ 保存文件失败: {e}")
        return None

def main():
    """主函数 - 单线程版本"""
    print("=== 群聊和真正好友聊天记录轮询（排除公众号和群成员）===")
    print("目标: 单线程查询所有群聊和真正好友（有备注的好友）在9月2号的聊天记录")
    print("⚠️  当前模式: 单线程")
    print("💡 提示: 运行 'python test_dual_thread_polling.py' 使用双线程版本")
    print("-" * 60)

    # 设置目标日期
    target_date = "2025-09-02"
    print(f"📅 目标日期: {target_date}")

    # 加载所有联系人
    contacts = load_contacts()
    if not contacts:
        print("❌ 无法加载联系人数据")
        return

    print(f"👥 找到 {len(contacts)} 个联系人，开始逐个查询...")
    print(f"🔍 示例联系人: {contacts[0]['nickName']} ({contacts[0]['userName']})")
    if len(contacts) <= 20:
        # 联系人较少时显示完整列表
        print("📝 联系人列表:")
        for i, contact in enumerate(contacts, 1):
            print(f"  {i}. {contact.get('nickName', 'N/A')} ({contact.get('userName', 'N/A')})")
    else:
        # 联系人太多时只显示前5个和总数
        print("📝 联系人列表 (仅显示前5个):")
        for i, contact in enumerate(contacts[:5], 1):
            print(f"  {i}. {contact.get('nickName', 'N/A')} ({contact.get('userName', 'N/A')})")
        print(f"  ... 还有 {len(contacts) - 5} 个联系人")
    print()

    # 存储所有消息
    all_messages = []

    # 单线程逐个查询
    start_time = time.time()
    for i, contact in enumerate(contacts, 1):
        user_name = contact.get('userName', '')
        nick_name = contact.get('nickName', '')

        print(f"[{i:3d}/{len(contacts)}] ", end="")

        chatlog_text = get_chatlog_for_contact(nick_name, user_name, target_date)

        # 将消息添加到总列表
        if chatlog_text:
            all_messages.append({
                'contact': nick_name,
                'userName': user_name,
                'chatlog': chatlog_text
            })

        # 简单的延迟，避免请求过于频繁
        time.sleep(0.2)

        # 每处理10个联系人显示一次进度
        if i % 10 == 0:
            elapsed = time.time() - start_time
            avg_time_per_contact = elapsed / i
            remaining_contacts = len(contacts) - i
            estimated_remaining = remaining_contacts * avg_time_per_contact
            print(f"  📊 进度: {i}/{len(contacts)} | 预计剩余: {estimated_remaining/60:.1f}分钟")

    end_time = time.time()

    print("\n" + "-" * 50)
    print(".2f")
    print(f"📊 有聊天记录的联系人: {len(all_messages)}")

    # 保存结果
    if all_messages:
        filename = save_results(all_messages, target_date)
        if filename:
            print(f"✅ 结果已保存到文件: {filename}")
    else:
        print("📭 没有找到任何聊天记录")

if __name__ == "__main__":
    main()
