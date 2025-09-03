# Chatlog 项目技术说明文档

## 📝 项目概述

### 基本信息
- **项目名称**: Chatlog
- **开发语言**: Go (1.24.0+)
- **许可证**: Apache-2.0
- **项目类型**: 微信聊天记录分析工具
- **源码地址**: https://github.com/sjzar/chatlog

### 功能特性
Chatlog 是一个专业的微信聊天记录管理和分析工具，提供以下核心功能：

1. **数据提取与解密**
   - 从微信本地数据库提取聊天数据
   - 支持Windows/macOS双平台
   - 兼容微信3.x/4.0版本
   - 自动从进程内存获取解密密钥

2. **多种访问接口**
   - Terminal UI (TUI) 界面操作
   - HTTP RESTful API 服务
   - MCP (Model Context Protocol) 协议支持
   - 与AI助手无缝集成

3. **全媒体消息支持**
   - 文本消息完整提取
   - 图片/视频自动解密
   - 语音消息实时转码(SILK→MP3)
   - 文件、链接、小程序等特殊消息

4. **高级功能**
   - 多账号管理与切换
   - 自动监控数据更新
   - 聊天记录全文检索
   - 数据导出多种格式(JSON/CSV/纯文本)

### 支持环境
- **操作系统**: Windows 7+, macOS 10.14+
- **微信版本**: 3.x 系列, 4.0 系列
- **Go版本**: 1.24.0+

---

## 🏗️ 技术架构

### 整体架构设计
Chatlog 采用经典的分层架构模式，主要分为以下几层：

```
┌─────────────────┐
│   用户界面层     │ ← TUI界面 / HTTP API / MCP协议
├─────────────────┤
│   业务逻辑层     │ ← 聊天记录处理 / 账号管理 / 服务管理
├─────────────────┤
│   数据访问层     │ ← SQLite数据库操作 / 文件系统访问
├─────────────────┤
│   系统接口层     │ ← 进程检测 / 内存读取 / 文件监控
└─────────────────┘
```

### 核心技术栈

#### 后端框架
- **Web框架**: Gin - 轻量级HTTP框架
- **数据库**: SQLite3 + mattn/go-sqlite3 驱动
- **配置管理**: Viper - 灵活的配置解决方案
- **日志系统**: Zerolog - 结构化日志库

#### 用户界面
- **终端UI**: tview - 富文本终端界面框架
- **命令行**: Cobra - 现代化CLI应用框架

#### 多媒体处理
- **音频转码**: go-lame (SILK→MP3转换)
- **视频处理**: mp4ff - MP4文件处理
- **压缩解压**: LZ4 - 高性能压缩算法

#### 系统调用
- **进程管理**: gopsutil - 跨平台系统信息获取
- **文件监控**: fsnotify - 文件系统事件监控
- **加密解密**: golang.org/x/crypto

### 项目目录结构

```
chatlog/
├── cmd/chatlog/          # 命令行入口和子命令
│   ├── root.go          # 根命令和TUI入口
│   ├── cmd_server.go    # HTTP服务启动
│   ├── cmd_key.go       # 密钥获取命令
│   ├── cmd_decrypt.go   # 数据解密命令
│   └── cmd_version.go   # 版本信息命令
├── internal/            # 内部包，不对外暴露
│   ├── chatlog/         # 核心业务逻辑
│   │   ├── app.go       # TUI应用主体
│   │   └── manager.go   # 业务管理器
│   ├── wechat/          # 微信相关功能
│   │   ├── manager.go   # 微信实例管理
│   │   ├── process/     # 进程检测
│   │   ├── key/         # 密钥提取
│   │   └── decrypt/     # 数据解密
│   ├── wechatdb/        # 数据库操作
│   │   ├── wechatdb.go  # 数据库主接口
│   │   ├── repository/  # 数据仓库层
│   │   └── datasource/  # 数据源管理
│   ├── model/           # 数据模型定义
│   │   ├── message.go   # 消息模型
│   │   ├── contact.go   # 联系人模型
│   │   ├── session.go   # 会话模型
│   │   └── wxproto/     # 微信协议定义
│   ├── mcp/             # MCP协议实现
│   │   ├── mcp.go       # MCP服务器
│   │   ├── sse.go       # Server-Sent Events
│   │   └── tool.go      # MCP工具定义
│   ├── ui/              # 用户界面组件
│   │   ├── menu/        # 菜单组件
│   │   ├── form/        # 表单组件
│   │   ├── help/        # 帮助界面
│   │   └── style/       # 样式定义
│   └── errors/          # 错误处理
├── pkg/                 # 公共包，可以被外部引用
│   ├── config/          # 配置管理
│   ├── util/            # 工具函数
│   ├── version/         # 版本信息
│   └── appver/          # 应用版本检测
├── docs/                # 文档目录
├── script/              # 构建脚本
└── main.go             # 应用入口点
```

