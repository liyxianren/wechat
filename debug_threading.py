import requests
from urllib.parse import quote

def test_api_call_with_debug():
    """详细调试API调用"""
    print("=== 详细API调用调试 ===")

    # 测试数据
    user_name = "39309441864@chatroom"  # 🌟梦寐羽球1️⃣
    nick_name = "🌟梦寐羽球1️⃣"
    target_date = "2025-09-02"

    print(f"🎯 测试联系人: {nick_name}")
    print(f"🆔 UserName: {user_name}")

    # 方式1：使用quote编码（双线程脚本的方式）
    print("\n🔧 方式1：使用quote编码（双线程脚本方式）")
    try:
        encoded_talker = quote(user_name)
        url = f'http://localhost:5030/api/v1/chatlog'
        params = {
            'time': f'{target_date}~{target_date}',
            'talker': encoded_talker,
            'format': 'json'
        }

        print(f"  📡 编码后talker: {encoded_talker}")
        print(f"  📡 完整URL: {url}?time={params['time']}&talker={params['talker']}&format={params['format']}")

        response = requests.get(url, params=params, timeout=30)
        print(f"  📊 响应状态: HTTP {response.status_code}")

        if response.status_code == 200:
            content = response.text.strip()
            print(f"  📄 内容长度: {len(content)}")

            if content and len(content) > 10:
                print("  ✅ 有内容")
                try:
                    import json
                    data = json.loads(content)
                    if isinstance(data, list):
                        print(f"  📊 消息数量: {len(data)}")
                    else:
                        print(f"  ❓ 数据类型: {type(data)}")
                except:
                    print("  ❓ 不是JSON格式")
            else:
                print("  ❌ 内容为空")
                print(f"  📄 原始内容: '{content}'")

    except Exception as e:
        print(f"  ❌ 异常: {e}")

    # 方式2：不使用quote编码（单线程脚本的方式）
    print("\n🔧 方式2：不使用quote编码（单线程脚本方式）")
    try:
        url = f'http://localhost:5030/api/v1/chatlog'
        params = {
            'time': f'{target_date}~{target_date}',
            'talker': user_name,  # 直接使用，不编码
            'format': 'json'
        }

        print(f"  📡 原始talker: {user_name}")
        print(f"  📡 完整URL: {url}?time={params['time']}&talker={params['talker']}&format={params['format']}")

        response = requests.get(url, params=params, timeout=30)
        print(f"  📊 响应状态: HTTP {response.status_code}")

        if response.status_code == 200:
            content = response.text.strip()
            print(f"  📄 内容长度: {len(content)}")

            if content and len(content) > 10:
                print("  ✅ 有内容")
                try:
                    import json
                    data = json.loads(content)
                    if isinstance(data, list):
                        print(f"  📊 消息数量: {len(data)}")
                    else:
                        print(f"  ❓ 数据类型: {type(data)}")
                except:
                    print("  ❓ 不是JSON格式")
            else:
                print("  ❌ 内容为空")
                print(f"  📄 原始内容: '{content}'")

    except Exception as e:
        print(f"  ❌ 异常: {e}")

def test_parameter_order():
    """测试参数顺序问题"""
    print("\n=== 测试参数顺序 ===")

    user_name = "39309441864@chatroom"
    nick_name = "🌟梦寐羽球1️⃣"
    target_date = "2025-09-02"

    # 模拟双线程脚本的调用
    print("🔍 模拟双线程脚本调用:")
    print(f"  函数定义: get_chatlog_for_contact(nick_name, user_name, target_date)")
    print(f"  调用参数: nick_name='{nick_name}', user_name='{user_name}', target_date='{target_date}'")
    print(f"  函数内使用: quote(user_name) = '{quote(user_name)}'")

    # 模拟单线程脚本的调用
    print("\n🔍 模拟单线程脚本调用:")
    print(f"  函数定义: get_chatlog_for_contact(talker_name, user_name, target_date)")
    print(f"  调用参数: talker_name='{nick_name}', user_name='{user_name}', target_date='{target_date}'")
    print(f"  函数内使用: user_name（直接使用） = '{user_name}'")

if __name__ == "__main__":
    print("开始调试双线程脚本问题...")
    test_api_call_with_debug()
    test_parameter_order()
    print("\n调试完成！")
