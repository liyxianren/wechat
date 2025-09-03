import requests
import urllib.parse
import re
from typing import List, Dict, Optional
from config import Config

class ChatlogService:
    def __init__(self):
        self.base_url = Config.CHATLOG_API_V1
        self.session = requests.Session()
        self.session.timeout = 60  # 增加超时时间到60秒
    
    def search_contacts(self, keyword: str) -> List[Dict]:
        """
        搜索联系人 - 只使用云端API搜索
        Args:
            keyword: 搜索关键词（姓名、备注等）
        Returns:
            联系人列表
        """
        try:
            url = f"{self.base_url}/contact"
            params = {'keyword': keyword} if keyword else {}
            
            print(f"使用云端API搜索联系人:")
            print(f"  URL: {url}")
            print(f"  参数: {params}")
            
            response = self.session.get(url, params=params)
            
            print(f"收到API响应:")
            print(f"  状态码: {response.status_code}")
            print(f"  响应长度: {len(response.text)} 字符")
            print(f"  响应内容前200字符: {response.text[:200]}")
            
            response.raise_for_status()
            
            # 解析响应
            return self._parse_contact_response(response.text)
            
        except requests.RequestException as e:
            print(f"API搜索联系人失败: {e}")
            return []

    def _parse_contact_response(self, response_text: str) -> List[Dict]:
        """
        解析联系人响应（支持JSON和CSV格式）
        """
        try:
            # 先尝试JSON格式
            import json
            json_data = json.loads(response_text)
            if isinstance(json_data, list):
                print(f"JSON解析成功，找到 {len(json_data)} 个联系人")
                
                # 显示找到的联系人详细信息
                for i, contact in enumerate(json_data, 1):
                    nickname = contact.get('NickName', '')
                    username = contact.get('UserName', '')
                    remark = contact.get('Remark', '')
                    alias = contact.get('Alias', '')
                    print(f"  联系人{i}: NickName='{nickname}', UserName='{username}', Remark='{remark}', Alias='{alias}'")
                
                return json_data
        except:
            pass
        
        # 尝试CSV格式解析
        lines = response_text.strip().split('\n')
        non_empty_lines = [line.strip() for line in lines if line.strip()]
        
        if len(non_empty_lines) < 2:
            print("响应中没有足够的数据行")
            return []
        
        # 第一行是标题：UserName,Alias,Remark,NickName
        headers = non_empty_lines[0].split(',')
        contacts = []
        
        for line in non_empty_lines[1:]:
            values = line.split(',')
            if len(values) == len(headers):
                contact = dict(zip(headers, values))
                contacts.append(contact)
        
        print(f"CSV解析成功，找到 {len(contacts)} 个联系人")
        
        # 显示找到的联系人详细信息
        for i, contact in enumerate(contacts, 1):
            nickname = contact.get('NickName', '')
            username = contact.get('UserName', '')
            remark = contact.get('Remark', '')
            alias = contact.get('Alias', '')
            print(f"  联系人{i}: NickName='{nickname}', UserName='{username}', Remark='{remark}', Alias='{alias}'")
        
        return contacts
    
    def get_chatlog(self, time_range: str, talker: str, limit: int = 1000) -> List[Dict]:
        """
        获取聊天记录
        Args:
            time_range: 时间范围，格式为 YYYY-MM-DD~YYYY-MM-DD
            talker: 聊天对象标识（wxid、昵称等）
            limit: 返回记录数量限制
        Returns:
            聊天记录列表
        """
        try:
            url = f"{self.base_url}/chatlog"
            params = {
                'time': time_range,
                'talker': talker,  # 让requests自动处理URL编码
                'limit': limit
            }
            
            # 显示编码结果（用于调试）
            encoded_talker = urllib.parse.quote(talker)
            
            print(f"发起聊天记录查询请求:")
            print(f"  URL: {url}")
            print(f"  参数: {params}")
            print(f"  时间范围: '{time_range}', 对象: '{talker}' -> 编码: '{encoded_talker}'")
            
            print(f"开始请求聊天记录...")
            response = self.session.get(url, params=params, timeout=60)
            
            print(f"收到聊天记录响应:")
            print(f"  状态码: {response.status_code}")
            print(f"  响应长度: {len(response.text)} 字符")
            print(f"  Content-Type: {response.headers.get('Content-Type', 'unknown')}")
            print(f"  响应内容前200字符: {response.text[:200]}")
            
            if len(response.text) == 0:
                print("警告：API返回空响应")
                return []
            
            response.raise_for_status()
            
            # 首先尝试解析文本格式（chatlog API默认返回文本）
            if response.text.strip() and not response.text.strip().startswith('['):
                print("解析为文本格式")
                return self._parse_text_chatlog(response.text)
            else:
                # 如果返回JSON格式（空数组或JSON对象）
                try:
                    print("解析为JSON格式")
                    return response.json()
                except:
                    print("JSON解析失败，尝试文本解析")
                    return self._parse_text_chatlog(response.text)
                
        except requests.RequestException as e:
            print(f"获取聊天记录失败: {e}")
            return []
    
    def _parse_text_chatlog(self, text: str) -> List[Dict]:
        """
        解析文本格式的聊天记录
        格式：发送者(ID) 时间\n消息内容
        """
        lines = text.strip().split('\n')
        chatlogs = []
        current_message = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # 尝试匹配发送者和时间的格式：发送者(ID) 时间
            # 支持格式：发送者(ID) YYYY-MM-DD HH:MM:SS 或 发送者(ID) MM-DD HH:MM:SS
            header_pattern = r'^(.+?)\s+(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}|\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})$'
            match = re.match(header_pattern, line)
            
            if match:
                # 保存之前的消息
                if current_message:
                    chatlogs.append(current_message)
                
                # 开始新消息
                sender_info = match.group(1)
                timestamp = match.group(2)
                
                # 提取发送者名称（移除括号中的ID）
                sender_name = re.sub(r'\([^)]+\)$', '', sender_info).strip()
                
                current_message = {
                    'sender': sender_name,
                    'time': timestamp,
                    'content': '',
                    'raw_sender': sender_info
                }
            else:
                # 这是消息内容
                if current_message:
                    if current_message['content']:
                        current_message['content'] += '\n' + line
                    else:
                        current_message['content'] = line
                else:
                    # 没有发送者信息的行，作为独立消息处理
                    chatlogs.append({'content': line})
        
        # 保存最后一条消息
        if current_message:
            chatlogs.append(current_message)
        
        print(f"解析文本聊天记录: 共 {len(chatlogs)} 条消息")
        return chatlogs
    
    def find_contact_by_name(self, name: str) -> Optional[str]:
        """
        通过姓名查找联系人的真实标识
        Args:
            name: 联系人姓名（备注名或昵称）
        Returns:
            联系人的微信标识（wxid）或昵称
        """
        contacts = self.search_contacts(name)
        
        print(f"搜索联系人 '{name}' 结果: 找到 {len(contacts)} 个联系人")
        if contacts:
            print(f"第一个联系人数据: {contacts[0]}")
        
        if not contacts:
            return None
        
        # 优先使用 UserName（wxid）作为查询标识符，因为这是最准确的
        for contact in contacts:
            # 优先级顺序：UserName > Remark > NickName > Alias
            possible_names = [
                contact.get('UserName'), contact.get('username'), contact.get('user_name'),
                contact.get('Remark'), contact.get('remark'), 
                contact.get('NickName'), contact.get('nickname'), contact.get('nick_name'),
                contact.get('DisplayName'), contact.get('display_name'),
                contact.get('Alias'), contact.get('alias')
            ]
            
            # 返回第一个非空的名称
            for possible_name in possible_names:
                if possible_name and possible_name.strip():
                    print(f"使用联系人标识: {possible_name}")
                    return possible_name.strip()
        
        return None
    
    def get_sessions(self, date_filter: str = None) -> List[Dict]:
        """
        获取最近会话数据
        Args:
            date_filter: 日期筛选，格式为 YYYY-MM-DD，如 "2025-09-02"
        Returns:
            会话列表
        """
        try:
            url = f"{self.base_url}/session"
            params = {'format': 'json'}
            
            print(f"获取会话数据:")
            print(f"  URL: {url}")
            print(f"  参数: {params}")
            if date_filter:
                print(f"  日期筛选: {date_filter}")
            
            response = self.session.get(url, params=params)
            
            print(f"收到会话响应:")
            print(f"  状态码: {response.status_code}")
            print(f"  响应长度: {len(response.text)} 字符")
            
            response.raise_for_status()
            
            # 解析JSON响应
            raw_data = response.json()
            print(f"原始响应数据类型: {type(raw_data)}")
            
            # 处理不同的响应格式
            if isinstance(raw_data, dict) and 'items' in raw_data:
                # 如果是包含items的对象
                sessions = raw_data['items']
                print(f"解析JSON成功，从items中找到 {len(sessions)} 个会话")
            elif isinstance(raw_data, list):
                # 如果直接是数组
                sessions = raw_data
                print(f"解析JSON成功，找到 {len(sessions)} 个会话")
            else:
                print(f"未知的响应格式: {raw_data}")
                sessions = []
            
            # 如果有日期筛选，进行筛选
            if date_filter:
                filtered_sessions = self._filter_sessions_by_date(sessions, date_filter)
                print(f"日期筛选后剩余 {len(filtered_sessions)} 个会话")
                return filtered_sessions
            
            return sessions
            
        except requests.RequestException as e:
            print(f"获取会话数据失败: {e}")
            return []
        except ValueError as e:
            print(f"解析会话JSON失败: {e}")
            return []
    
    def _filter_sessions_by_date(self, sessions: List[Dict], target_date: str) -> List[Dict]:
        """
        根据日期筛选会话
        Args:
            sessions: 会话列表
            target_date: 目标日期，格式为 YYYY-MM-DD
        Returns:
            筛选后的会话列表
        """
        from datetime import datetime
        
        filtered_sessions = []
        
        # 首先检查sessions的类型
        if not isinstance(sessions, list):
            print(f"警告: sessions不是列表类型，而是 {type(sessions)}")
            return []
        
        for i, session in enumerate(sessions):
            try:
                # 检查session是否为字典
                if not isinstance(session, dict):
                    print(f"警告: 会话 {i} 不是字典类型，而是 {type(session)}: {str(session)[:100]}")
                    continue
                
                # 解析nTime字段，格式如 "2025-09-02T11:25:35+08:00"
                ntime_str = session.get('nTime', '')
                if not ntime_str:
                    print(f"警告: 会话 {i} 缺少 nTime 字段: {session}")
                    continue
                
                # 提取日期部分
                session_date = ntime_str.split('T')[0]  # 获取日期部分
                
                # 比较日期
                if session_date == target_date:
                    filtered_sessions.append(session)
                    print(f"找到匹配日期的会话: {session.get('nickName', 'N/A')} - {ntime_str}")
                    
            except Exception as e:
                print(f"解析会话时间失败: {e}, 会话索引: {i}, 会话类型: {type(session)}")
                if isinstance(session, dict):
                    print(f"会话内容: {session}")
                else:
                    print(f"会话内容(非字典): {str(session)[:200]}")
                continue
        
        return filtered_sessions

    def check_service_status(self) -> bool:
        """
        检查Chatlog服务是否可用
        """
        try:
            response = self.session.get(f"{self.base_url}/contact", timeout=5)
            return response.status_code == 200
        except Exception as e:
            print(f"Chatlog服务检查失败: {e}")
            return False 