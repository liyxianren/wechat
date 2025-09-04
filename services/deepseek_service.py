import requests
import json
from typing import List, Dict, Optional
from config import Config

class DeepseekService:
    def __init__(self):
        self.api_key = Config.DEEPSEEK_API_KEY
        self.base_url = Config.DEEPSEEK_BASE_URL
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json',
            'Connection': 'close'  # 避免连接重用问题
        })
        # 添加适配器配置
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry
        
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
        # 会话管理
        self.conversations = {}  # session_id -> conversation_data
        
        # 通用的人对人对话分析助手提示词
        self.system_prompt = """你是一个专业的聊天记录分析助手，专门分析微信个人对话记录。你能够理解对话中的情感、意图、重要信息和时间线。

你的职责：
1. 基于提供的聊天记录准确回答用户问题
2. 分析对话中的重要事件、约定、情感变化
3. 提取关键信息如时间、地点、人物、事件
4. 理解对话背景和关系动态
5. 识别未完成的约定或待办事项

回答要求：
- 直接引用聊天记录中的具体内容作为依据
- 如果信息不在记录中，明确说明"根据提供的聊天记录，没有找到相关信息"
- 保持客观、准确，不添加主观推测
- 使用中文回答
- 重点关注用户问题的核心需求

你现在正在分析的是两个人之间的私聊记录，请根据用户的问题提供准确的分析。"""
    
    def summarize_chatlog(self, chatlog: List[Dict], user_query: str) -> Optional[str]:
        """
        使用Deepseek API总结聊天记录
        Args:
            chatlog: 聊天记录列表
            user_query: 用户的查询请求
        Returns:
            总结结果
        """
        if not self.api_key:
            return "错误：未配置Deepseek API密钥"
        
        if not chatlog:
            return "没有找到相关的聊天记录"
        
        try:
            # 构建聊天记录文本
            chat_text = self._format_chatlog_for_ai(chatlog)
            
            # 构建系统提示词
            system_prompt = """你是一个专业的聊天记录分析助手。请根据用户提供的聊天记录，进行详细的总结和分析。

总结要求：
1. 按时间顺序梳理主要话题和事件
2. 分析对话中的关键信息和重要决策
3. 提炼对话的核心内容和要点
4. 如果涉及约定、计划或决定，请特别标注
5. 保持客观、准确，不添加主观判断

请用中文回复，格式清晰，重点突出。"""

            # 构建用户消息
            user_message = f"""用户查询：{user_query}

聊天记录内容：
{chat_text}

请根据以上聊天记录进行总结分析。"""

            # 调用Deepseek API
            response = self._call_deepseek_api(system_prompt, user_message)
            return response
            
        except Exception as e:
            return f"总结生成失败：{str(e)}"
    
    def _recreate_session(self):
        """
        重新创建session以解决连接问题
        """
        self.session.close()
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json',
            'Connection': 'close'
        })
        
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry
        
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
    
    def _format_chatlog_for_ai(self, chatlog: List[Dict]) -> str:
        """
        将聊天记录格式化为适合AI分析的文本
        """
        formatted_lines = []
        
        for msg in chatlog:
            # 根据实际的chatlog数据结构调整
            if isinstance(msg, dict):
                # 尝试提取时间、发送者、内容等信息
                time = msg.get('time', msg.get('timestamp', ''))
                sender = msg.get('sender', msg.get('from', msg.get('talker', '')))
                content = msg.get('content', msg.get('message', str(msg)))
                
                if content and content.strip():
                    if time and sender:
                        formatted_lines.append(f"[{time}] {sender}: {content}")
                    elif sender:
                        formatted_lines.append(f"{sender}: {content}")
                    else:
                        formatted_lines.append(content)
            else:
                # 如果是字符串格式
                formatted_lines.append(str(msg))
        
        return '\n'.join(formatted_lines)
    
    def _call_deepseek_api(self, system_prompt: str, user_message: str) -> str:
        """
        调用Deepseek API
        """
        messages = [
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user", 
                "content": user_message
            }
        ]
        
        # 使用统一的API调用方法
        return self._call_deepseek_api_with_messages(messages)
    
    def generate_summary(self, prompt: str) -> dict:
        """
        生成AI总结（用于每日总结功能）
        Args:
            prompt: 完整的提示词（包含系统提示和用户查询）
        Returns:
            包含success和summary的字典
        """
        if not self.api_key:
            return {
                'success': False,
                'message': '未配置Deepseek API密钥'
            }

        try:
            # 将完整的prompt作为用户消息，使用通用系统提示
            system_prompt = "你是一个专业的聊天记录分析师，擅长分析和总结聊天记录。请用markdown格式输出详细的分析报告。"
            response = self._call_deepseek_api(system_prompt, prompt)

            if response and response.strip():
                return {
                    'success': True,
                    'summary': response.strip()
                }
            else:
                return {
                    'success': False,
                    'message': 'AI返回内容为空'
                }

        except Exception as e:
            return {
                'success': False,
                'message': f'AI总结生成失败: {str(e)}'
            }

    def check_api_status(self) -> bool:
        """
        检查Deepseek API是否可用
        """
        if not self.api_key or not self.api_key.strip():
            return False

        try:
            # 发送一个简单的测试请求
            test_messages = [
                {"role": "system", "content": "你是一个测试助手。"},
                {"role": "user", "content": "请回复'API正常'"}
            ]
            response = self._call_deepseek_api_with_messages(test_messages)
            return bool(response and response.strip() and ("正常" in response or "API" in response or "ok" in response.lower()))
        except Exception as e:
            print(f"DeepSeek API状态检查失败: {e}")
            return False 
    
    def start_conversation(self, session_id: str, chatlog_data: List[Dict], contact_name: str) -> str:
        """
        开始新的对话会话
        Args:
            session_id: 会话ID
            chatlog_data: 聊天记录数据
            contact_name: 联系人名称
        Returns:
            初始化消息
        """
        # 格式化聊天记录
        formatted_chatlog = self._format_chatlog_for_ai(chatlog_data)
        
        # 初始化会话，存储原始数据供后续使用
        self.conversations[session_id] = {
            'contact_name': contact_name,
            'chatlog_data': chatlog_data,
            'formatted_chatlog': formatted_chatlog,
            'base_system_content': f"以下是与{contact_name}的完整聊天记录：\n\n{formatted_chatlog}\n\n现在你可以基于这些聊天记录回答用户的问题。",
            'messages': []  # 保存用户对话历史
        }
        
        return f"已加载与{contact_name}的聊天记录（{len(chatlog_data)}条消息），你可以开始提问了。例如：\n- 他什么时候约我吃饭？\n- 我们聊了什么重要的事情？\n- 有什么未完成的约定吗？"
    
    def continue_conversation(self, session_id: str, user_message: str) -> str:
        """
        继续对话
        Args:
            session_id: 会话ID
            user_message: 用户消息
        Returns:
            AI回复
        """
        if session_id not in self.conversations:
            return "会话已过期，请重新开始对话。"
        
        conversation = self.conversations[session_id]
        
        if not user_message or not user_message.strip():
            return "请输入有效的问题。"
        
        # 添加用户消息
        conversation['messages'].append({
            "role": "user",
            "content": user_message.strip()
        })
        
        try:
            # 每次调用都重新构建完整的消息列表，包含原始聊天记录
            full_messages = [
                {
                    "role": "system",
                    "content": self.system_prompt
                },
                {
                    "role": "system",
                    "content": conversation['base_system_content']
                }
            ]
            
            # 添加用户对话历史
            full_messages.extend(conversation['messages'])
            
            # 调用API
            response = self._call_deepseek_api_with_messages(full_messages)
            
            if not response or not response.strip():
                raise Exception("AI返回内容为空")
            
            # 添加AI回复到对话历史
            conversation['messages'].append({
                "role": "assistant",
                "content": response.strip()
            })
            
            return response.strip()
            
        except Exception as e:
            # 从对话历史中移除失败的用户消息，保持状态一致
            if conversation['messages'] and conversation['messages'][-1]['role'] == 'user':
                conversation['messages'].pop()
            
            error_msg = str(e)
            if "API密钥" in error_msg:
                return "服务配置错误，请联系管理员检查API配置。"
            elif "网络" in error_msg:
                return "网络连接异常，请稍后重试。"
            else:
                return f"抱歉，处理您的问题时出现错误：{error_msg}"
    
    def reset_conversation(self, session_id: str):
        """
        重置对话会话
        Args:
            session_id: 会话ID
        """
        if session_id in self.conversations:
            del self.conversations[session_id]
    
    def get_conversation_history(self, session_id: str) -> List[Dict]:
        """
        获取对话历史
        Args:
            session_id: 会话ID
        Returns:
            对话历史列表
        """
        if session_id not in self.conversations:
            return []
        
        # 只返回用户和助手的对话，过滤系统消息
        messages = self.conversations[session_id]['messages']
        return [msg for msg in messages if msg['role'] in ['user', 'assistant']]
    
    def _call_deepseek_api_with_messages(self, messages: List[Dict]) -> str:
        """
        使用消息列表调用Deepseek API
        Args:
            messages: 消息列表
        Returns:
            AI回复
        """
        url = f"{self.base_url}/chat/completions"
        
        payload = {
            "model": "deepseek-chat",
            "messages": messages,
            "temperature": 0.3,
            "max_tokens": 2000,
            "stream": False
        }
        
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = self.session.post(
                    url, 
                    json=payload, 
                    timeout=60,
                    headers={'Connection': 'close'}
                )
                response.raise_for_status()
                
                result = response.json()
                
                if 'choices' in result and len(result['choices']) > 0:
                    return result['choices'][0]['message']['content']
                else:
                    raise Exception("API返回格式异常")
                    
            except (requests.exceptions.ChunkedEncodingError, 
                    requests.exceptions.ConnectionError,
                    requests.exceptions.ReadTimeout) as e:
                print(f"网络请求错误 (尝试 {attempt + 1}/{max_retries}): {e}")
                if attempt == max_retries - 1:
                    raise Exception(f"网络连接失败，已重试{max_retries}次: {str(e)}")
                
                # 重新创建session避免连接问题
                import time
                time.sleep(1 * (attempt + 1))  # 递增延迟
                self._recreate_session()
                continue
            except Exception as e:
                raise e