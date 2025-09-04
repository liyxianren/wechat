#!/usr/bin/env python3
"""
简化的安全多线程聊天记录轮询系统
不依赖外部模块，更加稳定
"""
import requests
import json
import time
import threading
import queue
import os

class SafeConcurrentPolling:
    """安全的多线程轮询系统"""

    def __init__(self, target_date, max_workers=3, queue_size=50):
        self.target_date = target_date
        self.max_workers = min(max_workers, os.cpu_count() * 2 if os.cpu_count() else 4)
        self.queue_size = queue_size

        # 队列管理
        self.contact_queue = queue.Queue(maxsize=queue_size)
        self.result_queue = queue.Queue()

        # 统计信息
        self.stats = {
            'total_contacts': 0,
            'processed_contacts': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'total_messages': 0,
            'start_time': None,
            'end_time': None
        }

        # 控制参数
        self.request_delay = 0.3  # 请求间延迟
        self.max_retries = 2      # 最大重试次数

        # 锁
        self.stats_lock = threading.Lock()
        self.print_lock = threading.Lock()

        print("🚀 初始化安全多线程轮询系统")
        print(f"   • 目标日期: {target_date}")
        print(f"   • 最大线程数: {self.max_workers}")
        print(f"   • 队列大小: {queue_size}")
        print(f"   • CPU核心数: {os.cpu_count()}")
        print("-" * 60)

    def load_contacts(self, limit=100):
        """加载联系人列表"""
        try:
            with open('contacts_data_20250904_110420.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
                contacts = data.get('items', [])[:limit]

                self.stats['total_contacts'] = len(contacts)
                print(f"📞 已加载 {len(contacts)} 个联系人")

                # 将联系人放入队列
                for contact in contacts:
                    self.contact_queue.put(contact)

                return True
        except Exception as e:
            print(f"❌ 加载联系人失败: {e}")
            return False

    def safe_request(self, url, params, timeout=10, max_retries=2):
        """安全的API请求，带重试机制"""
        for attempt in range(max_retries + 1):
            try:
                response = requests.get(url, params=params, timeout=timeout)

                # 检查响应状态
                if response.status_code == 200:
                    return response
                elif response.status_code == 429:  # 限流
                    wait_time = 2 ** attempt  # 指数退避
                    print(f"⏳ 请求限流，等待 {wait_time} 秒后重试...")
                    time.sleep(wait_time)
                    continue
                else:
                    print(f"❌ API错误: {response.status_code}")
                    return None

            except requests.exceptions.Timeout:
                if attempt < max_retries:
                    print(f"⏰ 请求超时，重试中 ({attempt + 1}/{max_retries})...")
                    time.sleep(1)
                    continue
                else:
                    print("❌ 请求超时，已达到最大重试次数")
                    return None

            except Exception as e:
                if attempt < max_retries:
                    print(f"❌ 请求异常，重试中 ({attempt + 1}/{max_retries}): {e}")
                    time.sleep(1)
                    continue
                else:
                    print(f"❌ 请求失败: {e}")
                    return None

        return None

    def process_contact(self, contact):
        """处理单个联系人的聊天记录"""
        user_name = contact.get('userName', '')
        nick_name = contact.get('nickName', '')

        # 构建请求
        params = {
            'time': self.target_date,
            'talker': user_name,
            'format': 'text'
        }

        # 发送请求
        response = self.safe_request(
            'http://localhost:5030/api/v1/chatlog',
            params,
            timeout=10,
            max_retries=self.max_retries
        )

        result = {
            'contact': nick_name,
            'userName': user_name,
            'success': False,
            'messages': '',
            'error': None
        }

        if response and response.status_code == 200:
            text_content = response.text.strip()
            if text_content:
                # 计算消息数量
                lines = text_content.split('\n')
                message_count = len([line for line in lines if line.strip()]) // 2

                result['success'] = True
                result['messages'] = text_content
                result['message_count'] = message_count

                with self.stats_lock:
                    self.stats['successful_requests'] += 1
                    self.stats['total_messages'] += message_count

                with self.print_lock:
                    print(f"✅ {nick_name}: {message_count} 条消息")
            else:
                with self.print_lock:
                    print(f"📭 {nick_name}: 无消息")
        else:
            result['error'] = "请求失败"
            with self.stats_lock:
                self.stats['failed_requests'] += 1
            with self.print_lock:
                print(f"❌ {nick_name}: 请求失败")

        return result

    def worker_thread(self, thread_id):
        """工作线程"""
        thread_name = f"Thread-{thread_id}"
        print(f"🧵 {thread_name} 已启动")

        processed_count = 0
        while True:
            try:
                # 获取任务
                contact = self.contact_queue.get(timeout=2)

                # 处理联系人
                result = self.process_contact(contact)
                self.result_queue.put(result)

                # 更新进度
                with self.stats_lock:
                    self.stats['processed_contacts'] += 1
                    processed_count += 1

                # 完成任务
                self.contact_queue.task_done()

                # 请求间延迟
                time.sleep(self.request_delay)

            except queue.Empty:
                # 队列为空，线程退出
                print(f"🧵 {thread_name} 已完成，处理了 {processed_count} 个联系人")
                break
            except Exception as e:
                print(f"❌ {thread_name} 异常: {e}")
                break

    def run_concurrent_polling(self):
        """运行并发轮询"""
        print("🔄 开始并发轮询...")
        self.stats['start_time'] = time.time()

        # 启动工作线程
        threads = []
        for i in range(self.max_workers):
            t = threading.Thread(target=self.worker_thread, args=(i+1,))
            t.daemon = True
            t.start()
            threads.append(t)

        print(f"📊 已启动 {self.max_workers} 个工作线程")
        print("🔄 等待任务完成... (可按 Ctrl+C 中断)")

        # 等待队列处理完成
        try:
            self.contact_queue.join()
            print("✅ 所有任务已完成")
        except KeyboardInterrupt:
            print("\n⏹️ 收到中断信号，正在停止...")
            return False

        # 等待所有线程结束
        for t in threads:
            t.join(timeout=5)

        self.stats['end_time'] = time.time()

        # 收集结果
        results = []
        while not self.result_queue.empty():
            results.append(self.result_queue.get())

        return results

    def save_results(self, results):
        """保存轮询结果"""
        filename = f"concurrent_polling_{self.target_date.replace('-', '')}.txt"

        successful_results = [r for r in results if r['success']]

        try:
            with open(filename, 'w', encoding='utf-8') as f:
                # 写入统计信息
                duration = self.stats['end_time'] - self.stats['start_time']
                f.write("=== 并发轮询结果统计 ===\n")
                f.write(f"轮询日期: {self.target_date}\n")
                f.write(f"总联系人: {self.stats['total_contacts']} 个\n")
                f.write(f"成功联系人: {len(successful_results)} 个\n")
                f.write(f"失败联系人: {self.stats['failed_requests']} 个\n")
                f.write(f"总消息数: {self.stats['total_messages']} 条\n")
                f.write(".2f")
                f.write(f"线程数量: {self.max_workers}\n")
                f.write("=" * 60 + "\n\n")

                # 写入详细结果
                for i, result in enumerate(successful_results, 1):
                    f.write(f"[{i}] 联系人: {result['contact']} ({result['userName']})\n")
                    f.write("-" * 50 + "\n")
                    f.write(result['messages'])
                    f.write("\n\n" + "=" * 60 + "\n\n")

                f.write("轮询完成\n")

            print(f"💾 结果已保存到: {filename}")
            return filename

        except Exception as e:
            print(f"❌ 保存文件失败: {e}")
            return None

    def print_final_stats(self):
        """打印最终统计信息"""
        duration = self.stats['end_time'] - self.stats['start_time']
        success_rate = (self.stats['successful_requests'] / self.stats['total_contacts']) * 100 if self.stats['total_contacts'] > 0 else 0

        print("\n" + "=" * 60)
        print("📊 并发轮询完成统计")
        print("=" * 60)
        print(f"总联系人: {self.stats['total_contacts']} 个")
        print(f"成功处理: {self.stats['successful_requests']} 个")
        print(f"失败处理: {self.stats['failed_requests']} 个")
        print(".1f")
        print(f"总消息数: {self.stats['total_messages']} 条")
        print(".2f")
        print(f"平均每秒处理: {self.stats['total_contacts'] / duration:.1f} 个联系人")
        print(f"线程数量: {self.max_workers}")
        print("=" * 60)

def main():
    """主函数"""
    print("=== 简化的安全多线程聊天记录轮询系统 ===")

    # 设置参数
    target_date = "2025-09-02"
    max_workers = 2  # 保守的线程数量，避免系统过载
    contact_limit = 20  # 先测试20个联系人

    print("⚙️ 配置参数:")
    print(f"   • 目标日期: {target_date}")
    print(f"   • 最大线程数: {max_workers}")
    print(f"   • 测试联系人: {contact_limit} 个")
    print(f"   • 请求延迟: 0.3秒")
    print("-" * 60)

    # 创建轮询系统
    poller = SafeConcurrentPolling(target_date, max_workers=max_workers)

    # 加载联系人
    if not poller.load_contacts(limit=contact_limit):
        return

    # 运行并发轮询
    results = poller.run_concurrent_polling()

    if results:
        # 保存结果
        filename = poller.save_results(results)

        # 打印统计
        poller.print_final_stats()

        if filename:
            print(f"✅ 并发轮询完成！结果已保存到 {filename}")
    else:
        print("❌ 并发轮询失败")

if __name__ == "__main__":
    main()
