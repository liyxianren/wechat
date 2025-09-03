# 微信聊天记录总结工具

基于 Flask + Chatlog + Deepseek API 的微信聊天记录智能总结系统。

## 功能特性

- 🤖 智能分析微信聊天记录
- 📊 自动总结聊天内容和要点
- 🔍 支持时间范围和联系人筛选
- 🌐 现代化Web界面
- 🚀 一键启动所有服务
- 📱 响应式设计，支持移动端

## 系统架构

```
用户界面 (Web) → Flask API → Chatlog服务 → 微信数据库
                    ↓
              Deepseek API → AI总结
```

## 安装指南

### 1. 环境要求

- Python 3.8+
- Go 1.19+ (用于编译 chatlog)
- Windows/macOS/Linux

### 2. 安装 Chatlog

**方法1：下载预编译版本**
```bash
# 访问 https://github.com/sjzar/chatlog/releases
# 下载适合你系统的版本并放到 PATH 中
```

**方法2：从源码编译**
```bash
go install github.com/sjzar/chatlog@latest
```

### 3. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

### 4. 配置环境变量

复制并编辑配置文件：
```bash
cp .env.example .env
```

编辑 `.env` 文件，添加你的 Deepseek API 密钥：
```env
DEEPSEEK_API_KEY=your-api-key-here
```

## 快速开始

### 准备微信数据

1. **解密微信数据**
   ```bash
   chatlog decrypt
   ```

2. **验证数据可用性**
   ```bash
   chatlog server
   # 在另一个终端测试
   curl http://localhost:5030/api/v1/contact
   ```

### 启动应用

**方法1：使用启动脚本（推荐）**
```bash
python deploy/start_services.py
```

**方法2：手动启动**
```bash
# 终端1: 启动 chatlog 服务
chatlog server

# 终端2: 启动 Flask 应用
python app.py
```

### 访问应用

浏览器访问: http://localhost:5000

## 使用指南

### 查询格式

支持以下查询格式：

1. **标准格式**
   ```
   2025年1月1日到2月2日我和张昊熙的聊天记录
   ```

2. **简化格式**
   ```
   1月15日到1月20日我和小明的聊天记录
   ```

3. **日期格式**
   ```
   张三 2025-01-01到2025-02-02
   ```

### API 接口

#### 创建总结
```bash
POST /api/summary
Content-Type: application/json

{
    "query": "2025年1月1日到2月2日我和张昊熙的聊天记录"
}
```

#### 搜索联系人
```bash
GET /api/contacts?keyword=张三
```

#### 检查服务状态
```bash
GET /api/status
```

## 项目结构

```
wechat-summary-app/
├── app.py                      # Flask 主应用
├── config.py                   # 配置文件
├── requirements.txt            # Python 依赖
├── services/                   # 服务层
│   ├── chatlog_service.py     # Chatlog API 集成
│   ├── deepseek_service.py    # Deepseek API 集成
│   └── summary_service.py     # 业务逻辑
├── templates/                 # HTML 模板
│   └── index.html            # 主页模板
├── static/                   # 静态文件
│   ├── css/
│   ├── js/
│   └── images/
└── deploy/                   # 部署脚本
    └── start_services.py    # 服务启动器
```

## 配置说明

### 环境变量

- `DEEPSEEK_API_KEY`: Deepseek API 密钥（必需）
- `CHATLOG_BASE_URL`: Chatlog 服务地址（默认：http://localhost:5030）
- `APP_HOST`: Flask 应用主机（默认：127.0.0.1）
- `APP_PORT`: Flask 应用端口（默认：5000）
- `FLASK_DEBUG`: 调试模式（默认：True）

### Chatlog 配置

确保 chatlog 服务能够访问微信数据：

1. **Windows用户**：运行 `chatlog key` 获取密钥
2. **macOS用户**：需要临时关闭 SIP
3. **解密数据**：运行 `chatlog decrypt`

## 故障排除

### 常见问题

1. **Chatlog 服务启动失败**
   - 检查 chatlog 是否正确安装
   - 确保微信数据已解密
   - 检查端口 5030 是否被占用

2. **Deepseek API 调用失败**
   - 检查 API 密钥是否正确
   - 确认网络连接正常
   - 查看API限额是否充足

3. **找不到联系人**
   - 确认联系人姓名拼写正确
   - 尝试使用备注名或昵称
   - 检查时间范围是否有聊天记录

4. **页面显示异常**
   - 检查浏览器控制台错误
   - 确认静态文件加载正常
   - 尝试清除浏览器缓存

### 调试方法

1. **查看日志**
   ```bash
   # Flask 应用日志
   python app.py
   
   # Chatlog 服务日志
   chatlog server --verbose
   ```

2. **测试API**
   ```bash
   # 测试 Chatlog 服务
   curl http://localhost:5030/api/v1/contact
   
   # 测试 Flask 应用
   curl http://localhost:5000/api/status
   ```

## 开发指南

### 添加新功能

1. **后端API**：在 `app.py` 中添加新路由
2. **服务层**：在 `services/` 目录下添加新服务
3. **前端界面**：修改 `templates/index.html`

### 自定义配置

修改 `config.py` 中的配置类，添加新的配置项。

### 部署到生产环境

1. 设置 `FLASK_DEBUG=False`
2. 使用 Gunicorn 或 uWSGI 部署 Flask 应用
3. 配置反向代理（Nginx）
4. 设置 SSL 证书

## 许可证

本项目基于 MIT 许可证开源。

## 贡献

欢迎提交 Issue 和 Pull Request！

## 致谢

- [Chatlog](https://github.com/sjzar/chatlog) - 微信数据导出工具
- [Deepseek](https://www.deepseek.com/) - AI 对话服务
- [Flask](https://flask.palletsprojects.com/) - Web 框架
- [Bootstrap](https://getbootstrap.com/) - UI 框架 