---

## ⚙️ 核心功能模块

### 1. 微信数据处理模块 (`internal/wechat/`)

#### 进程检测 (`process/detector.go`)
负责检测系统中运行的微信进程，获取进程基本信息：

**主要功能**:
- 跨平台进程扫描 (Windows/macOS)
- 微信版本识别和兼容性检查
- 进程内存访问权限验证
- 数据目录路径定位

**核心接口**:
```go
type Detector interface {
    FindProcesses() ([]*model.Process, error)
}
```

#### 密钥提取 (`key/extractor.go`)
从微信进程内存中提取数据库解密密钥：

**工作原理**:
- 内存模式匹配算法定位密钥
- 支持不同微信版本的密钥格式
- 内存访问权限管理
- 密钥有效性验证

#### 数据解密 (`decrypt/`)
使用提取的密钥解密微信数据库文件：

**支持的数据库类型**:
- MSG.db (消息数据库)
- MicroMsg.db (用户信息数据库)  
- Contact.db (联系人数据库)
- ChatRoom.db (群聊数据库)
- Media.db (多媒体索引数据库)

### 2. 数据库访问模块 (`internal/wechatdb/`)

#### 数据源管理 (`datasource/datasource.go`)
统一管理不同平台和版本的数据库连接：

```go
type DataSource interface {
    GetDB(dbType string) (*sql.DB, error)
    GetDBPath(dbType string) string
    Close() error
}
```

#### 数据仓库层 (`repository/`)
提供高层次的数据访问接口：

**消息仓库** (`message.go`):
- 按时间范围查询消息
- 按对话者筛选消息  
- 关键词全文搜索
- 分页查询支持

**联系人仓库** (`contact.go`):
- 联系人基本信息查询
- 好友关系管理
- 联系人搜索和筛选

**会话仓库** (`session.go`):
- 最近会话列表
- 会话统计信息
- 会话搜索功能

### 3. 用户界面模块 (`internal/ui/`)

#### TUI架构设计
基于 `tview` 框架构建的终端用户界面：

**主要组件**:
- `InfoBar`: 状态信息显示栏
- `Menu`: 主菜单和子菜单系统
- `Form`: 配置表单组件
- `Footer`: 操作提示底栏
- `Help`: 帮助信息界面

**交互设计**:
- 方向键导航
- Tab键切换界面
- ESC键返回上级
- Enter键确认操作

#### 应用主体 (`internal/chatlog/app.go`)
TUI应用的核心控制器：

**主要职责**:
- 界面布局管理
- 事件响应处理
- 状态实时更新
- 模态对话框管理

**关键功能实现**:
```go
// 应用主体结构
type App struct {
    *tview.Application
    ctx         *ctx.Context
    m           *Manager
    mainPages   *tview.Pages
    infoBar     *infobar.InfoBar
    tabPages    *tview.Pages
    // ...
}
```

### 4. HTTP服务模块

#### API路由设计
基于Gin框架的RESTful API设计：

