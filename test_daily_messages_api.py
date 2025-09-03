#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试今日聊天记录API功能
"""

import requests
import json
from datetime import datetime, timedelta
import sys

class DailyMessagesAPITest:
    def __init__(self, base_url="http://127.0.0.1:5000"):
        self.base_url = base_url
        self.test_results = []
        
    def log_test(self, test_name, success, message=""):
        """记录测试结果"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}: {message}")
        self.test_results.append({
            'test': test_name,
            'success': success,
            'message': message
        })
    
    def test_service_status(self):
        """测试服务状态"""
        try:
            response = requests.get(f"{self.base_url}/api/status", timeout=5)
            if response.status_code == 200:
                data = response.json()
                if data.get('success') and data.get('chatlog_available'):
                    self.log_test("服务状态检查", True, f"Chatlog服务可用: {data.get('current_account', 'Unknown')}")
                    return True
                else:
                    self.log_test("服务状态检查", False, "Chatlog服务不可用")
                    return False
            else:
                self.log_test("服务状态检查", False, f"HTTP {response.status_code}")
                return False
        except Exception as e:
            self.log_test("服务状态检查", False, str(e))
            return False
    
    def test_daily_messages_api_basic(self):
        """测试基本API调用"""
        try:
            today = datetime.now().strftime('%Y-%m-%d')
            params = {
                'date': today,
                'format': 'json',
                'limit': 10
            }
            
            response = requests.get(f"{self.base_url}/api/daily-messages", 
                                  params=params, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    result_data = data['data']
                    self.log_test("基本API调用", True, 
                                f"日期: {result_data.get('date')}, "
                                f"消息数: {result_data.get('total_messages')}, "
                                f"对话人数: {result_data.get('total_contacts')}")
                    return True, result_data
                else:
                    self.log_test("基本API调用", False, data.get('message', '未知错误'))
                    return False, None
            else:
                self.log_test("基本API调用", False, f"HTTP {response.status_code}")
                return False, None
                
        except Exception as e:
            self.log_test("基本API调用", False, str(e))
            return False, None
    
    def test_different_dates(self):
        """测试不同日期参数"""
        dates_to_test = [
            datetime.now().strftime('%Y-%m-%d'),  # 今天
            (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d'),  # 昨天
            '2024-12-25',  # 特定日期
        ]
        
        success_count = 0
        for test_date in dates_to_test:
            try:
                params = {
                    'date': test_date,
                    'format': 'json',
                    'limit': 1
                }
                
                response = requests.get(f"{self.base_url}/api/daily-messages", 
                                      params=params, timeout=15)
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('success'):
                        result_data = data['data']
                        msg_count = result_data.get('total_messages', 0)
                        self.log_test(f"日期参数测试 ({test_date})", True, 
                                    f"{msg_count} 条消息")
                        success_count += 1
                    else:
                        self.log_test(f"日期参数测试 ({test_date})", False, 
                                    data.get('message', '未知错误'))
                else:
                    self.log_test(f"日期参数测试 ({test_date})", False, 
                                f"HTTP {response.status_code}")
                    
            except Exception as e:
                self.log_test(f"日期参数测试 ({test_date})", False, str(e))
        
        return success_count > 0
    
    def test_different_formats(self):
        """测试不同输出格式"""
        today = datetime.now().strftime('%Y-%m-%d')
        formats = ['json', 'text']
        
        success_count = 0
        for format_type in formats:
            try:
                params = {
                    'date': today,
                    'format': format_type,
                    'limit': 5
                }
                
                response = requests.get(f"{self.base_url}/api/daily-messages", 
                                      params=params, timeout=20)
                
                if response.status_code == 200:
                    if format_type == 'json':
                        # JSON格式应该能解析
                        try:
                            data = response.json()
                            if data.get('success'):
                                self.log_test(f"格式测试 ({format_type})", True, 
                                            "JSON格式正确")
                                success_count += 1
                            else:
                                self.log_test(f"格式测试 ({format_type})", False, 
                                            "JSON返回失败")
                        except json.JSONDecodeError:
                            self.log_test(f"格式测试 ({format_type})", False, 
                                        "JSON解析失败")
                    else:
                        # 文本格式应该是纯文本
                        content_type = response.headers.get('Content-Type', '')
                        if 'text/plain' in content_type:
                            self.log_test(f"格式测试 ({format_type})", True, 
                                        f"文本格式正确, 长度: {len(response.text)}")
                            success_count += 1
                        else:
                            self.log_test(f"格式测试 ({format_type})", False, 
                                        f"Content-Type: {content_type}")
                else:
                    self.log_test(f"格式测试 ({format_type})", False, 
                                f"HTTP {response.status_code}")
                    
            except Exception as e:
                self.log_test(f"格式测试 ({format_type})", False, str(e))
        
        return success_count > 0
    
    def test_page_access(self):
        """测试页面访问"""
        pages_to_test = [
            ('主页', '/'),
            ('完整界面', '/daily-messages')
        ]
        
        success_count = 0
        for page_name, url in pages_to_test:
            try:
                response = requests.get(f"{self.base_url}{url}", timeout=10)
                
                if response.status_code == 200:
                    if 'text/html' in response.headers.get('Content-Type', ''):
                        self.log_test(f"页面访问 ({page_name})", True, 
                                    f"页面加载成功")
                        success_count += 1
                    else:
                        self.log_test(f"页面访问 ({page_name})", False, 
                                    "非HTML响应")
                else:
                    self.log_test(f"页面访问 ({page_name})", False, 
                                f"HTTP {response.status_code}")
                    
            except Exception as e:
                self.log_test(f"页面访问 ({page_name})", False, str(e))
        
        return success_count > 0
    
    def run_all_tests(self):
        """运行所有测试"""
        print("🚀 开始测试今日聊天记录功能...")
        print("=" * 50)
        
        # 1. 检查服务状态
        if not self.test_service_status():
            print("❌ 服务不可用，跳过后续测试")
            return False
        
        print()
        
        # 2. 基本API测试
        print("📋 测试基本API功能...")
        api_success, _ = self.test_daily_messages_api_basic()
        print()
        
        # 3. 不同日期测试  
        print("📅 测试不同日期参数...")
        date_success = self.test_different_dates()
        print()
        
        # 4. 不同格式测试
        print("📄 测试不同输出格式...")
        format_success = self.test_different_formats()
        print()
        
        # 5. 页面访问测试
        print("🌐 测试页面访问...")
        page_success = self.test_page_access()
        print()
        
        # 总结
        print("=" * 50)
        total_tests = len(self.test_results)
        passed_tests = sum(1 for r in self.test_results if r['success'])
        failed_tests = total_tests - passed_tests
        
        print(f"📊 测试总结:")
        print(f"   总测试数: {total_tests}")
        print(f"   通过数: {passed_tests}")
        print(f"   失败数: {failed_tests}")
        print(f"   通过率: {(passed_tests/total_tests*100):.1f}%")
        
        if failed_tests > 0:
            print(f"\n❌ 失败的测试:")
            for result in self.test_results:
                if not result['success']:
                    print(f"   - {result['test']}: {result['message']}")
        
        overall_success = api_success and (passed_tests >= total_tests * 0.8)
        if overall_success:
            print(f"\n✅ 功能测试基本通过！")
        else:
            print(f"\n⚠️ 部分功能存在问题，请检查配置")
            
        return overall_success

def main():
    print("🔧 今日聊天记录功能测试工具")
    print("=" * 50)
    
    # 检查命令行参数
    base_url = "http://127.0.0.1:5000"
    if len(sys.argv) > 1:
        base_url = sys.argv[1]
    
    print(f"🌐 测试目标: {base_url}")
    print()
    
    # 运行测试
    tester = DailyMessagesAPITest(base_url)
    success = tester.run_all_tests()
    
    # 返回退出码
    sys.exit(0 if success else 1)

if __name__ == '__main__':
    main()