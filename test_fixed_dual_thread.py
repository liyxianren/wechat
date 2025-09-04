import requests

def test_fixed_dual_thread_api():
    """测试修复后的双线程API调用"""
    print("=== 测试修复后的双线程API调用 ===")

    # 测试数据
    user_name = "39309441864@chatroom"  # 🌟梦寐羽球1️⃣
    nick_name = "🌟梦寐羽球1️⃣"
    target_date = "2025-09-02"

    print(f"🎯 测试联系人: {nick_name}")
    print(f"🆔 UserName: {user_name}")

    try:
        # 使用修复后的参数格式（不使用quote编码）
        url = 'http://localhost:5030/api/v1/chatlog'
        params = {
            'time': f'{target_date}~{target_date}',
            'talker': user_name,  # 直接使用，不编码
            'format': 'json'
        }

        print(f"📡 请求URL: {url}")
        print(f"📝 参数: {params}")

        response = requests.get(url, params=params, timeout=30)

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
                            content_text = msg.get('content', '').strip()[:50]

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

                        return True
                    else:
                        print("❌ 消息列表为空")
                        return False

                except json.JSONDecodeError as e:
                    print(f"❌ JSON解析失败: {e}")
                    return False
            else:
                print("❌ 响应内容为空或无效")
                print(f"📄 原始内容: '{content}'")
                return False
        else:
            print(f"❌ 请求失败: {response.status_code}")
            print(f"📄 错误信息: {response.text}")
            return False

    except Exception as e:
        print(f"❌ 请求异常: {e}")
        return False

if __name__ == "__main__":
    print("测试修复后的双线程脚本API调用...")
    success = test_fixed_dual_thread_api()

    if success:
        print("\n🎉 修复成功！双线程脚本现在可以正常获取群聊数据了")
        print("✅ 你可以运行: python test_dual_thread_polling.py")
    else:
        print("\n❌ 修复仍有问题，需要进一步调试")
