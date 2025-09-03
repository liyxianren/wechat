# 微信聊天记录分析工具 - 使用指南

## 为新用户配置不同微信账号

### 自动检测和配置（推荐）

#### 方法1: 使用自动检测工具

1. **运行账号检测工具**：
   ```bash
   python quick_account_setup.py
   ```

2. **工具会自动**：
   - 扫描所有可能的微信数据目录
   - 找到所有微信账号
   - 自动选择最大的账号（通常是主要使用的账号）
   - 显示配置信息

3. **获取解密密钥**：
   ```bash
   # 确保微信客户端正在运行并已登录目标账号
   ./chatlog.exe key
   ```

4. **将密钥添加到配置**：
   - 复制工具输出的配置信息
   - 将其添加到 `config.py` 的 `ACCOUNTS` 字典中
   - 用实际密钥替换 `YOUR_KEY_HERE`

#### 方法2: 手动配置

### 1. 查找微信数据目录

微信数据通常存储在以下位置：
- `C:\Users\{用户名}\Documents\WeChat Files\`
- `C:\Users\{用户名}\AppData\Roaming\Tencent\WeChat\WeChat Files\`
- `C:\Users\{用户名}\xwechat_files\`

在这些目录下查找以 `wxid_` 开头的文件夹，例如：
- `wxid_6lwof2u1u46j22_5112`
- `wxid_abc123def456`

### 2. 获取解密密钥

**重要**: 必须先启动微信客户端并登录到目标账号！

```bash
# 在chatlog目录下运行
./chatlog.exe key
```

命令会输出类似这样的密钥：
```
007cfaadff5f40ba8f8f53b6ca7b9c2773b1262cc2e04f3583aa330eaac64b10
```

### 3. 配置账号信息

在 `config.py` 文件中的 `ACCOUNTS` 字典里添加新账号：

```python
ACCOUNTS = {
    'default': DEFAULT_ACCOUNT,
    'your_account': {  # 账号标识符，可以自定义
        'name': '你的账号名称',  # 显示名称
        'data_dir': 'C:\\Users\\Administrator\\xwechat_files\\wxid_your_account',  # 微信数据目录
        'work_dir': 'C:\\Users\\Administrator\\Desktop\\chatlog\\data\\your_account',  # 工作目录
        'key': 'your_64_character_hex_key_here'  # 解密密钥
    }
}
```

### 4. 验证配置

#### 测试解密：
```bash
./chatlog.exe decrypt \
  --data-dir "C:\Users\Administrator\xwechat_files\wxid_your_account" \
  --work-dir "C:\Users\Administrator\Desktop\chatlog\data\your_account" \
  --key "your_64_character_hex_key_here" \
  --version 4 \
  --platform windows
```

#### 测试HTTP服务：
```bash
./chatlog.exe server \
  --data-dir "C:\Users\Administrator\xwechat_files\wxid_your_account" \
  --work-dir "C:\Users\Administrator\Desktop\chatlog\data\your_account" \
  --version 4 \
  --platform windows
```

### 5. 重启应用

重启Flask应用以加载新配置：
```bash
python app.py
```

## 切换账号

配置完成后，在Web界面中：
1. 点击右上角的账号下拉菜单
2. 选择要切换的账号
3. 系统会自动重启chatlog服务并切换到新账号

## 常见问题

### Q: 获取密钥时提示失败
**A**: 
1. 确保微信客户端正在运行
2. 确保已登录到目标微信账号
3. 以管理员权限运行命令提示符
4. Windows Defender可能会阻止，需要添加信任

### Q: 找不到微信数据目录
**A**:
1. 运行 `python quick_account_setup.py` 自动检测
2. 手动查找：
   - 打开微信客户端
   - 设置 → 文件管理 → 查看聊天记录存储位置

### Q: 解密失败
**A**:
1. 检查data-dir路径是否正确
2. 检查密钥是否正确（64位十六进制）
3. 确保微信版本匹配（使用--version 4）
4. 确保有足够的磁盘空间

### Q: HTTP服务启动失败
**A**:
1. 检查端口5030是否被占用
2. 确保data-dir和work-dir都正确设置
3. 确保解密步骤已成功完成

## 完整流程示例

假设要配置微信账号 `wxid_abc123def456`：

```bash
# 1. 自动检测（可选）
python quick_account_setup.py

# 2. 获取密钥（微信必须运行）
./chatlog.exe key
# 假设输出: 123abc456def789...（64字符）

# 3. 编辑config.py
# 在ACCOUNTS中添加：
'abc123': {
    'name': '小明的微信',
    'data_dir': 'C:\\Users\\YourName\\Documents\\WeChat Files\\wxid_abc123def456',
    'work_dir': 'C:\\Users\\Administrator\\Desktop\\chatlog\\data\\abc123',
    'key': '123abc456def789...'
}

# 4. 测试解密
./chatlog.exe decrypt --data-dir "C:\Users\YourName\Documents\WeChat Files\wxid_abc123def456" --work-dir "C:\Users\Administrator\Desktop\chatlog\data\abc123" --key "123abc456def789..." --version 4 --platform windows

# 5. 重启应用
python app.py
```

## 注意事项

1. **隐私安全**: 密钥和聊天数据包含敏感信息，请妥善保管
2. **版本兼容**: 目前支持微信4.0版本，使用--version 4
3. **权限要求**: 某些操作可能需要管理员权限
4. **存储空间**: 解密数据需要额外存储空间，确保磁盘空间充足
5. **备份建议**: 重要数据请先备份再进行操作

## 技术原理

1. **数据目录**: 微信将聊天记录加密存储在本地数据库中
2. **密钥获取**: 通过读取微信进程内存获取解密密钥
3. **解密过程**: 使用密钥解密数据库文件到工作目录
4. **HTTP服务**: 提供API接口访问解密后的数据
5. **多账号**: 通过不同的数据目录和工作目录隔离不同账号