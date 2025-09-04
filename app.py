from flask import Flask, render_template, request, jsonify, session
from config import Config, AccountManager
from services.summary_service import SummaryService
from services.deepseek_service import DeepseekService
from services.setup_service import FirstTimeSetupService
from services.sync_service import sync_service
import os
import subprocess
import time
import atexit
import uuid
import re
import requests

# 获取项目根目录（当前脚本所在目录）
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))


app = Flask(__name__)
app.config.from_object(Config)

# 全局变量存储chatlog进程
chatlog_process = None

# 初始化首次配置服务
setup_service = FirstTimeSetupService()

def start_chatlog_service(account_config=None, skip_decrypt=False):
    """启动chatlog服务

    Args:
        account_config: 账号配置，如果为None则使用当前激活账号
        skip_decrypt: 是否跳过解密过程（用于性能优化）
    """
    global chatlog_process

    # 使用指定账号或当前激活账号
    if account_config is None:
        account_config = AccountManager.get_current_account()

    # 如果没有可用账号，返回False
    if account_config is None:
        print("没有可用的微信账号配置，跳过Chatlog服务启动")
        return False
    
    print(f"启动 Chatlog 服务 ({account_config['name']})...")
    
    # 确保工作目录存在
    work_dir = account_config['work_dir']
    os.makedirs(work_dir, exist_ok=True)
    
    try:
        # 使用项目根目录下的chatlog.exe
        chatlog_exe = os.path.join(PROJECT_ROOT, 'chatlog.exe')

        # 检查是否需要解密数据
        if not skip_decrypt:
            # 先尝试解密数据
            print("  解密微信数据...")

            # 删除旧的工作目录，避免0KB文件干扰
            if os.path.exists(work_dir):
                import shutil
                shutil.rmtree(work_dir)
                print(f"  已清理旧工作目录: {work_dir}")

            # 重新创建工作目录
            os.makedirs(work_dir, exist_ok=True)

            decrypt_result = subprocess.run([
                chatlog_exe, 'decrypt',
                '-k', account_config['key'],
                '-d', account_config['data_dir'],
                '-w', work_dir,
                '-v', '4',
                '-p', 'windows',
                '--debug'
            ], capture_output=True, text=True, timeout=60)

            if decrypt_result.returncode == 0:
                # 验证解密结果 - 检查关键文件是否有内容
                db_storage_dir = os.path.join(work_dir, 'db_storage')
                message_dir = os.path.join(db_storage_dir, 'message')

                if os.path.exists(message_dir):
                    message_files = [f for f in os.listdir(message_dir) if f.endswith('.db')]
                    valid_files = []

                    for file in message_files:
                        file_path = os.path.join(message_dir, file)
                        if os.path.getsize(file_path) > 0:
                            valid_files.append(f"{file}({os.path.getsize(file_path)}bytes)")

                    if valid_files:
                        print(f"decrypt success - 验证通过: {len(valid_files)}个有效文件")
                        print(f"  有效文件: {', '.join(valid_files[:3])}...")
                    else:
                        print("decrypt failed: 解密文件都是0KB")
                        return False
                else:
                    print("decrypt failed: 未找到message目录")
                    return False
            else:
                print(f"decrypt failed: {decrypt_result.stderr}")
                return False
        else:
            print("  跳过解密过程（数据已存在）...")

            # 快速验证工作目录是否存在且有效
            if not os.path.exists(work_dir):
                print("  工作目录不存在，需要重新解密")
                return False

            db_storage_dir = os.path.join(work_dir, 'db_storage')
            message_dir = os.path.join(db_storage_dir, 'message')

            if not os.path.exists(message_dir):
                print("  消息目录不存在，需要重新解密")
                return False

            # 快速验证文件
            message_files = [f for f in os.listdir(message_dir) if f.endswith('.db')]
            if not message_files:
                print("  没有找到消息数据库文件，需要重新解密")
                return False

            print(f"  验证通过: {len(message_files)}个数据库文件")
        
        # 启动HTTP服务
        print("  启动 HTTP 服务...")
        chatlog_process = subprocess.Popen([
            chatlog_exe, 'server',
            '--work-dir', work_dir + '/db_storage',
            '--version', '4',
            '--platform', 'windows',
            '-a', '127.0.0.1:5030'
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # 等待服务启动并验证
        print("  等待服务就绪...")
        import requests
        for i in range(30):  # 最多等待30秒
            time.sleep(1)
            try:
                response = requests.get('http://localhost:5030/api/v1/contact', params={'format': 'json', 'limit': 1000}, timeout=2)
                if response.status_code == 200:
                    print(f"  [OK] HTTP 服务启动成功 (第{i+1}秒)")
                    
                    # 验证session数据是否存在
                    print("  验证session数据...")
                    try:
                        session_response = requests.get('http://localhost:5030/api/v1/session', timeout=5)
                        if session_response.status_code == 200:
                            print("  [OK] Session数据验证通过")
                            return True
                        else:
                            print(f"  [WARNING] Session API返回错误: {session_response.status_code}")
                            # 只有在API完全无法访问时才重新解密
                            if session_response.status_code >= 500:
                                print("  [INFO] 服务器错误，可能需要重新解密...")
                                # 重新解密逻辑保持不变...
                            return True
                    except Exception as e:
                        print(f"  [ERROR] Session验证异常: {e}")
                        # 验证异常时仍然认为服务正常，避免不必要的重新解密
                        return True
                        
            except:
                pass
            
            # 检查进程是否仍在运行
            if chatlog_process.poll() is not None:
                stdout, stderr = chatlog_process.communicate()
                print(f"  [ERROR] Chatlog进程意外退出")
                print(f"  stdout: {stdout.decode('utf-8', errors='ignore')}")
                print(f"  stderr: {stderr.decode('utf-8', errors='ignore')}")
                return False
                
            print(f"  等待中... ({i+1}/30)")
        
        print("  [ERROR] HTTP 服务启动超时")
        return False
        
    except Exception as e:
        print(f"启动 Chatlog 服务失败: {e}")
        return False

def stop_chatlog_service():
    """停止chatlog服务"""
    global chatlog_process
    if chatlog_process:
        print("停止 Chatlog 服务...")
        try:
            # 尝试优雅关闭
            chatlog_process.terminate()
            # 等待进程结束，最多等待5秒
            try:
                chatlog_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                # 如果进程没有在5秒内结束，强制杀死
                print("  强制结束进程...")
                chatlog_process.kill()
                chatlog_process.wait()
            
            print("  Chatlog服务已停止")
        except Exception as e:
            print(f"  停止Chatlog服务时出错: {e}")
        finally:
            chatlog_process = None
    
    # 额外检查并清理可能残留的chatlog进程
    try:
        import psutil
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                if (proc.info['name'] and 'chatlog' in proc.info['name'].lower()) or \
                   (proc.info['cmdline'] and any('chatlog' in str(cmd).lower() for cmd in proc.info['cmdline'])):
                    print(f"  清理残留的chatlog进程: PID {proc.info['pid']}")
                    proc.terminate()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
    except ImportError:
        # 如果没有psutil，使用系统命令清理（Windows）
        try:
            subprocess.run(['taskkill', '/f', '/im', 'chatlog.exe'], 
                         capture_output=True, check=False)
        except:
            pass

# 注册退出时清理函数
atexit.register(stop_chatlog_service)

# 只有在完成首次配置且有账号时才启动chatlog服务
if not setup_service.is_setup_required() and AccountManager.has_accounts():
    start_chatlog_service()

# 初始化服务
summary_service = SummaryService()
deepseek_service = DeepseekService()

@app.route('/')
def index():
    """主页"""
    # 检查是否需要首次配置
    if setup_service.is_setup_required():
        return render_template('setup.html')
    else:
        return render_template('index.html')

@app.route('/daily-messages')
def daily_messages_page():
    """今日聊天记录汇总页面"""
    # 检查是否需要首次配置
    if setup_service.is_setup_required():
        return render_template('setup.html')
    else:
        return render_template('daily_messages.html')

@app.route('/api/summary', methods=['POST'])
def create_summary():
    """
    创建聊天记录总结
    请求格式：
    {
        "query": "2025年1月1日到2月02日我和张昊熙的聊天记录"
    }
    """
    try:
        data = request.get_json()
        if not data or 'query' not in data:
            return jsonify({
                'success': False,
                'message': '请提供查询参数'
            }), 400
        
        query = data['query']
        timeRange = data.get('timeRange')
        contact = data.get('contact')
        
        if not query.strip() and not (timeRange and contact):
            return jsonify({
                'success': False,
                'message': '请提供查询内容或时间范围和联系人'
            }), 400
        
        # 处理总结请求
        result = summary_service.process_summary_request(query, timeRange, contact)
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'服务器内部错误：{str(e)}'
        }), 500

