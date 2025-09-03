# PowerShell脚本: 获取今天所有聊天记录
param(
    [string]$BaseUrl = "http://127.0.0.1:5030",
    [string]$Date = (Get-Date -Format "yyyy-MM-dd"),
    [int]$Limit = 5000
)

Write-Host "🚀 开始获取 $Date 的所有聊天记录..." -ForegroundColor Green

try {
    # 步骤1: 获取所有会话
    Write-Host "1. 获取会话列表..." -ForegroundColor Yellow
    $sessionsUrl = "$BaseUrl/api/v1/session?format=json&limit=1000"
    $sessionsResponse = Invoke-RestMethod -Uri $sessionsUrl -Method GET
    
    if (-not $sessionsResponse.items -or $sessionsResponse.items.Count -eq 0) {
        Write-Host "❌ 未获取到任何会话" -ForegroundColor Red
        exit 1
    }
    
    Write-Host "✅ 获取到 $($sessionsResponse.items.Count) 个会话" -ForegroundColor Green
    
    # 步骤2: 提取所有对话者ID
    $talkerIds = $sessionsResponse.items | ForEach-Object { $_.userName } | Where-Object { $_ }
    $talkerString = $talkerIds -join ','
    
    Write-Host "📝 对话者数量: $($talkerIds.Count)" -ForegroundColor Blue
    
    # 步骤3: 获取消息
    Write-Host "2. 获取消息记录..." -ForegroundColor Yellow
    $messagesUrl = "$BaseUrl/api/v1/chatlog?time=$Date&talker=$talkerString&format=json&limit=$Limit"
    
    Write-Host "🌐 请求URL: $messagesUrl" -ForegroundColor Cyan
    
    $messages = Invoke-RestMethod -Uri $messagesUrl -Method GET
    
    if (-not $messages -or $messages.Count -eq 0) {
        Write-Host "⚠️  今天暂无消息记录" -ForegroundColor Yellow
        exit 0
    }
    
    Write-Host "✅ 获取到 $($messages.Count) 条消息" -ForegroundColor Green
    
    # 步骤4: 统计信息
    Write-Host "`n📊 消息分布:" -ForegroundColor Magenta
    $stats = $messages | Group-Object -Property talkerName | Sort-Object Count -Descending
    
    foreach ($stat in $stats) {
        $name = if ($stat.Name) { $stat.Name } else { "未知" }
        Write-Host "  $name : $($stat.Count) 条消息" -ForegroundColor White
    }
    
    # 步骤5: 询问是否保存
    $saveChoice = Read-Host "`n💾 是否保存到文件? (y/n)"
    if ($saveChoice -eq 'y' -or $saveChoice -eq 'Y') {
        $fileName = "chatlog_all_$Date.json"
        $messages | ConvertTo-Json -Depth 10 | Out-File -FilePath $fileName -Encoding UTF8
        Write-Host "✅ 已保存到: $fileName" -ForegroundColor Green
    }
    
    Write-Host "`n✨ 完成!" -ForegroundColor Green
    
} catch {
    Write-Host "❌ 错误: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "🔧 请确认:" -ForegroundColor Yellow
    Write-Host "   1. Chatlog HTTP服务已启动 ($BaseUrl)" -ForegroundColor White
    Write-Host "   2. 网络连接正常" -ForegroundColor White
    Write-Host "   3. 数据库已解密且包含今天的数据" -ForegroundColor White
}