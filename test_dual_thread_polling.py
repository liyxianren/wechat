import requests
import time
import threading
from urllib.parse import quote
import json
import os

def load_contacts():
    """从API加载所有联系人数据，并根据用户要求过滤（只保留群聊和真正好友）"""
    try:
        print("🔄 从API获取联系人数据...")
        response = requests.get(
            'http://localhost:5030/api/v1/contact',
            params={'format': 'json', 'limit': 10000},
            timeout=30
        )
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, dict) and 'items' in data:
                contacts = data['items']
                print(f"📊 API返回 {len(contacts)} 个联系人")

                # 只保留群聊和真正的好友（有alias或remark），排除公众号和群成员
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

def get_chatlog_for_contact(nick_name, user_name, target_date):
    """获取指定联系人在指定日期的聊天记录"""
    try:
        # 构建API请求参数（使用format=json格式，更稳定）
        url = 'http://localhost:5030/api/v1/chatlog'
        params = {
            'time': f'{target_date}~{target_date}',
            'talker': user_name,  # 不需要URL编码，requests会自动处理
            'format': 'json'
        }

        response = requests.get(url, params=params, timeout=30)

        if response.status_code == 200:
            content = response.text.strip()
            # 改进判断逻辑：检查是否有实质内容
            if content and content != "null" and content != "" and content != "[]" and len(content) > 10:
                # 如果是json格式，转换为text格式存储
                try:
                    import json
                    messages = json.loads(content)
                    if isinstance(messages, list) and len(messages) > 0:
                        # 转换为可读的文本格式，带聊天对象标识
                        text_lines = []
                        text_lines.append("=" * 50)
                        text_lines.append(f"聊天对象：{nick_name} ({user_name})")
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

                        return "\n".join(text_lines)
                    else:
                        return None
                except json.JSONDecodeError:
                    # 如果解析失败，返回原始内容
                    return content
            else:
                return None
        else:
            print(f"  ❌ 请求失败: HTTP {response.status_code}")
            return None

    except requests.exceptions.Timeout:
        print(f"  ⏰ 请求超时: {nick_name}")
        return None
    except Exception as e:
        print(f"  ❌ 请求异常: {e}")
        return None

def process_contacts_thread(contacts, thread_id, results, lock, stats, target_date):
    """线程处理函数"""
    thread_results = []
    processed_count = 0
    error_count = 0

    print(f"🧵 线程{thread_id}启动，处理 {len(contacts)} 个联系人")

    start_time = time.time()

    for i, contact in enumerate(contacts, 1):
        user_name = contact.get('userName', '')
        nick_name = contact.get('nickName', '')

        print(f"[线程{thread_id} | {i:3d}/{len(contacts)}] ", end="")

        chatlog_text = get_chatlog_for_contact(nick_name, user_name, target_date)

        if chatlog_text:
            thread_results.append({
                'contact': nick_name,
                'userName': user_name,
                'chatlog': chatlog_text
            })
            processed_count += 1
            print(f"✅ {nick_name}")
        else:
            error_count += 1
            print(f"❌ {nick_name}")

        # 线程间的延迟，避免API压力过大
        time.sleep(0.3)

        # 每处理5个联系人显示一次线程进度
        if i % 5 == 0:
            elapsed = time.time() - start_time
            avg_time_per_contact = elapsed / i
            remaining_contacts = len(contacts) - i
            estimated_remaining = remaining_contacts * avg_time_per_contact
            print(f"  📊 线程{thread_id}进度: {i}/{len(contacts)} | 预计剩余: {estimated_remaining/60:.1f}分钟")

    # 更新全局统计
    with lock:
        stats['processed'] += processed_count
        stats['errors'] += error_count
        results.extend(thread_results)

    end_time = time.time()
    total_time = end_time - start_time

    print(".2f")
    print(f"🧵 线程{thread_id}完成: {processed_count}成功, {error_count}失败")