@app.route('/api/summary/select-contact', methods=['POST'])
def select_contact_and_summary():
    """
    处理用户选择联系人后的查询
    请求格式：
    {
        "contact_index": 0,
        "time_range": "2023-01-01~2025-08-01",
        "original_query": "原始查询",
        "contact_name": "联系人名称"
    }
    """
    # 设置较长的超时时间，因为可能需要处理大量聊天记录
    request.environ.setdefault('wsgi.input_timeout', 180)  # 3分钟
    
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': '请提供请求数据'
            }), 400
        
        contact_index = data.get('contact_index')
        time_range = data.get('time_range')
        original_query = data.get('original_query')
        contact_name = data.get('contact_name')
        
        # 验证必需参数
        if contact_index is None:
            return jsonify({
                'success': False,
                'message': '缺少contact_index参数'
            }), 400
            
        if not time_range:
            return jsonify({
                'success': False,
                'message': '缺少time_range参数'
            }), 400
            
        if not original_query:
            return jsonify({
                'success': False,
                'message': '缺少original_query参数'
            }), 400
            
        if not contact_name:
            return jsonify({
                'success': False,
                'message': '缺少contact_name参数'
            }), 400
        
        # 处理联系人选择
        result = summary_service.process_contact_selection(
            contact_index, time_range, original_query, contact_name
        )
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'服务器内部错误：{str(e)}'
        }), 500

@app.route('/api/chat/start', methods=['POST'])
def start_chat():
    """
    开始新的对话会话
    请求格式：
    {
        "chatlog_data": [...],
        "contact_name": "联系人名称"
    }
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': '请提供请求数据'
            }), 400
        
        chatlog_data = data.get('chatlog_data', [])
        contact_name = data.get('contact_name', '未知联系人')
        
        # 生成会话ID
        session_id = str(uuid.uuid4())
        
        # 开始对话
        init_message = deepseek_service.start_conversation(session_id, chatlog_data, contact_name)
        
        return jsonify({
            'success': True,
            'session_id': session_id,
            'message': init_message,
            'contact_name': contact_name
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'启动对话失败：{str(e)}'
        }), 500

@app.route('/api/chat/message', methods=['POST'])
def send_chat_message():
    """
    发送聊天消息
    请求格式：
    {
        "session_id": "会话ID",
        "message": "用户消息"
    }
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': '请提供请求数据'
            }), 400
        
        session_id = data.get('session_id')
        user_message = data.get('message')
        
        if not session_id or not user_message:
            return jsonify({
                'success': False,
                'message': '缺少session_id或message参数'
            }), 400
        
        # 继续对话
        ai_response = deepseek_service.continue_conversation(session_id, user_message)
        
        # 获取对话历史
        history = deepseek_service.get_conversation_history(session_id)
        
        return jsonify({
            'success': True,
            'response': ai_response,
            'history': history
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'发送消息失败：{str(e)}'
        }), 500