**聊天记录API**:
- `GET /api/v1/chatlog` - 查询聊天记录
- `GET /api/v1/contact` - 获取联系人列表
- `GET /api/v1/chatroom` - 获取群聊列表  
- `GET /api/v1/session` - 获取会话列表

**多媒体资源API**:
- `GET /image/{id}` - 获取图片资源
- `GET /video/{id}` - 获取视频资源
- `GET /voice/{id}` - 获取语音资源(自动转码)
- `GET /file/{id}` - 获取文件资源
- `GET /data/{path}` - 获取原始数据文件

**查询参数支持**:
- `time`: 时间范围筛选 (YYYY-MM-DD 或 YYYY-MM-DD~YYYY-MM-DD)
- `talker`: 对话者ID或昵称
- `limit`: 返回记录数量限制
- `offset`: 分页偏移量  
- `format`: 输出格式 (json/csv/text)

### 5. MCP集成模块 (`internal/mcp/`)

#### MCP协议实现
Model Context Protocol (MCP) 是 Anthropic 开发的AI助手集成协议：

**核心组件**:
- `MCP Server`: MCP协议服务器实现
- `Session Manager`: 会话管理器
- `Tool Registry`: 工具注册表
- `Resource Provider`: 资源提供者

**SSE (Server-Sent Events) 支持**:
- 实时数据推送
- 长连接管理
- 断线重连机制

**支持的MCP工具**:
- `get_messages`: 获取聊天消息
- `get_contacts`: 获取联系人信息
- `get_sessions`: 获取会话列表
- `search_messages`: 消息全文搜索

#### AI助手集成方案
支持多种AI助手平台：

**直接SSE支持**:
- ChatWise: `http://127.0.0.1:5030/sse`
- Cherry Studio: MCP服务器配置

**通过代理支持**:
- Claude Desktop: 通过mcp-proxy转发
- Monica Code: VSCode插件配置

---

## 📊 数据模型设计

### 消息模型 (`internal/model/message.go`)

#### 核心结构定义
```go
type Message struct {
    Version    string                 `json:"-"`          // 消息版本标识
    Seq        int64                  `json:"seq"`        // 消息序列号
    Time       time.Time              `json:"time"`       // 消息时间戳
    Talker     string                 `json:"talker"`     // 对话者ID
    TalkerName string                 `json:"talkerName"` // 对话者显示名称
    IsChatRoom bool                   `json:"isChatRoom"` // 是否群聊消息
    Sender     string                 `json:"sender"`     // 发送者ID  
    SenderName string                 `json:"senderName"` // 发送者显示名称
    IsSelf     bool                   `json:"isSelf"`     // 是否自己发送
    Type       int64                  `json:"type"`       // 消息类型
    SubType    int64                  `json:"subType"`    // 消息子类型
    Content    string                 `json:"content"`    // 消息内容
    Contents   map[string]interface{} `json:"contents"`   // 扩展内容字段
}
```

#### 消息类型映射
| Type | 描述 | 支持的内容 |
|------|------|-----------|
| 1    | 文本消息 | 纯文本内容 |
| 3    | 图片消息 | MD5, 图片文件路径 |
| 34   | 语音消息 | 语音文件, 时长信息 |
| 43   | 视频消息 | 视频文件, 缩略图 |
| 47   | 动画表情 | 表情包资源 |
| 49   | 复合消息 | 链接、文件、小程序等 |
| 50   | 语音通话 | 通话记录信息 |
| 10000| 系统消息 | 系统通知内容 |

#### 多媒体内容处理
**图片处理流程**:
1. 从消息XML中提取MD5值
2. 根据MD5定位本地图片文件
3. 使用密钥解密加密图片
4. 通过HTTP API提供访问服务

**语音处理流程**:
1. 提取语音文件路径和时长
2. 读取SILK格式语音数据
3. 实时转码为MP3格式
4. 设置正确的HTTP响应头

### 联系人模型 (`internal/model/contact.go`)

