#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
获取今天所有聊天对象的消息记录
通过Chatlog HTTP API实现
"""

import requests
import json
from datetime import datetime
import sys

class ChatlogAPI:
    def __init__(self, base_url="http://127.0.0.1:5030"):
        self.base_url = base_url
        
    def get_sessions(self, limit=1000):
        """获取所有会话列表"""
        url = f"{self.base_url}/api/v1/session"
        params = {
            'format': 'json',
            'limit': limit
        }
        
        try:
            response = requests.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            return data.get('items', [])
        except Exception as e:
            print(f"获取会话列表失败: {e}")
            return []
    
    def get_messages(self, date_str, talkers, limit=None, offset=0):
        """获取指定日期和对话者的消息"""
        url = f"{self.base_url}/api/v1/chatlog"
        params = {
            'time': date_str,
            'talker': ','.join(talkers) if isinstance(talkers, list) else talkers,
            'format': 'json',
            'offset': offset
        }
        
        if limit:
            params['limit'] = limit
            
        try:
            response = requests.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"获取消息失败: {e}")
            return []

def get_today_all_messages():
    """获取今天所有的聊天记录"""
    api = ChatlogAPI()
    
    # 获取今天的日期
    today = datetime.now().strftime('%Y-%m-%d')
    print(f"正在获取 {today} 的所有聊天记录...")
    
    # 步骤1: 获取所有会话
    print("1. 获取会话列表...")
    sessions = api.get_sessions()
    if not sessions:
        print("❌ 未获取到任何会话")
        return
        
    print(f"✅ 获取到 {len(sessions)} 个会话")
    
    # 提取所有对话者ID
    talker_ids = []
    for session in sessions:
        talker_id = session.get('userName')
        if talker_id:
            talker_ids.append(talker_id)
    
    print(f"📝 会话对象: {len(talker_ids)} 个")
    
    # 步骤2: 分批获取消息（避免URL过长）
    batch_size = 20  # 每批处理20个对话者
    all_messages = []
    
    for i in range(0, len(talker_ids), batch_size):
        batch_talkers = talker_ids[i:i + batch_size]
        print(f"2. 获取第 {i//batch_size + 1} 批消息 ({len(batch_talkers)} 个对话者)...")
        
        # 获取这批对话者的消息
        offset = 0
        limit = 1000  # 每次获取1000条
        
        while True:
            messages = api.get_messages(today, batch_talkers, limit, offset)
            if not messages or len(messages) == 0:
                break
                
            all_messages.extend(messages)
            print(f"   已获取 {len(messages)} 条消息 (总计: {len(all_messages)})")
            
            # 如果返回的消息数少于limit，说明没有更多消息了
            if len(messages) < limit:
                break
                
            offset += limit
    
    # 步骤3: 按时间排序
    print("3. 排序消息...")
    all_messages.sort(key=lambda x: x.get('seq', 0))
    
    # 步骤4: 输出结果
    print(f"\n✅ 完成! 共获取到 {len(all_messages)} 条今天的消息")
    
    # 统计各个对话者的消息数量
    talker_stats = {}
    for msg in all_messages:
        talker = msg.get('talker', 'Unknown')
        talker_name = msg.get('talkerName', talker)
        key = f"{talker_name}({talker})"
        talker_stats[key] = talker_stats.get(key, 0) + 1
    
    print(f"\n📊 消息分布:")
    for talker, count in sorted(talker_stats.items(), key=lambda x: x[1], reverse=True):
        print(f"  {talker}: {count} 条消息")
    
    return all_messages

def save_to_file(messages, filename=None):
    """保存消息到文件"""
    if not filename:
        today = datetime.now().strftime('%Y-%m-%d')
        filename = f"chatlog_all_{today}.json"
    
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(messages, f, ensure_ascii=False, indent=2)
        print(f"💾 消息已保存到: {filename}")
    except Exception as e:
        print(f"❌ 保存失败: {e}")

def export_to_text(messages, filename=None):
    """导出为纯文本格式"""
    if not filename:
        today = datetime.now().strftime('%Y-%m-%d')
        filename = f"chatlog_all_{today}.txt"
    
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            for msg in messages:
                # 格式化消息
                time_str = msg.get('time', '')
                sender_name = msg.get('senderName', msg.get('sender', 'Unknown'))
                talker_name = msg.get('talkerName', msg.get('talker', ''))
                content = msg.get('content', '')
                is_chatroom = msg.get('isChatRoom', False)
                is_self = msg.get('isSelf', False)
                
                # 构建消息行
                sender_prefix = "我" if is_self else sender_name
                chatroom_suffix = f" [{talker_name}]" if is_chatroom else ""
                
                line = f"{time_str} {sender_prefix}{chatroom_suffix}: {content}\n"
                f.write(line)
                
        print(f"📄 文本消息已保存到: {filename}")
    except Exception as e:
        print(f"❌ 导出失败: {e}")

if __name__ == "__main__":
    print("🚀 开始获取今天所有聊天记录...")
    
    # 获取消息
    messages = get_today_all_messages()
    
    if messages:
        # 询问用户是否保存
        choice = input(f"\n💡 是否保存消息? [j/t/n] (j=JSON格式, t=文本格式, n=不保存): ").lower().strip()
        
        if choice == 'j':
            save_to_file(messages)
        elif choice == 't':
            export_to_text(messages)
        elif choice == 'jt' or choice == 'tj':
            save_to_file(messages)
            export_to_text(messages)
        
        print("\n✨ 完成!")
    else:
        print("❌ 未获取到任何消息")