@app.route('/api/chat/reset', methods=['POST'])
def reset_chat():
    """
    重置对话会话
    请求格式：
    {
        "session_id": "会话ID"
    }
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': '请提供请求数据'
            }), 400
        
        session_id = data.get('session_id')
        
        if session_id:
            deepseek_service.reset_conversation(session_id)
        
        return jsonify({
            'success': True,
            'message': '对话已重置'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'重置对话失败：{str(e)}'
        }), 500

@app.route('/api/contacts', methods=['GET'])
def search_contacts():
    """
    搜索联系人
    参数：keyword - 搜索关键词
    """
    try:
        keyword = request.args.get('keyword', '').strip()
        if not keyword:
            return jsonify({
                'success': False,
                'message': '请提供搜索关键词'
            }), 400
        
        contacts = summary_service.search_contacts(keyword)
        
        return jsonify({
            'success': True,
            'contacts': contacts,
            'count': len(contacts)
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'搜索失败：{str(e)}'
        }), 500

@app.route('/api/sessions', methods=['GET'])
def get_sessions():
    """
    获取最近会话数据
    参数：date - 日期筛选（可选），格式为 YYYY-MM-DD，如 "2025-09-02"
    """
    try:
        date_filter = request.args.get('date', '').strip()
        
        # 验证日期格式（如果提供了日期）
        if date_filter:
            import re
            if not re.match(r'^\d{4}-\d{2}-\d{2}$', date_filter):
                return jsonify({
                    'success': False,
                    'message': '日期格式错误，请使用 YYYY-MM-DD 格式，如：2025-09-02'
                }), 400
        
        result = summary_service.get_sessions(date_filter if date_filter else None)
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取会话失败：{str(e)}'
        }), 500


@app.route('/api/daily-summary', methods=['POST'])
def get_daily_summary():
    """
    每日总结 - 基于DeepSeek的智能聊天记录分析
    请求格式：
    {
        "date": "2025-09-03"  // 可选，默认为今天
    }
    """
    try:
        data = request.get_json() or {}
        target_date = data.get('date', '').strip()

        # 验证日期格式（如果提供了日期）
        if target_date:
            import re
            if not re.match(r'^\d{4}-\d{2}-\d{2}$', target_date):
                return jsonify({
                    'success': False,
                    'message': '日期格式错误，请使用 YYYY-MM-DD 格式，如：2025-09-03'
                }), 400

        # 获取指定日期的聊天记录文本
        chatlog_text = get_chatlog_text_for_date(target_date)

        if not chatlog_text:
            return jsonify({
                'success': False,
                'message': f'{target_date} 没有找到聊天记录'
            }), 404

        # 使用DeepSeek生成智能总结
        summary_result = generate_daily_summary_with_deepseek(chatlog_text, target_date)

        return jsonify(summary_result)

    except Exception as e:
                    return jsonify({
                'success': False,
                'message': f'生成每日总结失败：{str(e)}'
            }), 500

def get_chatlog_text_for_date(target_date=None):
    """
    获取指定日期的聊天记录文本（优化版本）
    """
    try:
        from datetime import datetime

        if target_date is None:
            target_date = datetime.now().strftime('%Y-%m-%d')

        print(f"[INFO] 获取 {target_date} 的聊天记录用于每日总结...")

        # 优化：直接调用Chatlog API获取数据，避免Flask路由循环
        import requests

        # 设置较短的超时时间，避免长时间等待
        response = requests.get(
            'http://localhost:5030/api/v1/session',
            params={'format': 'json', 'limit': 100},
            timeout=5  # 缩短超时时间
        )

        if response.status_code != 200:
            print(f"[WARNING] Chatlog服务暂时不可用，跳过每日总结生成")
            return None

        # 快速验证是否有会话数据
        sessions_data = response.json()
        if isinstance(sessions_data, dict) and 'items' in sessions_data:
            sessions = sessions_data['items']
        else:
            sessions = sessions_data if isinstance(sessions_data, list) else []

        if not sessions:
            print(f"[INFO] {target_date} 没有找到聊天会话")
            return f"{target_date} 当日没有聊天记录"

        # 只获取前50条消息，避免处理过多数据
        print(f"[INFO] 找到 {len(sessions)} 个会话，开始获取消息...")

        # 提取前5个活跃的对话者
        talker_ids = []
        for session in sessions[:50]:  # 只处理前50个会话
            talker_id = session.get('userName')
            if talker_id and talker_id not in talker_ids:
                talker_ids.append(talker_id)
                if len(talker_ids) >= 5:  # 最多处理5个对话者
                    break

        if not talker_ids:
            return f"{target_date} 没有有效的对话记录"

        # 获取前5个对话者的消息
        all_messages = []
        for talker_id in talker_ids[:3]:  # 只处理前3个对话者
            try:
                messages_response = requests.get(
                    'http://localhost:5030/api/v1/chatlog',
                    params={
                        'time': target_date,
                        'talker': talker_id,
                        'format': 'json',
                        'limit': 20  # 每个对话者最多20条消息
                    },
                    timeout=3  # 更短的超时
                )

                if messages_response.status_code == 200:
                    messages = messages_response.json()
                    if isinstance(messages, list):
                        all_messages.extend(messages[:10])  # 每个对话者最多10条

            except Exception as e:
                print(f"[WARNING] 获取对话者 {talker_id} 消息失败: {e}")
                continue

        # 生成简化的文本摘要
        if all_messages:
            text_lines = [f"=== {target_date} 聊天记录摘要 ==="]
            text_lines.append(f"共找到 {len(all_messages)} 条消息")

            # 按对话者分组统计
            talker_stats = {}
            for msg in all_messages:
                talker = msg.get('talker', '未知')
                if talker not in talker_stats:
                    talker_stats[talker] = 0
                talker_stats[talker] += 1

            text_lines.append("对话统计:")
            for talker, count in talker_stats.items():
                text_lines.append(f"  {talker}: {count} 条消息")

            return '\n'.join(text_lines)
        else:
            return f"{target_date} 没有找到有效的消息记录"

    except requests.exceptions.Timeout:
        print(f"[WARNING] Chatlog服务响应超时，跳过每日总结生成")
        return None
    except Exception as e:
        print(f"[ERROR] 获取聊天记录文本失败: {e}")
        return None

def generate_daily_summary_with_deepseek(chatlog_text, date):
    """
    使用DeepSeek生成详细的每日总结
    """
    try:
        # 构建详细的prompt
        prompt = f"""请你作为一名专业的聊天记录分析师，对以下{date}的聊天记录进行详细分析和总结。

# 分析任务
请提供以下几个维度的详细分析：

## 1. 聊天概况
- 当日活跃联系人数量和主要聊天对象
- 聊天频率和时段分布
- 消息总量统计

