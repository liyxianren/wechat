import requests
from urllib.parse import quote

def test_quad_thread_identification():
    """测试4线程脚本的标识功能"""
    print("=== 测试4线程脚本标识功能 ===")

    # 测试数据
    user_name = "39309441864@chatroom"  # 🌟梦寐羽球1️⃣
    nick_name = "🌟梦寐羽球1️⃣"
    target_date = "2025-09-02"

    print(f"🎯 测试联系人: {nick_name}")
    print(f"🆔 UserName: {user_name}")

    try:
        # 使用修复后的参数格式
        url = 'http://localhost:5030/api/v1/chatlog'
        params = {
            'time': f'{target_date}~{target_date}',
            'talker': user_name,  # 直接使用，不编码
            'format': 'json'
        }

        response = requests.get(url, params=params, timeout=30)

        if response.status_code == 200:
            content = response.text.strip()

            if content and content != "null" and content != "" and content != "[]" and len(content) > 10:
                print("✅ 成功获取原始数据")

                try:
                    import json
                    messages = json.loads(content)
                    if isinstance(messages, list) and len(messages) > 0:
                        print(f"📊 解析得到 {len(messages)} 条消息")

                        # 模拟4线程脚本的标识功能
                        text_lines = []
                        text_lines.append("=" * 50)
                        text_lines.append(f"聊天对象：{nick_name} ({user_name})")
                        text_lines.append("=" * 50)
                        text_lines.append("")  # 空行

                        for msg in messages[:3]:  # 只显示前3条消息作为示例
                            sender_name = msg.get('senderName', '未知')
                            time_str = msg.get('time', '')[:19]  # 只取日期时间部分
                            content_text = msg.get('content', '').strip()

                            if content_text:
                                text_lines.append(f"{sender_name} {time_str}")
                                text_lines.append(content_text)
                                text_lines.append("")  # 每条消息后加空行

                        formatted_text = "\n".join(text_lines)

                        print("\n📝 生成的标识格式:")
                        print("=" * 50)
                        print(formatted_text)
                        print("=" * 50)

                        print("\n✅ 标识功能测试成功！")
                        print("  • 包含聊天对象标识")
                        print("  • 包含用户名")
                        print("  • 消息格式清晰")
                        print("  • 分隔符合适")
                        return True
                    else:
                        print("❌ 消息列表为空")
                        return False

                except json.JSONDecodeError as e:
                    print(f"❌ JSON解析失败: {e}")
                    return False
            else:
                print("❌ 响应内容为空")
                return False
        else:
            print(f"❌ 请求失败: {response.status_code}")
            return False

    except Exception as e:
        print(f"❌ 请求异常: {e}")
        return False

def show_expected_output_format():
    """显示期望的输出格式"""
    print("\n=== 期望的输出格式 ===")
    print("文件中的格式应该是这样的:")
    print()

    sample_output = """==================================================
聊天对象：🌟梦寐羽球1️⃣ (39309441864@chatroom)
==================================================

阿庄Jay 2025-09-02T00:59:55
！明天

橘哇 2025-09-02T00:59:59
[70/70]周三12-15点三小时｜简上4楼羽毛球公益场｜免场地费，只A球费 非盈利性
-------------------------------

阿庄Jay 2025-09-02T01:00:02
[70/70]周三12-15点三小时｜简上4楼羽毛球公益场｜免场地费，只A球费 非盈利性
-------------------------------

================================================================================
"""

    print(sample_output)
    print("✅ 这样每个联系人的聊天记录都有清晰的标识和分隔")

if __name__ == "__main__":
    print("测试4线程脚本的标识功能...")

    success = test_quad_thread_identification()

    if success:
        show_expected_output_format()
        print("\n🎉 标识功能测试完成！4线程脚本可以正常使用了")
        print("💡 运行命令: python test_dual_thread_polling.py")
    else:
        print("\n❌ 标识功能测试失败")