def save_results(all_messages, target_date):
    """保存结果到文件"""
    try:
        # 创建文件名
        filename = f"quad_thread_chatlog_{target_date.replace('-', '')}_results.txt"

        with open(filename, 'w', encoding='utf-8') as f:
            # 写入统计信息
            total_contacts = len(all_messages)
            total_chars = sum(len(msg['chatlog']) for msg in all_messages)

            f.write("=== 4线程群聊和真正好友聊天记录轮询结果 (纯文本格式) ===\n")
            f.write(f"查询日期: {target_date}\n")
            f.write(f"查询联系人: 群聊和真正好友（有备注）\n")
            f.write(f"有记录联系人: {total_contacts} 个\n")
            f.write(f"总字符数: {total_chars} 个\n")

            f.write("=" * 60 + "\n\n")

            # 写入每个联系人的聊天记录
            for i, msg in enumerate(all_messages, 1):
                f.write(f"[{i:3d}] {msg['contact']} ({msg['userName']})\n")
                f.write(msg['chatlog'])
                f.write("\n\n" + "="*80 + "\n\n")  # 用更长的分隔符

        print(f"✅ 结果已保存: {filename}")
        return filename

    except Exception as e:
        print(f"❌ 保存文件失败: {e}")
        return None

def main():
    """主函数 - 4线程版本"""
    print("=== 4线程群聊和真正好友聊天记录轮询（排除公众号和群成员）===")
    print("目标: 4线程并发查询所有群聊和真正好友（有备注的好友）在9月2号的聊天记录")
    print("⚡ 当前模式: 4线程并发")
    print("-" * 60)

    # 设置目标日期
    target_date = "2025-09-02"
    print(f"📅 目标日期: {target_date}")

    # 加载所有联系人
    contacts = load_contacts()
    if not contacts:
        print("❌ 无法加载联系人数据")
        return

    total_contacts = len(contacts)
    print(f"👥 找到 {total_contacts} 个联系人，开始双线程查询...")

    if total_contacts <= 10:
        # 联系人较少时显示完整列表
        print("📝 联系人列表:")
        for i, contact in enumerate(contacts, 1):
            print(f"  {i}. {contact.get('nickName', 'N/A')} ({contact.get('userName', 'N/A')})")
    else:
        # 联系人太多时只显示前5个和总数
        print("📝 联系人列表 (仅显示前5个):")
        for i, contact in enumerate(contacts[:5], 1):
            print(f"  {i}. {contact.get('nickName', 'N/A')} ({contact.get('userName', 'N/A')})")
        print(f"  ... 还有 {total_contacts - 5} 个联系人")

    print("\n🚀 启动4线程处理...")

    # 分割联系人列表为4份
    quarter_point = total_contacts // 4
    contacts_thread1 = contacts[:quarter_point]
    contacts_thread2 = contacts[quarter_point:2*quarter_point]
    contacts_thread3 = contacts[2*quarter_point:3*quarter_point]
    contacts_thread4 = contacts[3*quarter_point:]

    print(f"🧵 线程1处理: {len(contacts_thread1)} 个联系人")
    print(f"🧵 线程2处理: {len(contacts_thread2)} 个联系人")
    print(f"🧵 线程3处理: {len(contacts_thread3)} 个联系人")
    print(f"🧵 线程4处理: {len(contacts_thread4)} 个联系人")

    # 创建线程安全的共享数据
    results = []
    stats = {'processed': 0, 'errors': 0}
    lock = threading.Lock()

    # 创建并启动4个线程
    start_time = time.time()

    thread1 = threading.Thread(target=process_contacts_thread,
                              args=(contacts_thread1, 1, results, lock, stats, target_date))
    thread2 = threading.Thread(target=process_contacts_thread,
                              args=(contacts_thread2, 2, results, lock, stats, target_date))
    thread3 = threading.Thread(target=process_contacts_thread,
                              args=(contacts_thread3, 3, results, lock, stats, target_date))
    thread4 = threading.Thread(target=process_contacts_thread,
                              args=(contacts_thread4, 4, results, lock, stats, target_date))

    thread1.start()
    thread2.start()
    thread3.start()
    thread4.start()

    # 等待四个线程完成
    thread1.join()
    thread2.join()
    thread3.join()
    thread4.join()

    end_time = time.time()

    print("\n" + "=" * 60)
    print(".2f")
    print(f"📊 有聊天记录的联系人: {len(results)}")
    print(f"✅ 成功处理的联系人: {stats['processed']}")
    print(f"❌ 处理失败的联系人: {stats['errors']}")

    # 保存结果
    if results:
        filename = save_results(results, target_date)
        if filename:
            print(f"✅ 结果已保存到文件: {filename}")
    else:
        print("📭 没有找到任何聊天记录")

if __name__ == "__main__":
    main()
