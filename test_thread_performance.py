import os
import time
import threading
import requests
import json
from concurrent.futures import ThreadPoolExecutor, as_completed

def get_system_info():
    """获取系统信息"""
    print("=== 系统性能信息 ===")

    # CPU核心数
    cpu_count = os.cpu_count()
    print(f"🖥️  CPU核心数: {cpu_count}")

    # 推荐的线程数范围
    min_threads = max(1, cpu_count // 4)
    recommended_threads = min(cpu_count * 2, cpu_count * 3)
    max_threads = cpu_count * 4

    print(f"📊 推荐线程数范围:")
    print(f"   最小: {min_threads} 线程")
    print(f"   推荐: {recommended_threads} 线程")
    print(f"   最大: {max_threads} 线程")

    print(f"\n💡 对于你的系统 ({cpu_count}核):")
    print(f"   • 轻量级任务: {cpu_count} 线程")
    print(f"   • 中等负载: {cpu_count * 2} 线程")
    print(f"   • 高负载网络: {cpu_count * 3} 线程")
    print(f"   • 极限性能: {cpu_count * 4} 线程")

    return cpu_count, recommended_threads

def test_api_performance(thread_count):
    """测试不同线程数的API性能"""
    print(f"\n=== 测试 {thread_count} 线程性能 ===")

    # 测试数据 - 使用一些固定的联系人
    test_contacts = [
        {"nickName": "🌟梦寐羽球1️⃣", "userName": "39309441864@chatroom"},
        {"nickName": "测试好友1", "userName": "test1"},
        {"nickName": "测试好友2", "userName": "test2"},
        {"nickName": "测试好友3", "userName": "test3"},
        {"nickName": "测试好友4", "userName": "test4"},
    ] * 10  # 重复10次，共有50个测试任务

    target_date = "2025-09-02"
    results = []
    errors = 0

    def process_contact(contact):
        """处理单个联系人"""
        try:
            nick_name = contact['nickName']
            user_name = contact['userName']

            # 模拟API调用（这里用一个简单的HTTP请求来测试）
            url = 'http://localhost:5030/api/v1/contact'
            params = {'format': 'json', 'limit': '5'}

            start_time = time.time()
            response = requests.get(url, params=params, timeout=10)
            end_time = time.time()

            response_time = end_time - start_time

            if response.status_code == 200:
                return {
                    'contact': nick_name,
                    'success': True,
                    'response_time': response_time
                }
            else:
                return {
                    'contact': nick_name,
                    'success': False,
                    'response_time': response_time,
                    'error': f"HTTP {response.status_code}"
                }

        except Exception as e:
            return {
                'contact': contact['nickName'],
                'success': False,
                'response_time': 0,
                'error': str(e)
            }

    # 使用ThreadPoolExecutor进行并发测试
    start_time = time.time()

    with ThreadPoolExecutor(max_workers=thread_count) as executor:
        # 提交所有任务
        future_to_contact = {
            executor.submit(process_contact, contact): contact
            for contact in test_contacts
        }

        # 收集结果
        for future in as_completed(future_to_contact):
            result = future.result()
            results.append(result)
            if not result['success']:
                errors += 1

    end_time = time.time()
    total_time = end_time - start_time

    # 计算统计信息
    successful_requests = len(results) - errors
    success_rate = (successful_requests / len(results)) * 100

    avg_response_time = sum(r['response_time'] for r in results if r['success']) / successful_requests
    requests_per_second = len(results) / total_time

    print(f"📊 测试结果 ({thread_count} 线程):")
    print(f"   总请求数: {len(results)}")
    print(f"   成功请求: {successful_requests}")
    print(f"   失败请求: {errors}")
    print(f"   成功率: {success_rate:.1f}%")
    print(".2f")
    print(".2f")
    print(".1f")

    return {
        'thread_count': thread_count,
        'total_time': total_time,
        'success_rate': success_rate,
        'avg_response_time': avg_response_time,
        'requests_per_second': requests_per_second,
        'errors': errors
    }

def compare_thread_counts():
    """比较不同线程数量的性能"""
    print("=== 线程数量性能对比 ===")

    # 获取系统信息
    cpu_count, recommended = get_system_info()

    # 测试的线程数量
    thread_counts = [1, 2, 4, 6, 8, 12, 16]

    # 过滤出适合的线程数量
    suitable_counts = [t for t in thread_counts if t <= cpu_count * 4]

    print(f"\n🚀 开始性能测试 (测试 {len(suitable_counts)} 种线程配置)...")

    results = []
    for count in suitable_counts:
        result = test_api_performance(count)
        results.append(result)

    # 找出最佳配置
    if results:
        best_result = max(results, key=lambda x: x['requests_per_second'])

        print("\n🏆 性能测试总结:")
        print(f"  最快配置: {best_result['thread_count']} 线程")
        print(".2f")
        print(".1f")
        print(f"  成功率: {best_result['success_rate']:.1f}%")

        print("\n📈 详细对比:")
        print("<10")
        print("-" * 60)
        for result in results:
            print("<10")

    return results

if __name__ == "__main__":
    print("开始线程性能测试和系统分析...")
    results = compare_thread_counts()

    print("\n💡 建议:")
    print("1. 网络密集型任务: 使用更多线程 (CPU核心数 * 2-3)")
    print("2. CPU密集型任务: 使用较少线程 (CPU核心数)")
    print("3. 内存受限: 减少线程数量")
    print("4. API限制: 控制请求频率，避免被限流")

    if results:
        best = max(results, key=lambda x: x['requests_per_second'])
        print(f"\n🎯 你的系统最佳配置: {best['thread_count']} 线程")
        print(".1f")
        print(".2f")
