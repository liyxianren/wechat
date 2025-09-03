@echo off
chcp 65001 >nul
echo ========================================
echo 微信聊天记录分析工具
echo ========================================
echo.

REM 清理可能残留的进程
echo 🧹 清理残留进程...
taskkill /f /im chatlog.exe >nul 2>&1
taskkill /f /im python.exe /fi "WINDOWTITLE eq 微信聊天记录分析工具*" >nul 2>&1

REM 检查Python是否安装
echo 🔍 检查Python环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ 错误：未检测到Python环境
    echo 请先安装Python 3.8或更高版本
    echo 下载地址：https://www.python.org/downloads/
    pause
    exit /b 1
)
echo ✅ Python环境检查通过

REM 安装依赖（如果需要）
if not exist "requirements.txt" (
    echo ⚠️ 警告：未找到requirements.txt文件
) else (
    echo 📦 检查并安装依赖包...
    pip install -r requirements.txt >nul 2>&1
    if errorlevel 0 (
        echo ✅ 依赖包安装完成
    ) else (
        echo ⚠️ 依赖包安装可能有问题，但继续启动...
    )
)

REM 准备配置文件（关键：在Flask启动前处理）
echo 🔧 准备配置环境...
if not exist "config.py" (
    if exist "config_template.py" (
        echo 📝 从模板创建配置文件...
        copy config_template.py config.py >nul
        echo ✅ 配置文件准备完成
    ) else (
        echo ❌ 错误：未找到配置文件模板
        echo 请确保config_template.py文件存在
        pause
        exit /b 1
    )
) else (
    echo ✅ 配置文件已存在
)

REM 等待文件系统稳定（避免文件监控误触发）
timeout /t 1 /nobreak >nul

echo.
echo 🚀 启动应用...
echo 请稍候，首次启动可能需要几分钟时间
echo.
echo 启动完成后，浏览器会自动打开
echo 如果没有自动打开，请手动访问：
echo http://127.0.0.1:5000
echo.
echo 按 Ctrl+C 可以停止服务
echo ========================================
echo.

start http://127.0.0.1:5000
title 微信聊天记录分析工具
python app.py

pause 