```go
type Contact struct {
    Username    string `json:"username"`    // 微信ID
    NickName    string `json:"nickName"`    // 昵称
    Remark      string `json:"remark"`      // 备注名称
    Avatar      string `json:"avatar"`      // 头像URL
    Type        int    `json:"type"`        // 联系人类型
    VerifyFlag  int    `json:"verifyFlag"`  // 验证标识
    Reserved1   string `json:"reserved1"`   // 保留字段1
    Reserved2   string `json:"reserved2"`   // 保留字段2
}
```

### 会话模型 (`internal/model/session.go`)

```go
type Session struct {
    Username        string    `json:"username"`        // 会话对象ID
    NickName        string    `json:"nickName"`        // 显示名称
    LastMessage     string    `json:"lastMessage"`     // 最后一条消息
    LastMessageTime time.Time `json:"lastMessageTime"` // 最后消息时间
    UnreadCount     int       `json:"unreadCount"`     // 未读消息数
    IsChatRoom      bool      `json:"isChatRoom"`      // 是否群聊
    IsSticky        bool      `json:"isSticky"`        // 是否置顶
}
```

---

## 🌐 API接口文档

### HTTP API 端点

#### 1. 聊天记录查询
**请求**: `GET /api/v1/chatlog`

**查询参数**:
- `time` (string): 时间范围，支持格式：
  - `2023-01-01` - 指定日期
  - `2023-01-01~2023-01-31` - 时间范围
- `talker` (string): 对话者筛选，支持：
  - 微信ID (wxid_xxx)
  - 群聊ID (xxx@chatroom)  
  - 昵称或备注名称
- `sender` (string): 发送者筛选
- `keyword` (string): 关键词搜索
- `limit` (int): 返回记录数量，默认50
- `offset` (int): 分页偏移量，默认0
- `format` (string): 输出格式 json/csv/text

**响应示例**:
```json
{
  "code": 0,
  "message": "success",
  "data": [
    {
      "seq": 1640995200001,
      "time": "2022-01-01T08:00:00Z",
      "talker": "wxid_friend123",
      "talkerName": "好友昵称",
      "isChatRoom": false,
      "sender": "wxid_friend123", 
      "senderName": "好友昵称",
      "isSelf": false,
      "type": 1,
      "subType": 0,
      "content": "新年快乐！",
      "contents": {}
    }
  ]
}
```

#### 2. 联系人列表
**请求**: `GET /api/v1/contact`

**查询参数**:
- `key` (string): 搜索关键词
- `limit` (int): 返回数量限制
- `offset` (int): 分页偏移

**响应示例**:
```json
{
  "code": 0,
  "message": "success", 
  "data": {
    "items": [
      {
        "username": "wxid_friend123",
        "nickName": "好友昵称",
        "remark": "备注名称",
        "avatar": "http://example.com/avatar.jpg",
        "type": 1,
        "verifyFlag": 0
      }
    ]
  }
}
```

#### 3. 群聊列表  
**请求**: `GET /api/v1/chatroom`

类似联系人接口，返回群聊信息列表。

#### 4. 会话列表
**请求**: `GET /api/v1/session`

返回最近会话信息，按最后消息时间降序排列。

### 多媒体资源API

#### 图片资源
**请求**: `GET /image/{identifiers}`

**参数说明**:
- `identifiers`: 图片标识符，支持：
  - MD5值
  - 图片文件名
  - 缩略图标识  
  - 多个标识符用逗号分隔

**响应**: 
- 200: 返回图片二进制数据
- 302: 重定向到实际文件URL
- 404: 图片不存在

#### 语音资源
**请求**: `GET /voice/{voice_id}`

**特性**:
- 自动从SILK格式转码为MP3
- 设置正确的Content-Type: audio/mpeg
- 支持HTTP Range请求(断点续传)

#### 视频资源
**请求**: `GET /video/{identifiers}`

支持多种视频标识符，返回视频文件或重定向URL。

#### 文件资源
**请求**: `GET /file/{file_id}`

通用文件下载接口，支持各种文件类型。

### MCP协议接口

#### SSE连接
**端点**: `GET /sse`

