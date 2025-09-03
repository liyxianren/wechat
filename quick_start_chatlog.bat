@echo off
echo 启动 Chatlog HTTP 服务...
echo.

REM 杀死可能存在的chatlog进程
taskkill /f /im chatlog.exe 2>nul

REM 等待一下
timeout /t 2 >nul

echo 第1步：解密微信数据...
chatlog.exe decrypt --data-dir "C:\Users\Administrator\xwechat_files\wxid_6lwof2u1u46j22_5112" --work-dir "C:\Users\Administrator\Desktop\chatlog\decrypted_data" --key "007cfaadff5f40ba8f8f53b6ca7b9c2773b1262cc2e04f3583aa330eaac64b10" --version 4 --platform windows

echo.
echo 第2步：启动 HTTP 服务...
start /b chatlog.exe server --work-dir "C:\Users\Administrator\Desktop\chatlog\decrypted_data" --version 4 --platform windows

echo 等待服务启动...
timeout /t 5 >nul

echo 测试服务连接...
curl -s http://localhost:5030/api/v1/contact >nul 2>&1
if %errorlevel% equ 0 (
    echo ✅ Chatlog HTTP 服务启动成功！
    echo 🌐 服务地址: http://localhost:5030
) else (
    echo ❌ 服务可能未完全启动，请稍后再试
)

echo.
echo 按任意键继续...
pause >nul 