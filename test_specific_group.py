import requests

def test_specific_group_api():
    """测试用户提供的具体API调用"""
    print("=== 测试用户提供的具体API调用 ===")

    # 用户提供的URL
    url = "http://localhost:5030/api/v1/chatlog"
    params = {
        'time': '2025-09-02~2025-09-02',
        'talker': '🌟梦寐羽球1️⃣',
        'format': 'json'
    }

    print(f"📡 请求URL: {url}")
    print(f"📝 参数: {params}")

    try:
        response = requests.get(url, params=params, timeout=30)

        print(f"📊 响应状态: HTTP {response.status_code}")
        print(f"📄 响应类型: {response.headers.get('content-type', 'unknown')}")

        if response.status_code == 200:
            content = response.text.strip()
            if content and content != "null":
                print(f"✅ 成功获取记录 ({len(content)} 字符)")
                print(f"📄 内容预览: {content[:300]}...")
                print(f"\n📄 完整内容:\n{content}")

                # 如果是JSON格式，尝试解析
                try:
                    import json
                    data = json.loads(content)
                    print(f"\n📊 JSON解析结果:")
                    print(f"  类型: {type(data)}")
                    if isinstance(data, list):
                        print(f"  消息数量: {len(data)}")
                        if data:
                            print(f"  第一条消息: {data[0]}")
                    elif isinstance(data, dict):
                        print(f"  键: {list(data.keys())}")
                except json.JSONDecodeError as e:
                    print(f"❌ JSON解析失败: {e}")

                return True
            else:
                print("❌ 返回内容为空")
                return False
        else:
            print(f"❌ 请求失败: {response.status_code}")
            print(f"📄 错误信息: {response.text}")
            return False

    except Exception as e:
        print(f"❌ 请求异常: {e}")
        return False

def test_different_formats():
    """测试不同的format参数"""
    print("\n=== 测试不同的format参数 ===")

    base_params = {
        'time': '2025-09-02~2025-09-02',
        'talker': '🌟梦寐羽球1️⃣'
    }

    formats = ['json', 'text', 'csv']

    for fmt in formats:
        print(f"\n📝 测试format={fmt}")
        params = base_params.copy()
        params['format'] = fmt

        try:
            response = requests.get('http://localhost:5030/api/v1/chatlog', params=params, timeout=30)

            if response.status_code == 200:
                content = response.text.strip()
                if content and content != "null":
                    print(f"  ✅ 成功 ({len(content)} 字符)")
                    print(f"  📄 预览: {content[:150]}...")
                else:
                    print("  ❌ 无内容")
            else:
                print(f"  ❌ 失败: {response.status_code}")

        except Exception as e:
            print(f"  ❌ 异常: {e}")

def compare_with_script_encoding():
    """比较用户提供的参数和脚本的编码"""
    print("\n=== 比较编码方式 ===")

    import urllib.parse

    talker_name = '🌟梦寐羽球1️⃣'

    # 用户提供的编码
    user_encoded = '%F0%9F%8C%9F%E6%A2%A6%E5%AF%90%E7%BE%BD%E7%90%831%EF%B8%8F%E2%83%A3'
    print(f"👤 用户提供的编码: {user_encoded}")

    # Python的quote编码
    python_encoded = urllib.parse.quote(talker_name)
    print(f"🐍 Python quote编码: {python_encoded}")

    # 手动URL编码
    manual_encoded = talker_name.encode('utf-8').hex()
    print(f"📝 手动十六进制编码: {manual_encoded}")

    # 测试不同的编码方式
    encodings = [
        ('用户编码', user_encoded),
        ('Python编码', python_encoded),
    ]

    for name, encoded in encodings:
        print(f"\n🔍 测试{name}: {encoded}")

        try:
            url = 'http://localhost:5030/api/v1/chatlog'
            params = {
                'time': '2025-09-02~2025-09-02',
                'talker': encoded,
                'format': 'json'
            }

            response = requests.get(url, params=params, timeout=30)

            if response.status_code == 200:
                content = response.text.strip()
                if content and content != "null":
                    print(f"  ✅ 成功 ({len(content)} 字符)")
                else:
                    print("  ❌ 无内容")
            else:
                print(f"  ❌ 失败: {response.status_code}")

        except Exception as e:
            print(f"  ❌ 异常: {e}")

if __name__ == "__main__":
    print("开始测试🌟梦寐羽球1️⃣群聊API...")

    success = test_specific_group_api()

    if success:
        test_different_formats()
        compare_with_script_encoding()

    print("\n测试完成！")
