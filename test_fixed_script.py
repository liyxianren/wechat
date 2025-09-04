import requests
from urllib.parse import quote

def test_fixed_api_call():
    """测试修复后的API调用"""
    print("=== 测试修复后的API调用 ===")

    # 使用正确的群聊ID
    user_name = "39309441864@chatroom"  # 🌟梦寐羽球1️⃣ 的实际userName
    nick_name = "🌟梦寐羽球1️⃣"
    target_date = "2025-09-02"

    print(f"🎯 测试群聊: {nick_name}")
    print(f"🆔 UserName: {user_name}")

    try:
        # 使用修复后的参数格式
        params = {
            'time': f'{target_date}~{target_date}',
            'talker': user_name,  # requests会自动处理URL编码
            'format': 'json'
        }

        print(f"📡 请求参数: {params}")

        response = requests.get('http://localhost:5030/api/v1/chatlog', params=params, timeout=30)

        print(f"📊 响应状态: HTTP {response.status_code}")

        if response.status_code == 200:
            content = response.text.strip()
            print(f"📄 响应长度: {len(content)} 字符")

            if content and content != "null" and content != "" and content != "[]" and len(content) > 10:
                print("✅ 检测到有效内容！")

                try:
                    import json
                    messages = json.loads(content)
                    if isinstance(messages, list) and len(messages) > 0:
                        print(f"📊 消息数量: {len(messages)}")

                        # 显示前3条消息作为示例
                        print("\n📝 前3条消息预览:")
                        for i, msg in enumerate(messages[:3], 1):
                            sender_name = msg.get('senderName', '未知')
                            time_str = msg.get('time', '')[:19]
                            content_text = msg.get('content', '').strip()[:50]  # 只显示前50字符

                            print(f"  {i}. {sender_name} {time_str}")
                            print(f"     {content_text}...")
                            print()

                        # 转换为文本格式
                        text_lines = []
                        for msg in messages:
                            sender_name = msg.get('senderName', '未知')
                            time_str = msg.get('time', '')[:19]
                            content_text = msg.get('content', '').strip()

                            if content_text:
                                text_lines.append(f"{sender_name} {time_str}")
                                text_lines.append(content_text)
                                text_lines.append("")

                        text_content = "\n".join(text_lines)
                        print(f"✅ 成功转换为文本格式 ({len(text_content)} 字符)")
                        print(f"📄 文本预览:\n{text_content[:300]}...")

                        return text_content
                    else:
                        print("❌ 消息列表为空")
                        return None

                except json.JSONDecodeError as e:
                    print(f"❌ JSON解析失败: {e}")
                    return None
            else:
                print("❌ 响应内容为空或无效")
                print(f"📄 原始内容: '{content}'")
                return None
        else:
            print(f"❌ 请求失败: {response.status_code}")
            print(f"📄 错误信息: {response.text}")
            return None

    except Exception as e:
        print(f"❌ 请求异常: {e}")
        return None

def compare_with_original():
    """比较修复前后的参数格式"""
    print("\n=== 参数格式对比 ===")

    user_name = "39309441864@chatroom"
    target_date = "2025-09-02"

    print("🔧 修复前参数格式:")
    old_params = {
        'time': target_date,
        'talker': user_name,
        'format': 'text'
    }
    print(f"  {old_params}")

    print("\n🔧 修复后参数格式:")
    new_params = {
        'time': f'{target_date}~{target_date}',
        'talker': user_name,
        'format': 'json'
    }
    print(f"  {new_params}")

    print("\n📊 主要改进:")
    print("  1. 时间格式: target_date → target_date~target_date")
    print("  2. 响应格式: text → json")
    print("  3. 判断逻辑: 更严格的内容检查")
    print("  4. 错误处理: JSON解析和格式转换")

if __name__ == "__main__":
    print("开始测试修复后的脚本...")

    success = test_fixed_api_call()

    if success:
        print("\n🎉 测试成功！脚本修复有效")
        print("✅ 现在可以正常获取群聊消息了")
    else:
        print("\n❌ 测试失败，需要进一步调试")
    compare_with_original()

    print("\n测试完成！")
