from typing import Dict, Optional, List
from .chatlog_service import ChatlogService
from .deepseek_service import DeepseekService
import re
import urllib.parse
from datetime import datetime

class SummaryService:
    def __init__(self):
        self.chatlog_service = ChatlogService()
        self.deepseek_service = DeepseekService()
    
    def process_summary_request(self, query: str, timeRange: str = None, contact: str = None) -> Dict:
        """
        处理用户的总结请求
        Args:
            query: 用户查询，例如："2025年1月1日到2月02日我和张昊熙的聊天记录"
        Returns:
            包含总结结果和详细信息的字典
        """
        result = {
            'success': False,
            'message': '',
            'summary': '',
            'contact_info': None,
            'chatlog_count': 0,
            'time_range': '',
            'query': query
        }
        
        try:
            # 1. 解析用户查询 - 优先使用直接传入的参数
            if timeRange and contact:
                time_range = timeRange
                contact_name = contact
                print(f"[INFO] 使用直接参数: 时间={time_range}, 联系人={contact_name}")
            else:
                # 兼容旧的查询字符串格式
                parsed_query = self._parse_user_query(query)
                if not parsed_query:
                    result['message'] = '无法解析查询请求，请提供时间范围和联系人参数'
                    return result
                
                time_range = parsed_query['time_range']
                contact_name = parsed_query['contact_name']
            
            result['time_range'] = time_range
            
            # 2. 查找联系人
            contacts = self.chatlog_service.search_contacts(contact_name)
            if not contacts:
                result['message'] = f'未找到联系人：{contact_name}'
                return result
            
            # 找到联系人
            print(f"[INFO] 找到 {len(contacts)} 个匹配的联系人")
            
            # 判断联系人数量，决定处理方式
            if len(contacts) > 1:
                # 多个联系人，需要用户选择
                print(f"[INFO] 发现多个联系人，需要用户选择")
                result['success'] = False
                result['need_contact_selection'] = True
                result['contacts'] = []
                
                # 为每个联系人添加索引和显示信息
                for i, contact in enumerate(contacts):
                    contact_display = {
                        'index': i,
                        'NickName': contact.get('NickName', ''),
                        'Remark': contact.get('Remark', ''),
                        'UserName': contact.get('UserName', ''),
                        'Alias': contact.get('Alias', ''),
                        'display_name': contact.get('Remark') or contact.get('NickName') or contact.get('UserName', '未知')
                    }
                    result['contacts'].append(contact_display)
                
                result['time_range'] = time_range
                result['original_query'] = query
                result['message'] = f'找到 {len(contacts)} 个匹配的联系人，请选择要查询的联系人'
                return result
            
            # 单个联系人，直接处理
            target_contact = contacts[0]
            result['contact_info'] = target_contact
            
            # 强制使用NickName字段（微信昵称）
            nick_name = (target_contact.get('NickName') or 
                        target_contact.get('nickName') or 
                        target_contact.get('nick_name'))
            
            if not nick_name or not nick_name.strip():
                result['message'] = f'联系人"{contact_name}"缺少微信昵称(NickName)字段，无法进行查询。联系人数据: {target_contact}'
                return result
            
            contact_identifier = nick_name.strip()
            print(f"[INFO] 强制使用微信昵称: {contact_identifier}")
            print(f"[INFO] 昵称URL编码前: '{contact_identifier}'")
            
            # 3. 获取聊天记录
            # 显示URL编码结果（用于调试）
            encoded_nickname = urllib.parse.quote(contact_identifier)
            print(f"[INFO] 昵称URL编码后: '{encoded_nickname}'")
            print(f"[INFO] 查询聊天记录: 时间范围={time_range}, 联系人昵称={contact_identifier}")
            print(f"[INFO] 构建的API URL: {self.chatlog_service.base_url}/chatlog?time={time_range}&talker={encoded_nickname}")
            
            chatlog = self.chatlog_service.get_chatlog(time_range, contact_identifier)
            result['chatlog_count'] = len(chatlog)
            
            if not chatlog:
                result['message'] = f'在指定时间范围内未找到与{contact_name}的聊天记录'
                return result
            
            # 4. 返回聊天记录数据，不进行AI总结
            result['success'] = True
            result['summary'] = f'已找到 {len(chatlog)} 条聊天记录，您可以开始提问了。'
            result['message'] = f'成功加载了{len(chatlog)}条聊天记录'
            result['chatlog_data'] = chatlog  # 返回聊天记录数据供对话使用
            
        except Exception as e:
            result['message'] = f'处理请求时发生错误：{str(e)}'
        
        return result
    
    def process_contact_selection(self, contact_index: int, time_range: str, original_query: str, contact_name: str) -> Dict:
        """
        处理用户选择联系人后的查询
        Args:
            contact_index: 用户选择的联系人索引
            time_range: 时间范围
            original_query: 原始查询
            contact_name: 联系人名称
        Returns:
            查询结果
        """
        result = {
            'success': False,
            'message': '',
            'time_range': time_range,
            'contact_info': None,
            'chatlog_count': 0,
            'summary': ''
        }
        
        try:
            print(f"[INFO] 处理用户选择的联系人: 索引={contact_index}, 联系人名称={contact_name}")
            print(f"📋 请求详情: 时间范围={time_range}, 原始查询={original_query}")
            
            # 重新搜索联系人
            contacts = self.chatlog_service.search_contacts(contact_name)
            if not contacts or contact_index >= len(contacts):
                result['message'] = f'选择的联系人无效，索引: {contact_index}'
                return result
            
            # 获取选择的联系人
            target_contact = contacts[contact_index]
            result['contact_info'] = target_contact
            
            print(f"[INFO] 选择的联系人: {target_contact}")
            
            # 强制使用NickName字段（微信昵称）
            nick_name = (target_contact.get('NickName') or 
                        target_contact.get('nickName') or 
                        target_contact.get('nick_name'))
            
            if not nick_name or not nick_name.strip():
                result['message'] = f'选择的联系人缺少微信昵称(NickName)字段，无法进行查询。联系人数据: {target_contact}'
                return result
            
            contact_identifier = nick_name.strip()
            print(f"[INFO] 强制使用微信昵称: {contact_identifier}")
            
            # 获取聊天记录
            encoded_nickname = urllib.parse.quote(contact_identifier)
            print(f"[INFO] 昵称URL编码后: '{encoded_nickname}'")
            print(f"[INFO] 查询聊天记录: 时间范围={time_range}, 联系人昵称={contact_identifier}")
            
            chatlog = self.chatlog_service.get_chatlog(time_range, contact_identifier)
            result['chatlog_count'] = len(chatlog)
            
            if not chatlog:
                result['message'] = f'在指定时间范围内未找到与所选联系人的聊天记录'
                return result
            
            # 返回聊天记录数据，不进行AI总结
            result['success'] = True
            result['summary'] = f'已找到 {len(chatlog)} 条聊天记录，您可以开始提问了。'
            result['message'] = f'成功总结了{len(chatlog)}条聊天记录'
            result['chatlog_data'] = chatlog  # 返回聊天记录数据供对话使用
            
        except Exception as e:
            result['message'] = f'处理联系人选择时发生错误：{str(e)}'
        
        return result
    
    def _parse_user_query(self, query: str) -> Optional[Dict]:
        """
        解析用户查询，提取时间范围和联系人姓名
        Args:
            query: 用户查询字符串
        Returns:
            解析结果字典或None
        """
        # 匹配模式：YYYY年MM月DD日到YYYY年MM月DD日我和XXX的聊天记录
        patterns = [
            # 标准格式：2025年1月1日到2月2日我和张三的聊天记录
            r'(\d{4})年(\d{1,2})月(\d{1,2})日到(\d{1,2})月(\d{1,2})日.*?和(.+?)的聊天记录',
            # 完整格式：2025年1月1日到2025年2月2日我和张三的聊天记录
            r'(\d{4})年(\d{1,2})月(\d{1,2})日到(\d{4})年(\d{1,2})月(\d{1,2})日.*?和(.+?)的聊天记录',
            # 简化格式：1月1日到2月2日和张三的聊天记录
            r'(\d{1,2})月(\d{1,2})日到(\d{1,2})月(\d{1,2})日.*?和(.+?)的聊天记录',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, query)
            if match:
                return self._extract_time_and_contact(match, pattern)
        
        # 如果没有匹配到，尝试简单的格式
        # 例如：张三 2025-01-01到2025-02-02
        simple_pattern = r'(.+?)\s*(\d{4}-\d{1,2}-\d{1,2})到(\d{4}-\d{1,2}-\d{1,2})'
        match = re.search(simple_pattern, query)
        if match:
            contact_name = match.group(1).strip()
            start_date = match.group(2)
            end_date = match.group(3)
            return {
                'time_range': f"{start_date}~{end_date}",
                'contact_name': contact_name
            }
        
        return None
    
    def _extract_time_and_contact(self, match, pattern: str) -> Dict:
        """
        从正则匹配结果中提取时间范围和联系人
        """
        groups = match.groups()
        
        if r'(\d{4})年(\d{1,2})月(\d{1,2})日到(\d{4})年(\d{1,2})月(\d{1,2})日' in pattern:
            # 完整格式：2025年1月1日到2025年2月2日
            start_year, start_month, start_day, end_year, end_month, end_day, contact = groups
            start_date = f"{start_year}-{start_month.zfill(2)}-{start_day.zfill(2)}"
            end_date = f"{end_year}-{end_month.zfill(2)}-{end_day.zfill(2)}"
        elif r'(\d{4})年(\d{1,2})月(\d{1,2})日到(\d{1,2})月(\d{1,2})日' in pattern:
            # 简化格式：2025年1月1日到2月2日
            year, start_month, start_day, end_month, end_day, contact = groups
            start_date = f"{year}-{start_month.zfill(2)}-{start_day.zfill(2)}"
            end_date = f"{year}-{end_month.zfill(2)}-{end_day.zfill(2)}"
        elif r'(\d{1,2})月(\d{1,2})日到(\d{1,2})月(\d{1,2})日' in pattern:
            # 当年格式：1月1日到2月2日
            current_year = datetime.now().year
            start_month, start_day, end_month, end_day, contact = groups
            start_date = f"{current_year}-{start_month.zfill(2)}-{start_day.zfill(2)}"
            end_date = f"{current_year}-{end_month.zfill(2)}-{end_day.zfill(2)}"
        else:
            return None
        
        return {
            'time_range': f"{start_date}~{end_date}",
            'contact_name': contact.strip()
        }
    
    def check_services_status(self) -> Dict:
        """
        检查所有服务的状态
        """
        return {
            'chatlog_service': self.chatlog_service.check_service_status(),
            'deepseek_service': self.deepseek_service.check_api_status()
        }
    
    def search_contacts(self, keyword: str) -> List[Dict]:
        """
        搜索联系人（用于前端联系人搜索功能）
        """
        return self.chatlog_service.search_contacts(keyword)
    
    def get_sessions(self, date_filter: str = None) -> Dict:
        """
        获取最近会话数据
        Args:
            date_filter: 日期筛选，格式为 YYYY-MM-DD，如 "2025-09-02"
        Returns:
            包含会话数据的字典
        """
        result = {
            'success': False,
            'message': '',
            'sessions': [],
            'count': 0,
            'date_filter': date_filter
        }
        
        try:
            print(f"[INFO] 获取会话数据，日期筛选: {date_filter}")
            
            # 调用chatlog_service获取会话数据
            sessions = self.chatlog_service.get_sessions(date_filter)
            
            if sessions:
                result['success'] = True
                result['sessions'] = sessions
                result['count'] = len(sessions)
                result['message'] = f'成功获取 {len(sessions)} 个会话'
                
                if date_filter:
                    result['message'] = f'成功获取 {date_filter} 的 {len(sessions)} 个会话'
            else:
                result['message'] = '未找到会话数据'
                if date_filter:
                    result['message'] = f'未找到 {date_filter} 的会话数据'
                
        except Exception as e:
            result['message'] = f'获取会话数据时发生错误：{str(e)}'
        
        return result
    
    def get_daily_summary(self, target_date: str = None) -> Dict:
        """
        获取指定日期的聊天记录总结
        Args:
            target_date: 目标日期，格式为 YYYY-MM-DD，如 "2025-09-02"。如果为None，则使用今天
        Returns:
            包含总结结果的字典
        """
        from datetime import datetime
        
        if target_date is None:
            target_date = datetime.now().strftime('%Y-%m-%d')
        
        result = {
            'success': False,
            'message': '',
            'summary': '',
            'date': target_date,
            'total_messages': 0,
            'active_contacts': 0,
            'contact_details': []
        }
        
        try:
            print(f"[INFO] 开始生成 {target_date} 的每日总结")
            
            # 1. 获取当日所有会话数据
            sessions = self.chatlog_service.get_sessions(target_date)
            
            if not sessions:
                result['message'] = f'{target_date} 没有找到任何聊天活动'
                return result
            
            print(f"[INFO] 找到 {len(sessions)} 条当日会话记录")
            
            # 2. 分析会话数据，按联系人分组
            contact_stats = {}
            total_messages = 0
            
            for session in sessions:
                contact = session.get('nickName', '未知联系人') or session.get('userName', '未知联系人')
                content = session.get('content', '').strip()
                
                if not content:  # 跳过空消息
                    continue
                
                if contact not in contact_stats:
                    contact_stats[contact] = {
                        'name': contact,
                        'message_count': 0,
                        'messages': []
                    }
                
                contact_stats[contact]['message_count'] += 1
                contact_stats[contact]['messages'].append({
                    'time': session.get('nTime', ''),
                    'content': content[:100]  # 限制长度
                })
                total_messages += 1
            
            # 3. 排序联系人（按消息数量）
            sorted_contacts = sorted(contact_stats.items(), 
                                   key=lambda x: x[1]['message_count'], 
                                   reverse=True)
            
            # 4. 构建总结内容
            active_contacts = len(sorted_contacts)
            
            # 5. 准备给DeepSeek的数据
            summary_data = {
                'date': target_date,
                'total_messages': total_messages,
                'active_contacts': active_contacts,
                'top_contacts': []
            }
            
            # 取前10个最活跃的联系人
            for contact_name, stats in sorted_contacts[:10]:
                contact_info = {
                    'name': contact_name,
                    'message_count': stats['message_count'],
                    'recent_messages': stats['messages'][-3:]  # 最近3条消息
                }
                summary_data['top_contacts'].append(contact_info)
            
            # 6. 调用DeepSeek生成智能总结
            ai_summary = self._generate_daily_summary_with_ai(summary_data)
            
            # 7. 构建返回结果
            result['success'] = True
            result['summary'] = ai_summary
            result['total_messages'] = total_messages
            result['active_contacts'] = active_contacts
            result['contact_details'] = [
                {
                    'name': stats['name'],
                    'message_count': stats['message_count']
                }
                for _, stats in sorted_contacts[:5]  # 前5个最活跃联系人
            ]
            result['message'] = f'成功生成 {target_date} 的每日总结'
            
        except Exception as e:
            result['message'] = f'生成每日总结时发生错误：{str(e)}'
            print(f"[ERROR] 每日总结生成失败: {e}")
        
        return result
    
    def _generate_daily_summary_with_ai(self, summary_data: Dict) -> str:
        """
        使用DeepSeek生成智能每日总结
        """
        try:
            # 构建给AI的提示词
            prompt = f"""请根据以下微信聊天数据，生成一份简洁的每日总结报告：

日期：{summary_data['date']}
总消息数：{summary_data['total_messages']}条
活跃联系人数：{summary_data['active_contacts']}人

主要活跃联系人：
"""
            
            for contact in summary_data['top_contacts']:
                prompt += f"\n• {contact['name']}：{contact['message_count']}条消息"
                if contact['recent_messages']:
                    prompt += "\n  最近消息："
                    for msg in contact['recent_messages']:
                        prompt += f"\n    - {msg['content'][:50]}..."
            
            prompt += """

请生成一份包含以下内容的总结：
1. 整体活动概况
2. 主要交流对象和话题
3. 有趣或重要的发现
4. 简短的每日回顾

要求：
- 语言简洁自然
- 突出重点信息
- 保持客观中性
- 字数控制在200-300字
"""
            
            # 调用DeepSeek API
            ai_response = self.deepseek_service.get_completion(prompt)
            return ai_response
            
        except Exception as e:
            print(f"[ERROR] AI总结生成失败: {e}")
            # fallback到简单总结
            return self._generate_simple_summary(summary_data)
    
    def _generate_simple_summary(self, summary_data: Dict) -> str:
        """
        生成简单的文本总结（AI调用失败时的fallback）
        """
        date = summary_data['date']
        total = summary_data['total_messages']
        contacts = summary_data['active_contacts']
        
        summary = f"[每日总结] {date}\n\n"
        summary += f"今日总共收发 {total} 条消息，与 {contacts} 位联系人有过交流。\n\n"
        
        if summary_data['top_contacts']:
            summary += "最活跃的联系人：\n"
            for i, contact in enumerate(summary_data['top_contacts'][:3], 1):
                summary += f"{i}. {contact['name']} - {contact['message_count']}条消息\n"
        
        summary += f"\n今天的社交活动{'比较活跃' if total > 50 else '相对平静'}，"
        summary += f"主要交流集中在{'多个联系人' if contacts > 5 else '少数几个联系人'}之间。"
        
        return summary 