建立Server-Sent Events长连接，用于MCP协议通信。

**连接参数**:
```javascript
const eventSource = new EventSource('http://127.0.0.1:5030/sse');
```

#### 消息处理
**端点**: `POST /messages`

**查询参数**:
- `session_id` / `sessionId`: 会话标识

**请求体**: 标准MCP协议JSON-RPC格式

**支持的MCP方法**:
- `initialize`: 初始化连接
- `tools/list`: 获取可用工具列表
- `tools/call`: 调用指定工具
- `resources/list`: 获取资源列表
- `resources/read`: 读取资源内容

---

## ⚙️ 配置与部署

### 配置文件结构

#### 配置文件位置
- **Windows**: `%USERPROFILE%\.chatlog\config.json`
- **macOS**: `~/.chatlog/config.json`

#### 配置参数说明
```json
{
  "httpAddr": "127.0.0.1:5030",     // HTTP服务监听地址
  "workDir": "/path/to/work",       // 工作目录路径
  "dataDir": "/path/to/wechat",     // 微信数据目录
  "dataKey": "32位解密密钥",         // 数据库解密密钥
  "autoDecrypt": false,             // 是否自动解密新数据
  "platform": "windows",            // 平台标识
  "version": 4,                     // 微信版本号
  "accounts": {                     // 多账号配置
    "account1": {
      "dataDir": "/path/to/account1",
      "dataKey": "key1",
      "fullVersion": "4.0.0.1234"
    }
  }
}
```

### 多账号管理机制

#### 账号检测流程
1. **进程扫描**: 检测当前运行的微信进程
2. **数据目录识别**: 根据进程信息定位数据目录
3. **历史账号加载**: 从配置文件读取历史账号信息
4. **账号验证**: 验证账号数据有效性

#### 账号切换机制
```go
// 账号切换接口
func (m *Manager) Switch(instance *wechat.Account, historyAccount string) error {
    // 停止当前服务
    // 切换配置上下文
    // 重新初始化数据库连接
    // 重启相关服务
}
```

### 部署注意事项

#### Windows平台
- 确保以管理员权限运行(获取进程密钥需要)
- 建议使用Windows Terminal获得最佳显示效果
- 防火墙可能需要允许HTTP端口访问

#### macOS平台  
- 获取密钥前需要临时关闭SIP(系统完整性保护)
- 确保安装了Xcode Command Line Tools
- Apple Silicon需确保所有组件都在相同架构下运行

#### 服务部署
```bash
# 直接启动HTTP服务
./chatlog server --addr 0.0.0.0:5030 

# 指定数据目录启动
./chatlog server --data-dir /path/to/wechat --work-dir /path/to/work

# 后台运行
nohup ./chatlog server > chatlog.log 2>&1 &
```

---

## 🛠️ 开发指南

### 代码结构说明

#### 包依赖规则
1. `cmd/` 包只依赖 `internal/` 和 `pkg/`
2. `internal/` 包之间可以相互依赖，但不对外暴露
3. `pkg/` 包提供通用功能，可被外部项目引用
4. 避免循环依赖，使用接口解耦

#### 错误处理规范  
```go
// 自定义错误类型
type ChatlogError struct {
    Code    int    `json:"code"`
    Message string `json:"message"`
    Detail  string `json:"detail,omitempty"`
}

// 错误工厂函数
func WeChatAccountNotFound(name string) *ChatlogError {
    return &ChatlogError{
        Code:    1001,
        Message: "WeChat account not found",
        Detail:  fmt.Sprintf("account: %s", name),
    }
}
```

#### 日志记录规范
```go
// 使用结构化日志
log.Info().
    Str("account", accountName).
    Int("messageCount", count).
    Dur("duration", elapsed).
    Msg("Messages loaded successfully")

// 错误日志包含上下文
log.Error().
    Err(err).
    Str("dbPath", dbPath).
    Msg("Failed to open database")
```

### 扩展开发指南