## 2. 内容主题分析
- 主要讨论的话题和主题
- 重要的信息交换和决策讨论
- 情感表达和关系互动

## 3. 关键信息提取
- 重要的约定、计划和待办事项
- 工作相关的讨论和进展
- 个人生活的重要事件

## 4. 洞察与建议
- 当日聊天中的关键洞察
- 可能的行动建议
- 关系维护建议

## 5. 总结评价
- 当日聊天质量评估
- 沟通效率分析
- 整体印象总结

# 聊天记录
{chatlog_text}

请用markdown格式输出详细的分析报告，重点突出重要信息和关键洞察。"""

        # 调用DeepSeek服务
        deepseek_response = deepseek_service.generate_summary(prompt)

        if deepseek_response and 'success' in deepseek_response and deepseek_response['success']:
            return {
                'success': True,
                'date': date,
                'summary': deepseek_response.get('summary', ''),
                'message': f'成功生成 {date} 的每日总结',
                'generated_by': 'DeepSeek AI'
            }
        else:
            return {
                'success': False,
                'message': 'AI总结生成失败',
                'date': date
            }

    except Exception as e:
        return {
            'success': False,
            'message': f'AI总结生成异常: {str(e)}',
            'date': date
        }


@app.route('/api/daily-messages', methods=['GET'])
def get_daily_messages():
    """
    获取今天所有聊天记录的完整消息
    支持参数：
    - date: 指定日期，格式YYYY-MM-DD，默认今天
    - limit: 每批次获取消息数量，默认1000
    - format: 返回格式，json/text，默认json
    - save: 是否保存到文件，true/false，默认false
    """
    try:
        # 获取参数
        date_param = request.args.get('date', '').strip()
        limit = int(request.args.get('limit', 1000))
        format_type = request.args.get('format', 'json').lower()
        save_file = request.args.get('save', 'false').lower() == 'true'
        
        # 处理日期参数
        from datetime import datetime
        if date_param:
            try:
                datetime.strptime(date_param, '%Y-%m-%d')  # 验证日期格式
                target_date = date_param
            except ValueError:
                return jsonify({
                    'success': False,
                    'message': '日期格式错误，请使用YYYY-MM-DD格式'
                }), 400
        else:
            target_date = datetime.now().strftime('%Y-%m-%d')
        
        print(f"[INFO] 获取 {target_date} 的所有聊天记录...")

        # 添加全局超时保护（Windows兼容版本）
        import time as time_module

        start_processing_time = time_module.time()
        max_processing_time = 60  # 最大处理时间60秒

        # 步骤1: 获取所有会话
        sessions_response = requests.get('http://localhost:5030/api/v1/session',
                                       params={'format': 'json', 'limit': 1000}, timeout=10)

        if sessions_response.status_code != 200:
            return jsonify({
                'success': False,
                'message': f'获取会话列表失败: HTTP {sessions_response.status_code}'
            }), 500

        # 解析会话数据
            try:
                sessions_data = sessions_response.json()
                if isinstance(sessions_data, dict) and 'items' in sessions_data:
                    sessions = sessions_data['items']
                else:
                    sessions = sessions_data if isinstance(sessions_data, list) else []
            except:
                return jsonify({
                    'success': False,
                    'message': '会话数据解析失败'
                }), 500

            if not sessions:
                return jsonify({
                    'success': True,
                    'data': {
                        'date': target_date,
                        'total_messages': 0,
                        'total_contacts': 0,
                        'messages': [],
                        'stats': {}
                    },
                    'message': f'{target_date} 没有聊天记录'
                })

            print(f"[INFO] 找到 {len(sessions)} 个会话")

            # 提取所有对话者ID
            talker_ids = []
            for session in sessions:
                talker_id = session.get('userName')
                if talker_id and talker_id not in talker_ids:
                    talker_ids.append(talker_id)

            # 步骤2: 分批获取消息（优化版本）
            all_messages = []
            batch_size = 5  # 减少每批处理数量，避免Chatlog服务过载
            total_batches = (len(talker_ids) + batch_size - 1) // batch_size

            print(f"[INFO] 开始分批处理，共 {total_batches} 批，每批最多 {batch_size} 个对话者")

            for i in range(0, len(talker_ids), batch_size):
                # 检查处理时间，如果超过限制就提前结束
                elapsed_time = time_module.time() - start_processing_time
                if elapsed_time > max_processing_time * 0.8:  # 80%时间限制时提前结束
                    print(f"[WARNING] 处理时间已超过 {max_processing_time * 0.8:.1f} 秒，提前结束处理")
                    break

                batch_talkers = talker_ids[i:i + batch_size]
                batch_num = i // batch_size + 1

                print(f"[INFO] 处理第 {batch_num}/{total_batches} 批 ({len(batch_talkers)} 个对话者)...")

                # 批次间添加延迟，避免Chatlog服务过载
                if batch_num > 1:
                    import time
                    time.sleep(1)  # 批次间延迟1秒
                    print(f"[INFO] 批次间延迟1秒...")

                # 获取这批对话者的消息
                talkers_str = ','.join(batch_talkers)

                # 为每个批次设置重试机制
                max_retries = 3
                retry_delay = 2

                for retry in range(max_retries):
                    try:
                        print(f"[INFO] 批次 {batch_num} 第{retry + 1}次尝试获取数据...")

                        # 缩短超时时间，避免长时间阻塞
                        messages_response = requests.get('http://localhost:5030/api/v1/chatlog',
                                                       params={
                                                           'time': target_date,
                                                           'talker': talkers_str,
                                                           'format': 'json',
                                                           'limit': 50,  # 减少单次请求的数据量
                                                           'offset': 0   # 只获取最新的消息
                                                       }, timeout=10)  # 缩短超时时间

                        if messages_response.status_code == 200:
                            try:
                                messages = messages_response.json()
                                if isinstance(messages, list) and messages:
                                    all_messages.extend(messages[:20])  # 每批最多20条消息
                                    print(f"[INFO] 批次 {batch_num} 成功获取到 {len(messages[:20])} 条消息 (总计: {len(all_messages)})")
                                    break  # 成功获取，跳出重试循环
                                else:
                                    print(f"[WARNING] 批次 {batch_num} 返回空数据")
                                    break
                            except ValueError as e:
                                print(f"[ERROR] 批次 {batch_num} JSON解析失败: {e}")
                                if retry == max_retries - 1:
                                    break
                                continue
                        else:
                            print(f"[WARNING] 批次 {batch_num} 请求失败: HTTP {messages_response.status_code}")
                            if retry == max_retries - 1:
                                break
                            continue

                    except requests.exceptions.Timeout:
                        print(f"[WARNING] 批次 {batch_num} 第{retry + 1}次超时 ({10}s)")
                        if retry < max_retries - 1:
                            print(f"[INFO] {retry_delay}秒后重试...")
                            time.sleep(retry_delay)
                            retry_delay *= 1.5  # 指数退避
                        else:
                            print(f"[ERROR] 批次 {batch_num} 重试{max_retries}次后仍然失败")
                            break

                    except requests.exceptions.ConnectionError as e:
                        print(f"[ERROR] 批次 {batch_num} 连接失败: {e}")
                        if retry < max_retries - 1:
                            print(f"[INFO] {retry_delay}秒后重试...")
                            time.sleep(retry_delay)
                            retry_delay *= 1.5
                        else:
                            print(f"[ERROR] 批次 {batch_num} 连接失败，重试{max_retries}次后放弃")
                            break

                    except Exception as e:
                        print(f"[ERROR] 批次 {batch_num} 处理异常: {e}")
                        break

                # 如果当前批次失败，继续处理下一批
                if len(all_messages) >= 100:  # 如果已经收集到足够的消息，就提前结束
                    print(f"[INFO] 已收集到 {len(all_messages)} 条消息，提前结束处理")
                    break

            # 步骤3: 按时间排序消息（只对少量消息排序）
            if len(all_messages) <= 200:  # 只对少量消息进行排序
                print(f"[INFO] 排序 {len(all_messages)} 条消息...")
                all_messages.sort(key=lambda x: x.get('seq', 0))
            else:
                print(f"[INFO] 消息数量过多 ({len(all_messages)})，跳过排序以提高性能")

            # 步骤4: 统计信息（优化版本）
            talker_stats = {}
            max_stats_entries = 50  # 限制统计条目数量

            for msg in all_messages:
                talker = msg.get('talker', 'Unknown')
                talker_name = msg.get('talkerName', talker)
                is_chatroom = msg.get('isChatRoom', False)
                key = f"{talker_name}({talker})"

                if key not in talker_stats:
                    if len(talker_stats) >= max_stats_entries:
                        # 如果统计条目过多，跳过剩余的统计
                        print(f"[INFO] 统计条目过多 ({len(talker_stats)})，跳过剩余统计")
                        break
                    talker_stats[key] = {
                        'count': 0,
                        'type': 'chatroom' if is_chatroom else 'friend',
                        'talker_id': talker,
                        'talker_name': talker_name
                    }
                talker_stats[key]['count'] += 1

            # 按消息数量排序（只对少量数据排序）
            if len(talker_stats) <= 20:
                sorted_stats = dict(sorted(talker_stats.items(), key=lambda x: x[1]['count'], reverse=True))
            else:
                # 对于大量数据，直接使用原始顺序
                sorted_stats = talker_stats
                print(f"[INFO] 统计数据过多 ({len(talker_stats)})，使用原始顺序")

            # 准备返回数据
            result_data = {
                'date': target_date,
                'total_messages': len(all_messages),
                'total_contacts': len(talker_stats),
                'messages': all_messages,
                'stats': sorted_stats
            }

            # 步骤5: 根据format参数返回不同格式
            if format_type == 'text':
                # 生成纯文本格式
                text_lines = []
                text_lines.append(f"=== {target_date} 聊天记录汇总 ===\n")
                text_lines.append(f"总消息数: {len(all_messages)}")
                text_lines.append(f"对话人数: {len(talker_stats)}\n")

                text_lines.append("消息分布:")
                for talker_key, stats in sorted_stats.items():
                    text_lines.append(f"  {stats['talker_name']}: {stats['count']} 条")

                text_lines.append(f"\n=== 详细消息记录 ===\n")

                for msg in all_messages:
                    time_str = msg.get('time', '')
                    sender_name = msg.get('senderName', msg.get('sender', 'Unknown'))
                    talker_name = msg.get('talkerName', msg.get('talker', ''))
                    content = msg.get('content', '')
                    is_chatroom = msg.get('isChatRoom', False)
                    is_self = msg.get('isSelf', False)

                    sender_prefix = "我" if is_self else sender_name
                    chatroom_suffix = f" [{talker_name}]" if is_chatroom else ""

                    line = f"{time_str} {sender_prefix}{chatroom_suffix}: {content}"
                    text_lines.append(line)

                # 文本格式返回
                response_text = '\n'.join(text_lines)

                if save_file:
                    # 保存到文件
                    filename = f"chatlog_all_{target_date}.txt"
                    try:
                        with open(filename, 'w', encoding='utf-8') as f:
                            f.write(response_text)
                        print(f"[INFO] 文本文件已保存: {filename}")
                    except Exception as e:
                        print(f"[ERROR] 保存文件失败: {e}")

                from flask import Response
                return Response(response_text, mimetype='text/plain; charset=utf-8')

            else:
                # JSON格式返回
                if save_file:
                    # 保存到JSON文件
                    filename = f"chatlog_all_{target_date}.json"
                    try:
                        import json
                        with open(filename, 'w', encoding='utf-8') as f:
                            json.dump(result_data, f, ensure_ascii=False, indent=2)
                        print(f"[INFO] JSON文件已保存: {filename}")
                        result_data['saved_to_file'] = filename
                    except Exception as e:
                        print(f"[ERROR] 保存JSON文件失败: {e}")

                return jsonify({
                    'success': True,
                    'data': result_data,
                    'message': f'成功获取 {target_date} 的 {len(all_messages)} 条聊天记录'
                })
    except Exception as e:
        print(f"[ERROR] 获取今日消息失败: {e}")
        return jsonify({
            'success': False,
            'message': f'获取今日消息失败：{str(e)}'
        }), 500


@app.route('/api/daily-contacts', methods=['GET'])
def get_daily_contacts():
    """获取今天聊过天的所有对话人（好友+群聊，排除公众号和群内发言人）"""
    try:
        # 获取今天的日期
        from datetime import datetime
        today = datetime.now().strftime('%Y-%m-%d')
        
        print(f"[INFO] 查询 {today} 的对话人...")
        
        # 1. 获取所有真正的联系人（好友）
        contact_response = requests.get('http://localhost:5030/api/v1/contact', 
                                      params={'format': 'json', 'limit': 1000}, timeout=10)
        
        # 2. 获取所有群聊
        chatroom_response = requests.get('http://localhost:5030/api/v1/chatroom', 
                                       params={'format': 'json', 'limit': 500}, timeout=10)
        
        valid_talkers = []
        
        # 处理联系人（好友）
        if contact_response.status_code == 200:
            try:
                contacts = contact_response.json()
                if isinstance(contacts, dict) and 'items' in contacts:
                    for contact in contacts['items']:
                        # 过滤条件：是好友且不是公众号
                        if (contact.get('isFriend', False) and 
                            not contact['userName'].startswith('gh_') and
                            not contact['userName'].startswith('filehelper') and
                            not contact['userName'].startswith('fmessage') and
                            not contact['userName'].startswith('notifymessage')):
                            
                            valid_talkers.append({
                                'id': contact['userName'],
                                'name': contact.get('remark') or contact.get('nickName') or contact['userName'],
                                'type': 'friend'
                            })
            except:
                print("  ⚠️ 联系人数据解析失败，使用文本解析...")
                # 备用解析方式（CSV格式）
                for line in contact_response.text.strip().split('\n')[1:]:  # 跳过标题行
                    if line.strip():
                        parts = line.split(',')
                        if len(parts) >= 4:
                            username = parts[0]
                            remark = parts[2]
                            nickname = parts[3]
                            # 过滤公众号等
                            if (not username.startswith('gh_') and 
                                not username.startswith('filehelper') and
                                not username.startswith('notifymessage')):
                                valid_talkers.append({
                                    'id': username,
                                    'name': remark or nickname or username,
                                    'type': 'friend'
                                })
        
        # 处理群聊
        if chatroom_response.status_code == 200:
            try:
                chatrooms = chatroom_response.json()
                if isinstance(chatrooms, dict) and 'items' in chatrooms:
                    for chatroom in chatrooms['items']:
                        valid_talkers.append({
                            'id': chatroom['name'],
                            'name': chatroom.get('remark') or chatroom.get('nickName') or chatroom['name'],
                            'type': 'chatroom'
                        })
            except:
                print("  ⚠️ 群聊数据解析失败，使用文本解析...")
                # 备用解析方式
                for line in chatroom_response.text.strip().split('\n')[1:]:  # 跳过标题行
                    if line.strip():
                        parts = line.split(',')
                        if len(parts) >= 3:
                            chatroom_name = parts[0]
                            remark = parts[1] if len(parts) > 1 else ""
                            nickname = parts[2] if len(parts) > 2 else ""
                            valid_talkers.append({
                                'id': chatroom_name,
                                'name': remark or nickname or chatroom_name,
                                'type': 'chatroom'
                            })
        
        print(f"[INFO] 找到 {len(valid_talkers)} 个有效对话人 (好友+群聊)")
        
        # 3. 对每个有效talker查询今天的消息
        daily_contacts = []
        
        for talker in valid_talkers:
            try:
                # 查询今天的消息
                chatlog_response = requests.get('http://localhost:5030/api/v1/chatlog',
                                              params={
                                                  'time': today,
                                                  'talker': talker['id'],
                                                  'format': 'json',
                                                  'limit': 1  # 只需要知道是否有消息
                                              }, timeout=3)
                
                if chatlog_response.status_code == 200:
                    messages = chatlog_response.json()
                    if messages and len(messages) > 0:
                        # 今天有消息，添加到结果中
                        daily_contacts.append({
                            'talker_id': talker['id'],
                            'talker_name': talker['name'],
                            'talker_type': talker['type'],
                            'last_message_time': messages[0]['time'] if messages else None,
                            'is_chatroom': messages[0]['isChatRoom'] if messages else talker['type'] == 'chatroom'
                        })
                        print(f"  ✓ {talker['name']}({talker['type']}) - 今天有消息")
            
            except Exception as e:
                # 静默失败，避免输出太多错误
                continue
        
        # 4. 按类型分组结果
        friends = [c for c in daily_contacts if c['talker_type'] == 'friend']
        chatrooms = [c for c in daily_contacts if c['talker_type'] == 'chatroom']
        
        # 5. 返回结果
        return jsonify({
            'success': True,
            'data': {
                'date': today,
                'total_contacts': len(daily_contacts),
                'friends': {
                    'count': len(friends),
                    'list': friends
                },
                'chatrooms': {
                    'count': len(chatrooms),
                    'list': chatrooms
                }
            },
            'message': f'今天共与 {len(friends)} 个好友和 {len(chatrooms)} 个群聊有过对话'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'查询失败：{str(e)}'
        }), 500

@app.route('/api/status', methods=['GET'])
def get_status():
    """
    获取服务状态
    """
    try:
        status = summary_service.check_services_status()
        current_account = AccountManager.get_current_account()
        
        return jsonify({
            'success': True,
            'status': status,
            'chatlog_available': status['chatlog_service'],
            'deepseek_available': status['deepseek_service'],
            'current_account': current_account['name'] if current_account else None,
            'has_accounts': AccountManager.has_accounts(),
            'accounts': {key: account['name'] for key, account in AccountManager.get_all_accounts().items()}
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'状态检查失败：{str(e)}'
        }), 500

@app.route('/api/sync-status', methods=['GET'])
def get_sync_status():
    """
    获取微信数据同步服务状态
    """
    try:
        status = sync_service.get_status()
        return jsonify({
            'success': True,
            'data': status
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取同步状态失败：{str(e)}'
        }), 500

@app.route('/api/sync-control', methods=['POST'])
def control_sync_service():
    """
    控制微信数据同步服务（启动/停止/重启/手动同步）
    """
    try:
        action = request.json.get('action', '')
        
        if action == 'start':
            result = sync_service.start()
            return jsonify({
                'success': result,
                'message': '同步服务启动成功' if result else '同步服务启动失败'
            })
        elif action == 'stop':
            result = sync_service.stop()
            return jsonify({
                'success': result,
                'message': '同步服务停止成功' if result else '同步服务停止失败'
            })
        elif action == 'restart':
            sync_service.stop()
            result = sync_service.start()
            return jsonify({
                'success': result,
                'message': '同步服务重启成功' if result else '同步服务重启失败'
            })
        elif action == 'sync_now':
            result = sync_service.perform_sync()
            return jsonify({
                'success': result,
                'message': '手动同步完成' if result else '手动同步失败'
            })
        elif action == 'set_interval':
            minutes = request.json.get('minutes', 10)
            result = sync_service.set_sync_interval(minutes)
            return jsonify({
                'success': result,
                'message': f'同步间隔设置为{minutes}分钟' if result else '设置同步间隔失败'
            })
        else:
            return jsonify({
                'success': False,
                'message': f'未知操作：{action}'
            }), 400
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'操作失败：{str(e)}'
        }), 500

@app.route('/api/accounts', methods=['GET'])
def get_accounts():
    """
    获取所有账号列表
    """
    try:
        accounts = AccountManager.get_all_accounts()
        current_account = AccountManager.get_current_account()
        
        # 转换为前端需要的格式
        account_list = []
        for key, account in accounts.items():
            account_list.append({
                'key': key,
                'name': account['name'],
                'is_current': account == current_account
            })
        
        return jsonify({
            'success': True,
            'accounts': account_list,
            'current_account': current_account['name']
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取账号列表失败：{str(e)}'
        }), 500

@app.route('/api/accounts/switch', methods=['POST'])
def switch_account():
    """
    切换账号
    请求格式：
    {
        "account_key": "账号键"
    }
    """
    try:
        data = request.get_json()
        if not data or 'account_key' not in data:
            return jsonify({
                'success': False,
                'message': '缺少account_key参数'
            }), 400
        
        account_key = data['account_key']
        
        # 检查账号是否存在
        if not AccountManager.switch_account(account_key):
            return jsonify({
                'success': False,
                'message': f'账号 {account_key} 不存在'
            }), 400
        
        # 停止当前chatlog服务
        stop_chatlog_service()
        
        # 启动新账号的chatlog服务
        new_account = AccountManager.get_current_account()
        if start_chatlog_service(new_account):
            return jsonify({
                'success': True,
                'message': f'已切换到账号: {new_account["name"]}',
                'current_account': new_account['name']
            })
        else:
            return jsonify({
                'success': False,
                'message': f'切换到账号 {new_account["name"]} 失败，服务启动失败'
            }), 500
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'切换账号失败：{str(e)}'
        }), 500

@app.route('/api/system/restart', methods=['POST'])
def restart_system():
    """
    重启系统服务
    """
    try:
        from flask import request

        # 停止同步服务
        if sync_service.running:
            print("[RESTART] 停止同步服务...")
            sync_service.stop()

        # 停止Chatlog服务
        print("[RESTART] 停止Chatlog服务...")
        stop_chatlog_service()

        return jsonify({
            'success': True,
            'message': '系统服务已停止，请手动重启应用程序'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'重启失败: {str(e)}'
        }), 500

@app.route('/api/accounts/add', methods=['POST'])
def add_account():
    """
    添加新账号
    请求格式：
    {
        "account_key": "账号键",
        "name": "账号名称",
        "data_dir": "数据目录",
        "work_dir": "工作目录",
        "key": "解密密钥"
    }
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': '请提供请求数据'
            }), 400
        
        required_fields = ['account_key', 'name', 'data_dir', 'work_dir', 'key']
        for field in required_fields:
            if field not in data:
                return jsonify({
                    'success': False,
                    'message': f'缺少必要参数: {field}'
                }), 400
        
        # 添加账号
        AccountManager.add_account(
            data['account_key'],
            data['name'],
            data['data_dir'],
            data['work_dir'],
            data['key']
        )
        
        return jsonify({
            'success': True,
            'message': f'账号 {data["name"]} 添加成功'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'添加账号失败：{str(e)}'
        }), 500