#### 添加新的消息类型支持
1. **更新模型定义** (`internal/model/message.go`):
```go
func (m *Message) ParseMediaInfo(data string) error {
    // ...现有代码...
    
    case 新消息类型:
        // 解析新消息类型的XML数据
        // 提取关键信息到Contents字段
        m.Contents["newField"] = extractedValue
}
```

2. **更新纯文本输出** (`PlainTextContent方法`):
```go
case 新消息类型:
    return fmt.Sprintf("[新消息类型|%s]", m.Contents["title"])
```

#### 添加新的API端点
1. **定义路由** (`内部HTTP服务模块`):
```go
// 在路由初始化中添加
router.GET("/api/v1/newendpoint", h.handleNewEndpoint)
```

2. **实现处理函数**:
```go
func (h *Handler) handleNewEndpoint(c *gin.Context) {
    // 参数验证
    // 业务逻辑处理  
    // 返回JSON响应
    c.JSON(http.StatusOK, gin.H{
        "code": 0,
        "data": result,
    })
}
```

#### 添加新的MCP工具
1. **定义工具** (`internal/mcp/tool.go`):
```go
var NewTool = Tool{
    Name: "new_tool",
    Description: "新工具的描述",
    InputSchema: map[string]interface{}{
        "type": "object",
        "properties": map[string]interface{}{
            "param1": map[string]interface{}{
                "type": "string", 
                "description": "参数描述",
            },
        },
    },
}
```

2. **实现工具逻辑**:
```go
func (s *Service) handleNewTool(args map[string]interface{}) (interface{}, error) {
    // 参数提取和验证
    // 业务逻辑实现
    // 返回结果
}
```

### 调试与测试

#### 调试配置
```bash
# 启用调试模式
./chatlog --debug

# 查看详细日志
export CHATLOG_LOG_LEVEL=debug
./chatlog
```

#### 单元测试
```bash
# 运行所有测试
go test ./...

# 运行特定包测试
go test ./internal/wechatdb/...

# 运行基准测试
go test -bench=. ./pkg/util/
```

#### 集成测试
```bash
# 测试HTTP API
curl "http://127.0.0.1:5030/api/v1/chatlog?limit=1"

# 测试MCP连接
curl -N "http://127.0.0.1:5030/sse"
```

### 性能优化建议

#### 数据库查询优化
- 使用适当的索引策略
- 避免全表扫描，使用时间范围筛选
- 实现查询结果缓存
- 考虑分页查询减少内存占用

#### 内存管理优化  
- 及时关闭数据库连接
- 使用对象池复用大对象
- 避免内存泄露，特别是goroutine泄露
- 定期进行垃圾回收调优

#### 并发处理优化
- 使用context控制goroutine生命周期
- 合理设置并发数量避免资源竞争
- 使用channel进行goroutine间通信
- 避免共享状态，优先使用channel

---

## 📋 总结

Chatlog是一个功能完整、架构清晰的微信聊天记录管理工具。项目采用Go语言开发，具有以下技术特点：

### 技术优势
1. **模块化设计**: 清晰的分层架构，便于维护和扩展
2. **跨平台支持**: 同时支持Windows和macOS系统  
3. **多接口支持**: TUI、HTTP API、MCP协议三种访问方式
4. **数据安全**: 本地处理，不上传任何用户数据
5. **扩展性强**: 良好的接口设计，便于功能扩展

### 应用场景
- 个人聊天记录管理和备份
- 聊天数据分析和统计
- AI助手训练数据准备
- 聊天记录迁移和格式转换
- 企业内部沟通记录管理

### 发展方向
- 全文搜索功能增强
- 数据统计和可视化
- 更多AI助手平台支持
- 云端同步功能
- 移动端支持

通过本文档的详细介绍，开发者可以快速理解Chatlog项目的技术架构，进行二次开发或集成使用。项目代码质量较高，文档完善，是学习Go语言项目开发的优秀示例。

---

*文档版本: v1.0*  
*最后更新: 2025-01-15*  
*作者: Claude Code*