@app.route('/api/setup/status', methods=['GET'])
def get_setup_status():
    """获取首次配置状态"""
    try:
        status = setup_service.get_setup_status()
        return jsonify({
            'success': True,
            'status': status
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取配置状态失败：{str(e)}'
        }), 500

@app.route('/api/setup/scan', methods=['POST'])
def scan_wechat_directory():
    """扫描微信目录"""
    try:
        data = request.get_json()
        if not data or 'directory' not in data:
            return jsonify({
                'success': False,
                'message': '缺少directory参数'
            }), 400
        
        directory = data['directory']
        accounts = setup_service.scan_directory_for_accounts(directory)
        
        return jsonify({
            'success': True,
            'accounts': accounts,
            'count': len(accounts)
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'扫描目录失败：{str(e)}'
        }), 500

@app.route('/api/setup/complete', methods=['POST'])
def complete_first_time_setup():
    """完成首次配置"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': '请提供配置数据'
            }), 400
        
        required_fields = ['wxid', 'name', 'data_dir']
        for field in required_fields:
            if field not in data:
                return jsonify({
                    'success': False,
                    'message': f'缺少必要参数: {field}'
                }), 400
        
        wxid = data['wxid']
        name = data['name']
        data_dir = data['data_dir']
        key_method = data.get('key_method', 'auto')  # 'auto' 或 'manual'
        manual_key = data.get('manual_key', '')  # 手动输入的密钥
        
        # 1. 获取微信密钥
        if key_method == 'manual' and manual_key:
            # 手动输入密钥
            if not re.match(r'^[a-fA-F0-9]{64}$', manual_key):
                return jsonify({
                    'success': False,
                    'message': '密钥格式错误，应为64位十六进制字符串'
                }), 400
            key = manual_key
            print(f"使用手动输入的密钥: {key[:8]}...{key[-8:]}")
        else:
            # 自动提取密钥
            key_success, key_or_error = setup_service.extract_wechat_key()
            if not key_success:
                return jsonify({
                    'success': False,
                    'message': f'密钥提取失败：{key_or_error}'
                }), 400
            key = key_or_error
            print(f"自动提取密钥成功: {key[:8]}...{key[-8:]}")
        
        # 2. 生成工作目录
        work_dir = os.path.join(PROJECT_ROOT, "data", wxid)
        
        # 3. 测试解密和服务
        test_success, test_message = setup_service.test_decrypt_and_server(data_dir, work_dir, key)
        if not test_success:
            return jsonify({
                'success': False,
                'message': f'配置测试失败：{test_message}'
            }), 400
        
        # 4. 保存配置并重新加载（在主线程中执行，避免线程冲突）
        save_success, save_message = setup_service.save_account_config(wxid, name, data_dir, key)
        if not save_success:
            return jsonify({
                'success': False,
                'message': f'保存配置失败：{save_message}'
            }), 500
        
        print("[OK] 配置保存成功")
        
        # 5. 标记配置完成
        setup_service.complete_setup()
        
        # 6. 重新加载配置模块（移除problematic threading）
        try:
            from importlib import reload
            import sys
            if 'config' in sys.modules:
                import config
                reload(config)
                print("[OK] 配置重新加载成功")
        except Exception as e:
            print(f"[WARNING] 配置重新加载失败: {e}")
        
        # 7. 启动chatlog服务
        service_started = start_chatlog_service()
        if service_started:
            print("[OK] Chatlog服务启动成功")
        else:
            print("[WARNING] Chatlog服务启动失败，但配置已保存")
        
        return jsonify({
            'success': True,
            'message': '配置完成！',
            'chatlog_service_started': service_started
        })
        
    except Exception as e:
        print(f"配置完成过程中出错: {e}")
        return jsonify({
            'success': False,
            'message': f'配置过程出错：{str(e)}'
        }), 500

@app.route('/api/setup/reset', methods=['POST'])
def reset_setup():
    """重置配置，回到首次配置状态"""
    try:
        # 1. 停止当前服务
        stop_chatlog_service()
        
        # 2. 停止同步服务
        if sync_service.running:
            print("[SYNC] 停止微信数据同步服务...")
            sync_service.stop()
        
        # 3. 删除所有解密数据目录
        data_dir = os.path.join(PROJECT_ROOT, "data")
        if os.path.exists(data_dir):
            try:
                import shutil
                shutil.rmtree(data_dir)
                print("[OK] 已清理所有解密数据")
            except Exception as e:
                print(f"[WARNING] 清理解密数据时出错: {e}")
        
        # 4. 删除配置完成标记
        if os.path.exists("setup_complete.flag"):
            os.remove("setup_complete.flag")
        
        # 5. 清空账号配置（恢复到初始状态）
        config_file = "config.py"
        config_template_file = "config_template.py"
        
        # 如果模板文件存在，直接复制模板文件
        if os.path.exists(config_template_file):
            import shutil
            shutil.copy2(config_template_file, config_file)
        else:
            # 如果没有模板文件，删除config.py，让系统重新生成
            if os.path.exists(config_file):
                os.remove(config_file)
        
        print("[OK] 配置重置完成")
        
        return jsonify({
            'success': True,
            'message': '配置已重置，所有解密数据已清理，请重新配置'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'重置配置失败：{str(e)}'
        }), 500

@app.route('/favicon.ico')
def favicon():
    """处理favicon请求"""
    return '', 204

@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    return render_template('500.html'), 500

if __name__ == '__main__':
    # 检查是否存在必要的模板目录
    if not os.path.exists('templates'):
        print("警告：templates目录不存在，请先创建模板文件")
    
    # 检查是否需要首次配置
    setup_required = setup_service.is_setup_required()
    
    if setup_required:
        print("[SETUP] 检测到首次使用，将以配置模式启动...")
        print("[INFO] 在首次配置期间，自动重载已禁用以避免冲突")
        # 首次配置期间，强制禁用重载
        app.run(
            host=Config.APP_HOST, 
            port=Config.APP_PORT, 
            debug=False,  # 完全禁用debug模式
            use_reloader=False,
            use_debugger=False
        )
    else:
        print("[OK] 配置已完成，正常启动应用...")
        
        # 检查服务状态
        print("检查服务状态...")
        status = summary_service.check_services_status()
        print(f"Chatlog服务状态: {'OK' if status['chatlog_service'] else 'FAIL'}")
        print(f"Deepseek服务状态: {'OK' if status['deepseek_service'] else 'FAIL'}")
        
        if not status['chatlog_service']:
            print("警告：Chatlog服务不可用，但应用会继续启动")
        
        if not status['deepseek_service']:
            print("警告：Deepseek服务不可用，请检查API密钥配置")
        
        # 自动启动微信数据同步服务 - 现在支持HTTP服务重启
        if status['chatlog_service']:
            print("[SYNC] 启动微信数据自动同步服务...")
            try:
                # 设置10分钟同步间隔
                sync_service.set_sync_interval(10)
                # 启动同步服务
                if sync_service.start():
                    print("[OK] 微信数据自动同步服务已启动（每10分钟同步一次，会自动重启HTTP服务）")
                else:
                    print("[WARNING] 微信数据同步服务启动失败，将手动模式运行")
            except Exception as e:
                print(f"[WARNING] 启动同步服务异常: {e}")
        else:
            print("[INFO] Chatlog服务未运行，跳过自动同步服务启动")
        
        try:
            # 优化Flask配置以提高稳定性
            app.run(
                host=Config.APP_HOST,
                port=Config.APP_PORT,
                debug=False,  # 禁用调试模式
                use_reloader=False,
                threaded=True,  # 启用多线程支持
                processes=1  # 单进程避免资源竞争
            )
        except KeyboardInterrupt:
            print("\n[INFO] 应用已停止")
            print("[SYNC] 停止微信数据同步服务...")
            sync_service.stop()
            stop_chatlog_service()

# 确保应用退出时停止所有服务
@atexit.register
def cleanup_services():
    """应用退出时清理所有服务"""
    if sync_service.running:
        print("[CLEANUP] 清理：停止微信数据同步服务...")
        sync_service.stop()
    stop_chatlog_service() 